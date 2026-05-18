"""
SensingAgent node implementation for the CGT Multi-Agent Pipeline.
Reads papers (PDF full-text or reconstructed abstract), chunks text,
generates SPECTER2 embeddings (with MiniLM fallback), and writes to Supabase.
"""

from typing import List, Dict
from config import settings
from db.supabase_client import get_client
from utils.logging_utils import get_logger
from graph.state import PipelineState
from utils.pdf_parser import extract_text_from_pdf
from utils.chunking import chunk_text
from models.embeddings import EmbeddingModel

logger = get_logger("sensing_agent")

def save_chunks_to_db(chunks: List[Dict], run_id: str):
    """
    Inserts chunks into the Supabase chunks table in batches of 50.
    """
    if not chunks:
        return

    logger.info(f"Writing {len(chunks)} chunks to Supabase in batches of 50...")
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
            "page_number": c["page_number"],
            "chunk_source": c["chunk_source"],
            "run_id": run_id
        })

    # Execute in batches of 50
    batch_size = 50
    for i in range(0, len(records), batch_size):
        batch = records[i:i + batch_size]
        try:
            logger.info(f"Upserting chunk batch {i//batch_size + 1} ({len(batch)} records)...")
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
    logger.info("STARTING SENSING AGENT MODULE (PHASE 2)")
    logger.info("========================================")

    state["current_stage"] = "sensing"
    papers = state.get("papers", [])
    paper_ids = state.get("paper_ids", [])
    run_id = state.get("run_id", "test_run")

    if not papers:
        logger.error("No papers found in state. Skipping sensing stage.")
        state["errors"].append("SensingAgent skipped: no papers in state.")
        return state

    if len(papers) != len(paper_ids):
        logger.warning(f"Mismatch between papers count ({len(papers)}) and paper IDs count ({len(paper_ids)}). Processing sequentially by index.")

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
        # Map to Supabase UUID
        db_uuid = paper_ids[idx] if idx < len(paper_ids) else None
        if not db_uuid:
            logger.warning(f"No Supabase UUID found for paper at index {idx}. Skipping.")
            continue

        title = paper.get("title") or "Untitled"
        ft_status = paper.get("fulltext_status", "abstract_only")
        pdf_path = paper.get("local_pdf_path")
        
        source_text = ""
        chunk_source = "abstract"

        # Determine source text (PDF if downloaded, else abstract)
        if ft_status == "downloaded" and pdf_path:
            logger.info(f"[{idx+1}/{len(papers)}] Extracting full-text from PDF for: '{title}'...")
            source_text = extract_text_from_pdf(pdf_path)
            chunk_source = "fulltext"
            
            if not source_text:
                logger.warning(f"PDF extraction yielded empty text. Falling back to abstract.")
                source_text = paper.get("abstract", "")
                chunk_source = "abstract"
        else:
            logger.info(f"[{idx+1}/{len(papers)}] Using abstract text for: '{title}'...")
            source_text = paper.get("abstract", "")
            chunk_source = "abstract"

        if not source_text or not source_text.strip():
            logger.warning(f"No source text available for paper '{title}'. Skipping chunking.")
            continue

        # Chunk the text
        paper_chunks = chunk_text(source_text, db_uuid, chunk_source)
        all_chunks.extend(paper_chunks)

    if not all_chunks:
        logger.warning("No chunks were generated across all papers.")
        state["chunks_embedded"] = False
        state["chunk_count"] = 0
        return state

    # 2. Batch embed all chunks using SPECTER2 (or MiniLM fallback)
    logger.info(f"Embedding a total of {len(all_chunks)} chunks using SPECTER2 model...")
    try:
        emb_batch_size = getattr(settings, 'EMBEDDING_BATCH_SIZE', 16)
        
        # We process in batches of EMBEDDING_BATCH_SIZE
        enriched_chunks = []
        for i in range(0, len(all_chunks), emb_batch_size):
            batch = all_chunks[i:i + emb_batch_size]
            enriched_batch = embedding_model.embed_batch(batch, batch_size=emb_batch_size)
            enriched_chunks.extend(enriched_batch)
            
        # 3. Write chunks and embeddings to database in batches of 50
        save_chunks_to_db(enriched_chunks, run_id)
        
        state["chunks_embedded"] = True
        state["chunk_count"] = len(enriched_chunks)
        logger.info(f"Successfully processed and stored {len(enriched_chunks)} chunks.")

    except Exception as e:
        error_msg = f"SensingAgent failed during embedding/writing stage: {str(e)}"
        logger.error(error_msg)
        state["errors"].append(error_msg)
        state["chunks_embedded"] = False

    return state
