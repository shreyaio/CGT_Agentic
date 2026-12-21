"""
salience_filter_agent.py — Stage 3: Score and pre-filter chunks based on analytical salience.
"""

import os
import csv
import sys
import time
import spacy
import numpy as np
from typing import List, Dict, Any

from sklearn.feature_extraction.text import TfidfVectorizer
from config import settings
from db.supabase_client import get_client
from utils.logging_utils import get_logger
from graph.state import PipelineState
from utils.pdf_parser import extract_text_from_pdf
from utils.chunking import chunk_text
from utils.observability import stage_complete

logger = get_logger("salience_filter_agent")

# Initialize spaCy with parser (required for noun_chunks)
try:
    nlp = spacy.load("en_core_web_sm", disable=["ner"])
except Exception as e:
    logger.error(f"Could not load spaCy en_core_web_sm model: {e}")
    raise e

def save_chunks_without_embeddings_to_db(chunks: List[Dict], run_id: str):
    """Inserts raw chunks into Supabase without embeddings."""
    if not chunks:
        return
    logger.info(f"Upserting {len(chunks)} raw chunks to Supabase in preparation for salience scoring...")
    client = get_client()
    records = []
    for c in chunks:
        records.append({
            "paper_id": c["paper_id"],
            "passage_id": c["passage_id"],
            "chunk_index": c["chunk_index"],
            "text": c["text"],
            "embedding": None,
            "embedding_model": None,
            "page_number": c.get("page_number"),
            "chunk_source": c.get("chunk_source", "abstract"),
            "run_id": run_id
        })
        
    batch_size = 50
    for i in range(0, len(records), batch_size):
        batch = records[i:i + batch_size]
        try:
            client.table("chunks").upsert(batch, on_conflict="passage_id").execute()
        except Exception as e:
            logger.error(f"Failed to upsert raw chunk batch starting at index {i}: {e}")
            raise e

def export_salience_scores(scores_list: List[Dict], run_id: str):
    """Exports salience score entries to outputs/{run_id}/coding/salience_scores.csv."""
    export_dir = os.path.join("outputs", run_id, "coding")
    os.makedirs(export_dir, exist_ok=True)
    csv_path = os.path.join(export_dir, "salience_scores.csv")
    try:
        with open(csv_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["passage_id", "tfidf_score", "keyword_density_score", "composite_salience", "included"])
            for s in scores_list:
                writer.writerow([
                    s["passage_id"],
                    f"{s['tfidf_score']:.6f}",
                    f"{s['keyword_density_score']:.6f}",
                    f"{s['composite_salience']:.6f}",
                    str(s["included"])
                ])
        logger.info(f"Salience scores successfully exported to: {csv_path}")
    except Exception as e:
        logger.warning(f"Could not export salience scores to CSV: {e}")

def salience_filter_agent(state: PipelineState) -> PipelineState:
    """
    Stage 3: Score all chunks for salience using TF-IDF + keyword density.
    Filter to top fraction. Write scores to salience_scores table.
    """
    logger.info("========================================")
    logger.info("STARTING SALIENCE FILTER AGENT (STAGE 3)")
    logger.info("========================================")
    
    state["current_stage"] = "salience_filter"
    run_id = state.get("run_id", "test_run")
    papers = state.get("papers", [])
    paper_ids = state.get("paper_ids", [])
    
    if not papers:
        logger.error("No papers found in state. Skipping salience filter stage.")
        state["errors"].append("SalienceFilterAgent skipped: no papers in state.")
        return state
        
    start_time = time.time()
    
    # Step 1: Chunk papers and save raw chunks to Supabase
    all_chunks: List[Dict] = []
    valid_papers = []
    valid_paper_ids = []
    
    for idx, paper in enumerate(papers):
        db_uuid = paper_ids[idx] if idx < len(paper_ids) else None
        if not db_uuid:
            continue
            
        title = paper.get("title", "Untitled")
        ft_status = paper.get("fulltext_status", "abstract_only")
        pdf_path = paper.get("local_pdf_path")
        doi = paper.get("doi") or "N/A"
        
        source_text = ""
        chunk_source = "abstract"
        
        if ft_status == "downloaded" and pdf_path:
            source_text = extract_text_from_pdf(pdf_path)
            chunk_source = "fulltext"
            if not source_text:
                source_text = paper.get("abstract", "")
                chunk_source = "abstract"
        else:
            source_text = paper.get("abstract", "")
            chunk_source = "abstract"
            
        if not source_text or not source_text.strip():
            continue
            
        # Clean null bytes to prevent database errors
        source_text = source_text.replace("\x00", "").replace("\u0000", "")
        
        paper_chunks = chunk_text(source_text, db_uuid, chunk_source)
        if not paper_chunks:
            continue
            
        # Try to save this paper's chunks to Supabase
        try:
            save_chunks_without_embeddings_to_db(paper_chunks, run_id)
            # Success: Keep this paper, its ID, and its chunks
            all_chunks.extend(paper_chunks)
            valid_papers.append(paper)
            valid_paper_ids.append(db_uuid)
        except Exception as e:
            # Exclude paper, show DOI in console and continue
            error_msg = f"[ERROR] Failed to insert chunks for paper DOI: '{doi}' (Title: '{title}'). Error: {e}"
            print(error_msg, file=sys.stderr)
            logger.error(error_msg)
            state["errors"].append(f"Excluded paper DOI {doi} due to chunk insertion failure: {e}")
            continue
            
    # Update state with only the valid papers
    state["papers"] = valid_papers
    state["paper_ids"] = valid_paper_ids
    
    if not all_chunks:
        logger.warning("No chunks generated across papers. Bypassing salience pre-filtering.")
        state["salience_filtered_passage_ids"] = []
        return state
    
    # Step 2: Fit TF-IDF on chunk texts
    chunk_texts = [c["text"] for c in all_chunks]
    
    vectorizer = TfidfVectorizer(stop_words='english')
    tfidf_matrix = vectorizer.fit_transform(chunk_texts)
    feature_names = vectorizer.get_feature_names_out()
    feature_index = {word: idx for idx, word in enumerate(feature_names)}
    
    # Step 3: Compute TF-IDF salience scores using spaCy
    docs = list(nlp.pipe(chunk_texts, batch_size=50))
    tfidf_scores = []
    
    for idx, doc in enumerate(docs):
        np_words = []
        for chunk in doc.noun_chunks:
            for token in chunk:
                if not token.is_stop and not token.is_punct:
                    np_words.append(token.text.lower())
                    
        if not np_words:
            tfidf_scores.append(0.0)
            continue
            
        chunk_row = tfidf_matrix[idx].toarray()[0]
        weights = []
        for word in np_words:
            if word in feature_index:
                weights.append(chunk_row[feature_index[word]])
                
        if weights:
            tfidf_scores.append(float(np.mean(weights)))
        else:
            tfidf_scores.append(0.0)
            
    # Step 4: Compute methodological keyword density
    indicators = getattr(settings, "METHODOLOGICAL_INDICATORS", [
        "framework", "approach", "finding", "contribution", "model",
        "theory", "evidence", "analysis", "procedure", "validation"
    ])
    
    keyword_densities = []
    for text in chunk_texts:
        words = text.lower().split()
        word_count = len(words)
        if word_count == 0:
            keyword_densities.append(0.0)
            continue
            
        count = 0
        for ind in indicators:
            count += text.lower().count(ind.lower())
        keyword_densities.append(count / word_count)
        
    # Step 5: Composite score & adaptive threshold
    tfidf_weight = getattr(settings, "SALIENCE_TFIDF_WEIGHT", 0.5)
    keyword_weight = getattr(settings, "SALIENCE_KEYWORD_WEIGHT", 0.5)
    
    composite_scores = []
    for i in range(len(all_chunks)):
        score = tfidf_weight * tfidf_scores[i] + keyword_weight * keyword_densities[i]
        composite_scores.append(score)
        
    comp_array = np.array(composite_scores)
    mean_val = comp_array.mean() if len(comp_array) > 0 else 0.0
    std_val = comp_array.std() if len(comp_array) > 0 else 0.0
    threshold = mean_val + 0.2 * std_val
    
    logger.info(f"Composite Salience Summary — Mean: {mean_val:.4f}, Std: {std_val:.4f}, Threshold: {threshold:.4f}")
    
    # Step 6: Flag items and construct records
    included_passage_ids = []
    records = []
    scores_list = []
    
    for idx, c in enumerate(all_chunks):
        passage_id = c["passage_id"]
        comp_score = composite_scores[idx]
        included = bool(comp_score >= threshold)
        
        if included:
            included_passage_ids.append(passage_id)
            
        records.append({
            "run_id": run_id,
            "passage_id": passage_id,
            "tfidf_score": tfidf_scores[idx],
            "keyword_density_score": keyword_densities[idx],
            "composite_salience": comp_score,
            "included": included
        })
        scores_list.append(records[-1])
        
    # Step 7: Batch upsert scores to Supabase salience_scores table
    client = get_client()
    try:
        logger.info(f"Saving {len(records)} salience scores to Supabase...")
        passage_ids = [r["passage_id"] for r in records]
        client.table("salience_scores").delete().in_("passage_id", passage_ids).execute()
        client.table("salience_scores").insert(records).execute()
        logger.info("Successfully saved salience scores to Supabase.")
    except Exception as e:
        logger.warning(f"Could not save salience scores to database: {e}")
        
    # Set state keys
    state["salience_filtered_passage_ids"] = included_passage_ids
    
    # Export local CSV
    export_salience_scores(scores_list, run_id)
    
    # Display Rich complete output
    elapsed_s = time.time() - start_time
    metrics = {
        "total_chunks_chunked": len(all_chunks),
        "included_salient_chunks": len(included_passage_ids),
        "excluded_chunks": len(all_chunks) - len(included_passage_ids),
        "adaptive_threshold": f"{threshold:.4f}",
        "retention_rate": f"{(len(included_passage_ids) / len(all_chunks) * 100) if all_chunks else 0:.1f}%",
        "elapsed_s": f"{elapsed_s:.2f}s"
    }
    stage_complete("Stage 3 — Salience Pre-Filtering", metrics, run_id, elapsed_s)
    
    return state
