"""
IngestAgent implementation for the CGT Multi-Agent Pipeline.
Fetches relevant academic literature from OpenAlex, cross-references with DOAJ,
downloads open-access PDFs, and stores structured metadata in Supabase.
"""

import os
import httpx
import numpy as np
from typing import List, Dict, Optional, Tuple
from tenacity import retry, stop_after_attempt, wait_exponential

from config import settings
from db.supabase_client import get_client
from utils.logging_utils import get_logger
from graph.state import PipelineState
from human_loop.review_cli import show_corpus_summary

logger = get_logger("ingest_agent")

def reconstruct_abstract(inverted_index: dict) -> str:
    """Reconstructs an abstract string from an OpenAlex inverted index dict."""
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
    Filters: English works, published after 2011 (>= 2012).
    """
    logger.info(f"Querying OpenAlex works for topic: '{query}'...")
    
    url = "https://api.openalex.org/works"
    params = {
        "search": query,
        "filter": "publication_year:>2011,language:en",
        "per-page": 50,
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

    papers = []
    for work in results:
        abstract = reconstruct_abstract(work.get("abstract_inverted_index")).replace("\x00", "").replace("\u0000", "")
        title = (work.get("title") or work.get("display_name") or "Untitled").replace("\x00", "").replace("\u0000", "")
        doi = work.get("doi") or ""
        
        is_oa = False
        oa_block = work.get("open_access")
        oa_url = None
        if oa_block and isinstance(oa_block, dict):
            is_oa = oa_block.get("is_oa", False)
            oa_url = oa_block.get("oa_url")
            
        is_in_doaj = False
        primary_loc = work.get("primary_location")
        journal = "N/A"
        if primary_loc and isinstance(primary_loc, dict):
            source = primary_loc.get("source")
            if source and isinstance(source, dict):
                is_in_doaj = source.get("is_in_doaj", False)
                journal = source.get("display_name") or source.get("name") or "N/A"
 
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
 
        concepts = []
        raw_concepts = work.get("concepts", [])
        for c in raw_concepts:
            concepts.append({
                "label": c.get("display_name", "Unknown"),
                "score": c.get("score", 0.0)
            })
 
        keywords = []
        raw_keywords = work.get("keywords", [])
        for kw in raw_keywords:
            keywords.append(kw.get("display_name", ""))
            
        papers.append({
            "openalex_id": work.get("id"),
            "title": title,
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
            "local_pdf_path": None,
            "oa_url": oa_url
        })

    return papers

def score_relevance(papers: List[Dict], query: str, embedding_model) -> List[Dict]:
    """
    Embed each paper's title+abstract and the query.
    Score cosine similarity. Flag papers below adaptive threshold.
    Mutates papers in-place, adds 'specter2_relevance_score' and 'relevance_flagged'.
    """
    if not papers:
        return []
        
    texts = [f"{p['title']} {p.get('abstract','')}" for p in papers]
    texts.append(query)
    
    try:
        embeddings = embedding_model.embed_texts(texts)
    except Exception as e:
        logger.warning(f"Could not compute embeddings for relevance scoring: {e}. Defaulting to 1.0.")
        for paper in papers:
            paper["specter2_relevance_score"] = 1.0
            paper["relevance_flagged"] = False
        return papers

    query_emb = np.array(embeddings[-1])
    paper_embs = np.array(embeddings[:-1])
    
    q_norm = np.linalg.norm(query_emb)
    p_norms = np.linalg.norm(paper_embs, axis=1)
    
    # Avoid divide-by-zero
    p_norms[p_norms == 0] = 1e-9
    if q_norm == 0:
        q_norm = 1e-9
        
    dot_products = np.dot(paper_embs, query_emb)
    scores = dot_products / (q_norm * p_norms)
    
    percentile = getattr(settings, "RELEVANCE_FILTER_PERCENTILE", 20)
    threshold = np.percentile(scores, percentile)
    
    logger.info(f"Relevance scoring summary — Percentile Cutoff: {percentile}%, Computed Threshold: {threshold:.3f}")
    
    for i, paper in enumerate(papers):
        paper["specter2_relevance_score"] = float(scores[i])
        paper["relevance_flagged"] = bool(scores[i] < threshold)
        
    return papers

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
            "run_id": run_id,
            # V2 columns
            "specter2_relevance_score": p.get("specter2_relevance_score", 1.0),
            "relevance_flagged": p.get("relevance_flagged", False),
            "fulltext_source": p.get("fulltext_source", "abstract_only"),
            "unpaywall_oa_url": p.get("oa_url"),
            "fulltext_retrieval_attempted": True
        })

    try:
        response = supabase.table("papers").upsert(records, on_conflict="openalex_id").execute()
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
    logger.info("STARTING INGEST AGENT MODULE (PHASE 3)")
    logger.info("========================================")
    
    state["current_stage"] = "ingest"
    run_id = state.get("run_id", "test_run")
    import time
    start_time = time.time()
    
    try:
        # 1. Fetch papers from OpenAlex using semantic retrieval_topics
        retrieval_topics = state.get("retrieval_topics")
        if not retrieval_topics:
            retrieval_topics = [{"topic": state.get("query"), "confidence": 1.0}]
            
        logger.info(f"Executing semantic retrieval over {len(retrieval_topics)} topics...")
        
        all_fetched = []
        for item in retrieval_topics:
            topic = item["topic"]
            confidence = item["confidence"]
            # Fetch up to 50 papers per topic to get a rich semantic retrieval pool
            logger.info(f"Searching topic: '{topic}' (confidence: {confidence:.2f})")
            try:
                papers_topic = fetch_openalex(topic, 50, state["query_tag"])
                all_fetched.extend(papers_topic)
            except Exception as e:
                logger.warning(f"Failed to fetch papers for topic '{topic}': {e}")
                
        # Deduplicate papers by openalex_id
        seen_ids = set()
        deduplicated_papers = []
        for p in all_fetched:
            oid = p["openalex_id"]
            if oid not in seen_ids:
                seen_ids.add(oid)
                deduplicated_papers.append(p)
                
        logger.info(f"Total retrieved and deduplicated papers: {len(deduplicated_papers)}")
        
        if len(deduplicated_papers) < getattr(settings, 'MIN_PAPERS_TO_PROCEED', 10):
            logger.error(f"Failed to fetch minimum count of papers required ({settings.MIN_PAPERS_TO_PROCEED}). Fetched: {len(deduplicated_papers)}")
            state["errors"].append(f"Insufficient papers fetched: {len(deduplicated_papers)} found.")
            return state

        # 2. Semantic relevance pre-filtering (Relevance scoring using Title + Abstract)
        from models.embeddings import EmbeddingModel
        logger.info("Scoring relevance of fetched corpus against query...")
        emb_model = EmbeddingModel()
        deduplicated_papers = score_relevance(deduplicated_papers, state["query"], emb_model)

        # Separate into semantically relevant vs flagged
        relevant_papers = [p for p in deduplicated_papers if not p.get("relevance_flagged", False)]
        logger.info(f"Semantically relevant papers: {len(relevant_papers)} out of {len(deduplicated_papers)}")
        
        # Fallback: if semantic filtering leaves too few papers, sort and keep at least MIN_PAPERS_TO_PROCEED
        if len(relevant_papers) < getattr(settings, 'MIN_PAPERS_TO_PROCEED', 10):
            logger.warning(f"Semantic filtering left only {len(relevant_papers)} papers, which is below MIN_PAPERS_TO_PROCEED ({settings.MIN_PAPERS_TO_PROCEED}). Sorting all papers by semantic score and keeping the top ones instead.")
            deduplicated_papers.sort(key=lambda x: x.get("specter2_relevance_score", 0.0), reverse=True)
            relevant_papers = deduplicated_papers[:max(len(deduplicated_papers), getattr(settings, 'MIN_PAPERS_TO_PROCEED', 10))]

        # 3. Citation/Recency/Semantic local reranking
        max_results = getattr(settings, 'MAX_PAPERS_PER_QUERY', 40)
        logger.info(f"Reranking and selecting top {max_results} papers using local citation, recency, and semantic similarity score...")
        
        max_citations = max(p["citation_count"] for p in relevant_papers) if relevant_papers else 0
        min_year = min(p["year"] for p in relevant_papers) if relevant_papers else 2012
        max_year = max(p["year"] for p in relevant_papers) if relevant_papers else 2026

        cit_weight = getattr(settings, "PAPER_SELECTION_CITATION_WEIGHT", 0.00)
        rec_weight = getattr(settings, "PAPER_SELECTION_RECENCY_WEIGHT", 0.25)
        sem_weight = getattr(settings, "PAPER_SELECTION_SEMANTIC_WEIGHT", 0.75)
        total_weight = cit_weight + rec_weight + sem_weight

        for p in relevant_papers:
            cit_score = (p["citation_count"] / max_citations) if max_citations > 0 else 0.0
            year_range = max_year - min_year
            rec_score = ((p["year"] - min_year) / year_range) if year_range > 0 else 1.0
            sem_score = p.get("specter2_relevance_score", 0.0)
            
            p["rank_score"] = (
                cit_weight * cit_score +
                rec_weight * rec_score +
                sem_weight * sem_score
            ) / total_weight
            
        relevant_papers.sort(key=lambda x: x["rank_score"], reverse=True)
        selected_papers = relevant_papers[:max_results]
        
        logger.info(f"Retained top {len(selected_papers)} papers after quality reranking.")

        # 4. Sequential Full-Text Retriever attempt (ONLY on the final selected papers!)
        from utils.fulltext_retriever import attempt_fulltext
        for idx, paper in enumerate(selected_papers, start=1):
            logger.info(f"[{idx}/{len(selected_papers)}] Retrieving fulltext for DOI: '{paper['doi']}'...")
            pdf_path, source = attempt_fulltext(paper, paper["doi"])
            if pdf_path:
                paper["fulltext_status"] = "downloaded"
                paper["local_pdf_path"] = pdf_path
                paper["fulltext_source"] = source
            else:
                paper["fulltext_status"] = "abstract_only"
                paper["local_pdf_path"] = None
                paper["fulltext_source"] = "abstract_only"

        # 5. Human Adjudication Panel (HOTL Intervention Point 1)
        auto_accept = os.getenv("CGT_AUTO_ACCEPT", "false").lower() == "true"
        adjudicated_papers, action, new_query = show_corpus_summary(
            selected_papers, run_id=run_id, query=state["query"], auto_accept=auto_accept
        )

        if action == "rerun":
            state["hi1_decisions"] = {"action": "rerun", "new_query": new_query}
            state["query"] = new_query
            state["expanded_query"] = new_query
            logger.info(f"Human requested re-run with query: '{new_query}'. Routing back to Stage 1.")
            return state
            
        elif action == "quit":
            state["errors"].append("User aborted run at Corpus Review Panel.")
            logger.info("Human aborted pipeline execution.")
            return state

        if not adjudicated_papers:
            state["errors"].append("Corpus rejected or empty after review.")
            return state

        # 6. Save to Database
        paper_ids = save_papers_to_db(adjudicated_papers, run_id)

        state["papers"] = adjudicated_papers
        state["paper_ids"] = paper_ids
        
        # Observability output
        from utils.observability import stage_complete
        elapsed_s = time.time() - start_time
        scores = [p.get("specter2_relevance_score", 1.0) for p in adjudicated_papers]
        percentile = getattr(settings, "RELEVANCE_FILTER_PERCENTILE", 20)
        computed_threshold = np.percentile(scores, percentile) if scores else 0.0
        
        metrics = {
            "papers_fetched": len(adjudicated_papers),
            "relevance_percentile_cutoff": f"{computed_threshold:.4f} (at {percentile}th percentile)",
            "flagged_count": sum(1 for p in adjudicated_papers if p.get("relevance_flagged", False))
        }
        stage_complete("Stage 2 — Corpus Ingestion", metrics, run_id, elapsed_s)
        
    except Exception as e:
        error_msg = f"IngestAgent process encountered fatal exception: {str(e)}"
        logger.error(error_msg)
        state["errors"].append(error_msg)

    return state
