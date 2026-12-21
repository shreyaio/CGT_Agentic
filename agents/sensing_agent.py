"""
SensingAgent node implementation for the CGT Multi-Agent Pipeline.
Reads papers (PDF full-text or reconstructed abstract), chunks text,
generates SPECTER2 embeddings (with MiniLM fallback), and writes to Supabase.
"""

import time
from typing import List, Dict
from config import settings
from db.supabase_client import get_client
from utils.logging_utils import get_logger
from graph.state import PipelineState
from utils.pdf_parser import extract_text_from_pdf
from utils.chunking import chunk_text
from models.embeddings import EmbeddingModel
from utils.observability import stage_complete

logger = get_logger("sensing_agent")

def save_chunks_to_db(chunks: List[Dict], run_id: str):
    """
    Inserts chunks into the Supabase chunks table in batches of 50.
    """
    if not chunks:
        return

    logger.info(f"Writing {len(chunks)} enriched chunks to Supabase...")
    supabase = get_client()

    records = []
    for c in chunks:
        records.append({
            "paper_id": c["paper_id"],
            "passage_id": c["passage_id"],
            "chunk_index": c["chunk_index"],
            "text": c["text"],
            "embedding": c["embedding"],
            "embedding_model": c["embedding_model"],
            "page_number": c.get("page_number"),
            "chunk_source": c.get("chunk_source", "abstract"),
            "run_id": run_id
        })

    # Execute in batches of 50
    batch_size = 50
    for i in range(0, len(records), batch_size):
        batch = records[i:i + batch_size]
        try:
            supabase.table("chunks").upsert(batch, on_conflict="passage_id").execute()
        except Exception as e:
            logger.error(f"Failed to upsert chunk batch starting at index {i}: {str(e)}")
            raise e

def sensing_agent(state: PipelineState) -> PipelineState:
    """
    SensingAgent node execution function.
    Processes papers, extracts text, chunks it, generates embeddings,
    and updates the Supabase chunks table.
    """
    logger.info("========================================")
    logger.info("STARTING SENSING AGENT MODULE (PHASE 5)")
    logger.info("========================================")

    state["current_stage"] = "sensing"
    papers = state.get("papers", [])
    paper_ids = state.get("paper_ids", [])
    run_id = state.get("run_id", "test_run")
    start_time = time.time()

    if not papers:
        logger.error("No papers found in state. Skipping sensing stage.")
        state["errors"].append("SensingAgent skipped: no papers in state.")
        return state

    # Initialize EmbeddingModel
    try:
        embedding_model = EmbeddingModel()
    except Exception as e:
        error_msg = f"Failed to initialize EmbeddingModel: {str(e)}"
        logger.error(error_msg)
        state["errors"].append(error_msg)
        return state

    all_chunks: List[Dict] = []

    # 1. Process each paper (Extract & Chunk)
    for idx, paper in enumerate(papers):
        db_uuid = paper_ids[idx] if idx < len(paper_ids) else None
        if not db_uuid:
            logger.warning(f"No Supabase UUID found for paper at index {idx}. Skipping.")
            continue

        title = paper.get("title") or "Untitled"
        ft_status = paper.get("fulltext_status", "abstract_only")
        pdf_path = paper.get("local_pdf_path")
        
        source_text = ""
        chunk_source = "abstract"

        if ft_status == "downloaded" and pdf_path:
            logger.info(f"Extracting text from PDF for: '{title}'...")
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
        all_chunks.extend(paper_chunks)

    if not all_chunks:
        logger.warning("No chunks were generated across all papers.")
        state["chunks_embedded"] = False
        state["chunk_count"] = 0
        return state

    # 2. Filter using state["salience_filtered_passage_ids"] (V2 DELTA)
    filtered_ids = set(state.get("salience_filtered_passage_ids", []))
    chunks_to_embed = [c for c in all_chunks if c["passage_id"] in filtered_ids]
    
    logger.info(f"Salience filtering: Retaining {len(chunks_to_embed)} out of {len(all_chunks)} total chunks for embedding.")

    if not chunks_to_embed:
        logger.warning("No chunks matched the salience filter passage IDs list.")
        state["chunks_embedded"] = True
        state["chunk_count"] = 0
        return state

    # 3. Batch embed only chunks_to_embed
    logger.info(f"Embedding a total of {len(chunks_to_embed)} chunks using SPECTER2 model...")
    try:
        emb_batch_size = getattr(settings, 'EMBEDDING_BATCH_SIZE', 16)
        
        enriched_chunks = []
        for i in range(0, len(chunks_to_embed), emb_batch_size):
            batch = chunks_to_embed[i:i + emb_batch_size]
            enriched_batch = embedding_model.embed_batch(batch, batch_size=emb_batch_size)
            enriched_chunks.extend(enriched_batch)
            
        # 4. Write enriched chunks to database
        save_chunks_to_db(enriched_chunks, run_id)
        
        state["chunks_embedded"] = True
        state["chunk_count"] = len(enriched_chunks)
        
        # Calculate stats for stage_complete
        fallback_count = sum(1 for c in enriched_chunks if c.get("embedding_model") == "fallback_minilm")
        elapsed_s = time.time() - start_time
        metrics = {
            "total_chunks": len(all_chunks),
            "embedded_chunks": len(enriched_chunks),
            "fallback_count": fallback_count,
            "elapsed_s": f"{elapsed_s:.2f}s"
        }
        stage_complete("Stage 3b — Chunk Embedding", metrics, run_id, elapsed_s)
        
        logger.info(f"Successfully embedded and saved {len(enriched_chunks)} chunks.")

    except Exception as e:
        error_msg = f"SensingAgent failed during embedding/writing stage: {str(e)}"
        logger.error(error_msg)
        state["errors"].append(error_msg)
        state["chunks_embedded"] = False

    return state
