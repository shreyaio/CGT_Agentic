"""
IngestAgent implementation for the CGT Multi-Agent Pipeline.
Fetches relevant academic literature from OpenAlex, cross-references with DOAJ,
downloads open-access PDFs, and stores structured metadata in Supabase.
"""

import os
import httpx
from typing import List, Dict, Optional
from tenacity import retry, stop_after_attempt, wait_exponential

from config import settings
from db.supabase_client import get_client
from utils.logging_utils import get_logger
from graph.state import PipelineState
from human_loop.review_cli import show_corpus_summary

logger = get_logger("ingest_agent")

def reconstruct_abstract(inverted_index: dict) -> str:
    """
    Reconstructs an abstract string from an OpenAlex inverted index dict.
    """
    if not inverted_index:
        return ""
    try:
        positions = {}
        for word, pos_list in inverted_index.items():
            for pos in pos_list:
                positions[pos] = word
        return " ".join(positions[i] for i in sorted(positions.keys()))
    except Exception as e:
        logger.warning(f"Failed to reconstruct abstract from inverted index: {str(e)}")
        return ""

@retry(stop=stop_after_attempt(3), wait=wait_exponential(min=2, max=30), reraise=True)
def fetch_openalex(query: str, max_results: int, query_tag: str) -> List[Dict]:
    """
    Fetches academic works matching the query from the OpenAlex API.
    Filters: English works, published after 2017.
    Prioritizes impact and applies normalized citation-recency composite score selection.
    """
    # For exact phrase matching as requested, wrap multi-word query in quotes if not present
    search_query = query
    if " " in query and not (query.startswith('"') and query.endswith('"')):
        search_query = f'"{query}"'
        
    logger.info(f"Querying OpenAlex works for exact phrase match: '{search_query}'...")
    
    url = "https://api.openalex.org/works"
    params = {
        "search": search_query,
        "filter": "publication_year:>2017,language:en",
        "sort": "cited_by_count:desc",
        "per-page": 40,
        "select": "id,doi,title,display_name,abstract_inverted_index,publication_year,cited_by_count,authorships,primary_location,open_access,concepts,keywords,referenced_works_count,language"
    }

    try:
        response = httpx.get(url, params=params, timeout=20)
        response.raise_for_status()
        data = response.json()
        results = data.get("results", [])
        logger.info(f"Fetched {len(results)} works from OpenAlex API.")
    except Exception as e:
        logger.error(f"OpenAlex API call failed: {str(e)}")
        raise e

    if not results:
        return []

    # Map raw results to pipeline schema and reconstruct abstracts
    papers = []
    for work in results:
        # Reconstruct abstract
        abstract = reconstruct_abstract(work.get("abstract_inverted_index"))
        
        # DOI handling
        doi = work.get("doi") or ""
        
        # Open Access and DOAJ properties
        is_oa = False
        oa_block = work.get("open_access")
        if oa_block and isinstance(oa_block, dict):
            is_oa = oa_block.get("is_oa", False)
            
        is_in_doaj = False
        primary_loc = work.get("primary_location")
        journal = "N/A"
        if primary_loc and isinstance(primary_loc, dict):
            source = primary_loc.get("source")
            if source and isinstance(source, dict):
                is_in_doaj = source.get("is_in_doaj", False)
                journal = source.get("display_name") or source.get("name") or "N/A"

        # Authors array conversion
        authors = []
        authorships = work.get("authorships", [])
        for auth in authorships:
            author_info = auth.get("author", {})
            insts = auth.get("institutions", [])
            inst_name = insts[0].get("display_name") if insts else "Unknown"
            authors.append({
                "name": author_info.get("display_name", "Unknown"),
                "institution": inst_name
            })

        # Concepts array conversion
        concepts = []
        raw_concepts = work.get("concepts", [])
        for c in raw_concepts:
            concepts.append({
                "label": c.get("display_name", "Unknown"),
                "score": c.get("score", 0.0)
            })

        # Keywords array conversion
        keywords = []
        raw_keywords = work.get("keywords", [])
        for kw in raw_keywords:
            keywords.append(kw.get("display_name", ""))
            
        papers.append({
            "openalex_id": work.get("id"),
            "title": work.get("title") or work.get("display_name") or "Untitled",
            "abstract": abstract,
            "year": work.get("publication_year"),
            "citation_count": work.get("cited_by_count", 0),
            "doi": doi,
            "is_oa": is_oa,
            "is_in_doaj": is_in_doaj,
            "authors": authors,
            "concepts": concepts,
            "keywords": keywords,
            "journal": journal,
            "query_tag": query_tag,
            "fulltext_status": "abstract_only",
            "local_pdf_path": None
        })

    # Apply selection scoring logic if the fetched pool exceeds max_results
    if len(papers) > max_results:
        logger.info(f"Filtering down from {len(papers)} works to {max_results} target works using citation-recency Rank Score...")
        
        max_citations = max(p["citation_count"] for p in papers) if papers else 0
        min_year = min(p["year"] for p in papers) if papers else 2018
        max_year = max(p["year"] for p in papers) if papers else 2026

        # Calculate scores
        for p in papers:
            # 1. Normalized Citations (0.0 to 1.0)
            cit_score = (p["citation_count"] / max_citations) if max_citations > 0 else 0.0
            
            # 2. Normalized Recency (0.0 to 1.0)
            year_range = max_year - min_year
            rec_score = ((p["year"] - min_year) / year_range) if year_range > 0 else 1.0
            
            # 3. Composite Score (Weights: Citation 0.6, Recency 0.4)
            p["rank_score"] = (
                settings.PAPER_SELECTION_CITATION_WEIGHT * cit_score +
                settings.PAPER_SELECTION_RECENCY_WEIGHT * rec_score
            )
            
        # Sort by rank score descending
        papers.sort(key=lambda x: x["rank_score"], reverse=True)
        
        # Log cutoff score
        cutoff_paper = papers[max_results - 1]
        logger.info(f"Rank Score cutoff at index {max_results}: {cutoff_paper['rank_score']:.3f} (Citation: {cutoff_paper['citation_count']}, Year: {cutoff_paper['year']})")
        
        papers = papers[:max_results]

    return papers

def fetch_doaj_fulltext(doi: str) -> Optional[str]:
    """
    Checks the DOAJ API for the given DOI to retrieve an open-access full-text PDF.
    Downloads the PDF locally to data/fulltext/ and returns the local file path.
    """
    if not doi:
        return None

    # Sanitise DOI to safe filename format (replace / and : with _)
    sanitised_doi = doi.replace("/", "_").replace(":", "_").replace("https://doi.org/", "")
    fulltext_dir = getattr(settings, 'FULLTEXT_DIR', 'data/fulltext')
    os.makedirs(fulltext_dir, exist_ok=True)
    pdf_path = os.path.join(fulltext_dir, f"{sanitised_doi}.pdf")

    # Return local path if file already exists
    if os.path.exists(pdf_path):
        logger.info(f"Full-text PDF for DOI {doi} already exists locally.")
        return pdf_path

    # Standard query to DOAJ Search API
    url = f"https://doaj.org/api/search/articles/doi:{doi}"
    try:
        response = httpx.get(url, timeout=15)
        if response.status_code != 200:
            return None
            
        data = response.json()
        results = data.get("results", [])
        if not results:
            return None

        # Look for fulltext links in bibjson
        for res in results:
            bib = res.get("bibjson", {})
            links = bib.get("link", [])
            pdf_url = None
            for link in links:
                # Prioritize explicit type fulltext or links containing pdf/fulltext
                if link.get("type") == "fulltext" or "pdf" in str(link.get("url", "")).lower():
                    pdf_url = link.get("url")
                    break

            if pdf_url:
                logger.info(f"Found DOAJ full-text PDF URL: {pdf_url}. Downloading...")
                pdf_resp = httpx.get(pdf_url, timeout=30, follow_redirects=True)
                if pdf_resp.status_code == 200:
                    content_type = pdf_resp.headers.get("content-type", "").lower()
                    
                    # Store PDF if validated or extension matches
                    if "pdf" in content_type or pdf_url.lower().endswith(".pdf"):
                        with open(pdf_path, "wb") as f:
                            f.write(pdf_resp.content)
                        logger.info(f"Saved full-text PDF to: {pdf_path}")
                        return pdf_path
                    else:
                        logger.warning(f"Download URL {pdf_url} returned invalid content-type: {content_type}")
    except Exception as e:
        logger.warning(f"Failed to fetch or download full-text from DOAJ: {str(e)}")

    return None

def save_papers_to_db(papers: List[Dict], run_id: str) -> List[str]:
    """
    Inserts or updates the list of papers in the Supabase papers table.
    Ensures order matches the input list and returns the database UUIDs.
    """
    if not papers:
        return []

    logger.info(f"Upserting {len(papers)} papers into Supabase...")
    supabase = get_client()

    records = []
    for p in papers:
        records.append({
            "openalex_id": p["openalex_id"],
            "title": p["title"],
            "abstract": p["abstract"],
            "year": p["year"],
            "citation_count": p["citation_count"],
            "doi": p["doi"],
            "is_oa": p["is_oa"],
            "is_in_doaj": p["is_in_doaj"],
            "fulltext_status": p["fulltext_status"],
            "local_pdf_path": p["local_pdf_path"],
            "authors": p["authors"],
            "concepts": p["concepts"],
            "keywords": p["keywords"],
            "journal": p["journal"],
            "query_tag": p["query_tag"],
            "run_id": run_id
        })

    try:
        response = supabase.table("papers").upsert(records, on_conflict="openalex_id").execute()
        
        # Map returned records back to maintain order
        id_map = {row["openalex_id"]: row["id"] for row in response.data}
        paper_ids = [id_map[p["openalex_id"]] for p in papers]
        logger.info(f"Successfully upserted and retrieved {len(paper_ids)} paper IDs.")
        return paper_ids
    except Exception as e:
        logger.error(f"Failed to write papers to Supabase: {str(e)}")
        raise e

def ingest_agent(state: PipelineState) -> PipelineState:
    """
    IngestAgent node for the StateGraph execution.
    Fetches, filters, downloads, reviews, and stores research papers.
    """
    logger.info("========================================")
    logger.info("STARTING INGEST AGENT MODULE (PHASE 1)")
    logger.info("========================================")
    
    state["current_stage"] = "ingest"
    
    # 1. Fetch papers from OpenAlex
    try:
        max_results = getattr(settings, 'MAX_PAPERS_PER_QUERY', 40)
        fetched_papers = fetch_openalex(state["query"], max_results, state["query_tag"])
        
        if len(fetched_papers) < getattr(settings, 'MIN_PAPERS_TO_PROCEED', 10):
            logger.error(f"Failed to fetch minimum count of papers required ({settings.MIN_PAPERS_TO_PROCEED}). Fetched: {len(fetched_papers)}")
            state["errors"].append(f"Insufficient papers fetched: {len(fetched_papers)} found.")
            return state

        # 2. DOAJ Full-Text cross-referencing and download
        for idx, paper in enumerate(fetched_papers, start=1):
            logger.info(f"[{idx}/{len(fetched_papers)}] Cross-referencing DOAJ for DOI: '{paper['doi']}'...")
            
            pdf_path = fetch_doaj_fulltext(paper["doi"])
            if pdf_path:
                paper["fulltext_status"] = "downloaded"
                paper["local_pdf_path"] = pdf_path
            else:
                paper["fulltext_status"] = "abstract_only"
                paper["local_pdf_path"] = None

        # 3. Human Adjudication Panel (HOTL Intervention Point 1)
        # In automated pipelines, we can bypass this with auto_accept setting
        auto_accept = os.getenv("CGT_AUTO_ACCEPT", "false").lower() == "true"
        adjudicated_papers = show_corpus_summary(fetched_papers, auto_accept=auto_accept)

        if not adjudicated_papers:
            state["errors"].append("Corpus rejected or empty after review.")
            return state

        # 4. Save to Database
        paper_ids = save_papers_to_db(adjudicated_papers, state["run_id"])

        state["papers"] = adjudicated_papers
        state["paper_ids"] = paper_ids
        
    except Exception as e:
        error_msg = f"IngestAgent process encountered fatal exception: {str(e)}"
        logger.error(error_msg)
        state["errors"].append(error_msg)

    return state
