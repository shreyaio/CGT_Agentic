"""
Automated verification of Phase 1 Ingest Pipeline.
Runs the IngestAgent under test parameters, performs schema validation,
and invokes the visual inspector test.
"""

import os
import sys
import json
from datetime import datetime

# Reconfigure stdout to support UTF-8 on Windows terminal and prevent charmap encoding crashes
if hasattr(sys.stdout, 'reconfigure'):
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass

# Add root folder to sys.path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

# Enforce non-interactive mode for human intervention step
os.environ["CGT_AUTO_ACCEPT"] = "true"

from dotenv import load_dotenv
load_dotenv()

from utils.logging_utils import get_logger
from config import settings
from graph.state import PipelineState
from agents.ingest_agent import ingest_agent
from tests.test_ingest import inspect_ingest
from db.supabase_client import get_client

logger = get_logger("audit_phase1")

def run_audit():
    logger.info("Starting Phase 1 Ingest Pipeline Audit...")
    
    checks = {
        "papers_fetched_min": False,
        "abstracts_reconstructed": False,
        "doaj_field_populated": False,
        "run_id_stored": False,
        "inspector_visuals_generated": False
    }
    
    details = {}
    total_checks = 5
    
    # 0. Initialize PipelineState
    state: PipelineState = {
        "query": "grounded theory qualitative coding",
        "query_tag": "audit_test",
        "papers": [],
        "paper_ids": [],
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
        "run_id": "audit_run_phase1",
        "total_elapsed_seconds": 0.0
    }

    # 1. Run the IngestAgent
    logger.info("Executing IngestAgent on state...")
    result_state = ingest_agent(state)
    
    if result_state.get("errors"):
        logger.error(f"IngestAgent returned errors: {result_state['errors']}")
        details["errors"] = result_state["errors"]
    
    papers = result_state.get("papers", [])
    paper_ids = result_state.get("paper_ids", [])
    
    # Check 1: Verifies at least 5 papers are fetched
    logger.info("--- Check 1: Minimum Papers Fetched ---")
    if len(papers) >= 5:
        logger.info(f"[PASS] Fetched {len(papers)} papers (Target: >= 5).")
        checks["papers_fetched_min"] = True
        details["papers_fetched_min"] = f"Fetched {len(papers)} papers."
    else:
        logger.error(f"[FAIL] Fetched only {len(papers)} papers (Target: >= 5).")
        details["papers_fetched_min"] = f"Insufficient papers: {len(papers)}"

    # Check 2: Verifies abstract reconstruction worked (abstract length > 100 on at least one paper)
    logger.info("--- Check 2: Abstract Reconstruction ---")
    has_good_abstract = False
    max_len = 0
    for p in papers:
        abstract = p.get("abstract", "")
        if len(abstract) > 100:
            has_good_abstract = True
            max_len = max(max_len, len(abstract))
            
    if has_good_abstract:
        logger.info(f"[PASS] Abstract reconstruction validated. Max reconstructed length: {max_len} chars.")
        checks["abstracts_reconstructed"] = True
        details["abstracts_reconstructed"] = f"Max abstract length: {max_len} chars."
    else:
        logger.error("[FAIL] No paper has a reconstructed abstract exceeding 100 characters.")
        details["abstracts_reconstructed"] = "No abstracts met the length requirement."

    # Check 3: Verifies DOAJ field is populated/evaluated
    logger.info("--- Check 3: DOAJ Fields Checked ---")
    has_doaj_field = False
    for p in papers:
        # Check if is_in_doaj is a boolean value
        if isinstance(p.get("is_in_doaj"), bool):
            has_doaj_field = True
            break
            
    if has_doaj_field:
        logger.info("[PASS] DOAJ cross-referencing field is correctly evaluated as boolean.")
        checks["doaj_field_populated"] = True
        details["doaj_field_populated"] = "is_in_doaj successfully populated as boolean."
    else:
        logger.error("[FAIL] DOAJ check field was not evaluated as boolean.")
        details["doaj_field_populated"] = "Field was missing or not a boolean type."

    # Check 4: Verifies run_id is stored on all records in database
    logger.info("--- Check 4: DB Run ID Retention ---")
    if paper_ids:
        try:
            supabase = get_client()
            db_response = supabase.table("papers").select("run_id").eq("run_id", "audit_run_phase1").execute()
            records = db_response.data
            
            if len(records) == len(paper_ids) and all(r.get("run_id") == "audit_run_phase1" for r in records):
                logger.info(f"[PASS] Database confirmed storing correct run_id ('audit_run_phase1') for all {len(records)} papers.")
                checks["run_id_stored"] = True
                details["run_id_stored"] = "Verified in database."
            else:
                logger.error(f"[FAIL] DB record count ({len(records)}) does not match expected list ({len(paper_ids)}).")
                details["run_id_stored"] = f"DB count: {len(records)}, expected: {len(paper_ids)}"
        except Exception as e:
            logger.error(f"[FAIL] Could not query database to verify run_id: {str(e)}")
            details["run_id_stored"] = f"DB verification query failed: {str(e)}"
    else:
        logger.error("[SKIP] Skipped Check 4: IngestAgent did not return any database paper IDs.")
        details["run_id_stored"] = "Skipped (No paper IDs)"

    # Check 5: Calls test_ingest.py logic inline and saves plots
    logger.info("--- Check 5: Inline Visual Inspector execution ---")
    if checks["run_id_stored"]:
        try:
            inspector_report = inspect_ingest(run_id="audit_run_phase1", query_tag="audit_test")
            if inspector_report.get("saved_plot_path") and os.path.exists(inspector_report["saved_plot_path"]):
                logger.info(f"[PASS] Inspection plot generated and saved to: {inspector_report['saved_plot_path']}")
                checks["inspector_visuals_generated"] = True
                details["inspector_visuals_generated"] = f"Plot generated at: {inspector_report['saved_plot_path']}"
            else:
                logger.error("[FAIL] Inspection report generated but plot path is missing or invalid.")
                details["inspector_visuals_generated"] = "Plot file not found on disk."
        except Exception as e:
            logger.error(f"[FAIL] Visual inspector execution failed: {str(e)}")
            details["inspector_visuals_generated"] = f"Inspector error: {str(e)}"
    else:
        logger.warning("[SKIP] Skipped Check 5: Cannot run inspector without valid papers in DB.")
        details["inspector_visuals_generated"] = "Skipped (No papers stored)"

    # Summary
    passed_checks = sum(1 for v in checks.values() if v is True)
    logger.info("========================================")
    logger.info(f"Phase 1 Audit: {passed_checks}/{total_checks} checks passed.")
    logger.info("========================================")

    # Save to export folder
    export_dir = getattr(settings, 'EXPORT_DIR', 'data/exports')
    os.makedirs(export_dir, exist_ok=True)
    report_path = os.path.join(export_dir, "audit_phase1.json")
    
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
    sys.exit(0 if result["passed_checks"] == 5 else 1)
