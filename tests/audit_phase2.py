"""
Automated verification of Phase 2 Sensing Pipeline.
Retrieves the corpus stored in Phase 1, executes the SensingAgent node,
performs dimensional and structural database checks, and generates UMAP plots.
"""

import os
import sys
import json
from datetime import datetime

# Add root folder to sys.path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from dotenv import load_dotenv
load_dotenv()

from utils.logging_utils import get_logger
from config import settings
from graph.state import PipelineState
from agents.sensing_agent import sensing_agent
from db.supabase_client import get_client
from tests.test_sensing import visualize_sensing

logger = get_logger("audit_phase2")

# Reconfigure stdout to support UTF-8 on Windows terminal and prevent charmap encoding crashes
if hasattr(sys.stdout, 'reconfigure'):
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass

def run_audit():
    logger.info("Starting Phase 2 Sensing Pipeline Audit...")
    
    checks = {
        "chunks_stored": False,
        "no_null_embeddings": False,
        "embedding_dimensions_correct": False,
        "reasonable_chunk_count": False,
        "umap_visuals_generated": False,
        "embedding_models_valid": False
    }
    
    details = {}
    total_checks = 6
    run_id = "audit_run_phase2"
    source_run_id = "audit_run_phase1"

    # 1. Fetch papers stored in Supabase from Phase 1 to construct input state
    logger.info(f"Querying source papers from database (run_id: '{source_run_id}')...")
    supabase = get_client()
    try:
        db_resp = supabase.table("papers").select("*").eq("run_id", source_run_id).execute()
        source_papers = db_resp.data
    except Exception as e:
        logger.error(f"Failed to fetch source papers from Supabase: {str(e)}")
        return {
            "timestamp": datetime.now().isoformat(),
            "passed_checks": 0,
            "total_checks": total_checks,
            "success": False,
            "checks": checks,
            "details": {"setup_failure": f"Could not load papers from database: {str(e)}"}
        }

    if not source_papers:
        logger.error(f"No papers found in Supabase for run_id: '{source_run_id}'. Please run Phase 1 audit first!")
        return {
            "timestamp": datetime.now().isoformat(),
            "passed_checks": 0,
            "total_checks": total_checks,
            "success": False,
            "checks": checks,
            "details": {"setup_failure": "No source papers found. Seed the database by running tests/audit_phase1.py first."}
        }

    logger.info(f"Loaded {len(source_papers)} papers from database. Initializing state...")

    # Build PipelineState
    state: PipelineState = {
        "query": "grounded theory qualitative coding",
        "query_tag": "audit_test",
        "papers": source_papers,
        "paper_ids": [p["id"] for p in source_papers],
        "chunks_embedded": False,
        "chunk_count": 0,
        "codes": [],
        "coding_complete": False,
        "verified_codes": [],
        "rejected_codes": [],
        "groundedness_complete": False,
        "clusters": [],
        "noise_codes": [],
        "clustering_complete": False,
        "kg_nodes": [],
        "kg_edges": [],
        "relational_complete": False,
        "human_review_queue": [],
        "current_stage": "start",
        "errors": [],
        "run_id": run_id,
        "total_elapsed_seconds": 0.0
    }

    # 2. Delete any old chunks for this run_id first to ensure clean audit state
    try:
        supabase.table("chunks").delete().eq("run_id", run_id).execute()
    except Exception:
        pass

    # 3. Execute SensingAgent
    logger.info("Executing SensingAgent on state...")
    result_state = sensing_agent(state)
    
    if result_state.get("errors"):
        logger.error(f"SensingAgent returned errors: {result_state['errors']}")
        details["errors"] = result_state["errors"]

    # 4. Fetch the newly stored chunks for database-level checks
    logger.info("Fetching written chunks from Supabase...")
    try:
        chunks_resp = supabase.table("chunks").select("embedding, embedding_model").eq("run_id", run_id).execute()
        stored_chunks = chunks_resp.data
    except Exception as e:
        logger.error(f"Failed to fetch stored chunks from database: {str(e)}")
        stored_chunks = []

    # Check 1: Chunks stored
    logger.info("--- Check 1: Chunks Stored ---")
    if stored_chunks:
        logger.info(f"[PASS] Found {len(stored_chunks)} chunks written to Supabase.")
        checks["chunks_stored"] = True
        details["chunks_stored"] = f"Found {len(stored_chunks)} chunks stored."
    else:
        logger.error("[FAIL] No chunks found in database.")
        details["chunks_stored"] = "No chunks found."

    # Check 2: No null embeddings
    logger.info("--- Check 2: No Null Embeddings ---")
    if stored_chunks:
        has_null = any(c.get("embedding") is None for c in stored_chunks)
        if not has_null:
            logger.info("[PASS] Confirmed all chunks contain non-null embeddings.")
            checks["no_null_embeddings"] = True
            details["no_null_embeddings"] = "All embeddings are populated."
        else:
            logger.error("[FAIL] Found chunks with null embedding values.")
            details["no_null_embeddings"] = "Null embeddings detected."
    else:
        details["no_null_embeddings"] = "Skipped (No chunks)"

    # Check 3: Embedding dimensions correct
    logger.info("--- Check 3: Embedding Dimensions ---")
    if stored_chunks and checks["no_null_embeddings"]:
        dim_pass = True
        dimension_counts = {}
        
        for c in stored_chunks:
            emb = c["embedding"]
            if isinstance(emb, str):
                emb = [float(x) for x in emb.replace("[", "").replace("]", "").split(",")]
            
            dim = len(emb)
            model = c.get("embedding_model")
            
            dimension_counts[model] = dimension_counts.get(model, set())
            dimension_counts[model].add(dim)
            
            # Since pgvector column is vector(768), both models will return length 768.
            # MiniLM fallback logically represents 384 dimensions, but is zero-padded to 768 for storage compatibility.
            if dim != 768:
                dim_pass = False
                
        if dim_pass:
            logger.info("[PASS] All embeddings conform to correct physical storage dimension (768).")
            checks["embedding_dimensions_correct"] = True
            details["embedding_dimensions_correct"] = f"Dimensions verified: {dimension_counts}"
        else:
            logger.error(f"[FAIL] Physical dimension mismatch detected: {dimension_counts}")
            details["embedding_dimensions_correct"] = f"Mismatch: {dimension_counts}"
    else:
        details["embedding_dimensions_correct"] = "Skipped (No chunks)"

    # Check 4: Reasonable chunk count (at least paper_count * 1 chunks)
    logger.info("--- Check 4: Reasonable Chunk Count ---")
    if stored_chunks:
        paper_count = len(source_papers)
        target_count = paper_count * 1  # 1 chunk per paper is reasonable for mostly abstract-only corpora
        if len(stored_chunks) >= target_count:
            logger.info(f"[PASS] Chunk count ({len(stored_chunks)}) is reasonable (Target: >= {target_count}).")
            checks["reasonable_chunk_count"] = True
            details["reasonable_chunk_count"] = f"Count {len(stored_chunks)} satisfies target >= {target_count}."
        else:
            logger.error(f"[FAIL] Too few chunks generated: {len(stored_chunks)} (Target: >= {target_count}).")
            details["reasonable_chunk_count"] = f"Low chunk count: {len(stored_chunks)}"
    else:
        details["reasonable_chunk_count"] = "Skipped (No chunks)"

    # Check 5: UMAP Visuals generated
    logger.info("--- Check 5: UMAP Plot Generation ---")
    if stored_chunks:
        try:
            vis_result = visualize_sensing(run_id=run_id)
            if vis_result.get("success") and os.path.exists(vis_result["saved_plot_path"]):
                logger.info(f"[PASS] 2D UMAP scatter plot saved successfully to: {vis_result['saved_plot_path']}.")
                checks["umap_visuals_generated"] = True
                details["umap_visuals_generated"] = f"Plot saved at: {vis_result['saved_plot_path']}"
            else:
                logger.error(f"[FAIL] UMAP visualizer failed: {vis_result.get('error')}")
                details["umap_visuals_generated"] = f"Visualizer error: {vis_result.get('error')}"
        except Exception as e:
            logger.error(f"[FAIL] Exception in UMAP generation: {str(e)}")
            details["umap_visuals_generated"] = f"Exception: {str(e)}"
    else:
        details["umap_visuals_generated"] = "Skipped (No chunks)"

    # Check 6: Embedding models valid (specter2 or fallback_minilm)
    logger.info("--- Check 6: Embedding Models Valid ---")
    if stored_chunks:
        models_in_db = set(c.get("embedding_model") for c in stored_chunks)
        allowed_models = {"specter2", "fallback_minilm"}
        
        if models_in_db.issubset(allowed_models):
            logger.info(f"[PASS] Embedding models in database are valid: {models_in_db}")
            checks["embedding_models_valid"] = True
            details["embedding_models_valid"] = f"Verified models: {models_in_db}"
        else:
            logger.error(f"[FAIL] Unexpected embedding model values found: {models_in_db}")
            details["embedding_models_valid"] = f"Invalid models: {models_in_db}"
    else:
        details["embedding_models_valid"] = "Skipped (No chunks)"

    # Summary
    passed_checks = sum(1 for v in checks.values() if v is True)
    logger.info("========================================")
    logger.info(f"Phase 2 Audit: {passed_checks}/{total_checks} checks passed.")
    logger.info("========================================")

    # Save report
    export_dir = getattr(settings, 'EXPORT_DIR', 'data/exports')
    os.makedirs(export_dir, exist_ok=True)
    report_path = os.path.join(export_dir, "audit_phase2.json")
    
    report_data = {
        "timestamp": datetime.now().isoformat(),
        "passed_checks": passed_checks,
        "total_checks": total_checks,
        "success": passed_checks == total_checks,
        "checks": checks,
        "details": details
    }
    
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report_data, f, indent=2, ensure_ascii=False)
        
    logger.info(f"Audit report saved to: {report_path}")
    return report_data

if __name__ == "__main__":
    result = run_audit()
    sys.exit(0 if result["passed_checks"] == 6 else 1)
