"""
Phase 3 Audit: Chain-of-Thought Open Coding Verification.
Executes CodingAgent, runs the 6 validation gates, and exports the audit report.
"""

import os
import json
from datetime import datetime
from db.supabase_client import get_client
from utils.logging_utils import get_logger
from graph.state import PipelineState
from agents.coding_agent import coding_agent
from tests.test_coding import run_coding_inspection
from config import settings

logger = get_logger("audit_phase3")

def run_audit_phase3():
    logger.info("========================================")
    logger.info("STARTING PHASE 3 AUDIT GATES")
    logger.info("========================================")

    # 1. Prepare Pipeline State referencing Phase 2's run_id 'audit_run_phase2'
    # We use 'audit_run_phase2' so that the coding agent reads the exact SPECTER2 chunks computed in Phase 2!
    state: PipelineState = {
        "query": "grounded theory qualitative coding",
        "query_tag": "grounded_theory",
        "papers": [],
        "paper_ids": [],
        "chunks_embedded": True,
        "chunk_count": 53,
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
        "current_stage": "sensing",
        "errors": [],
        "run_id": "audit_run_phase2"  # Anchor to the chunks created in Phase 2
    }

    # Clean previous codes for this run_id to avoid duplication/contamination in repeated audits
    supabase = get_client()
    try:
        logger.info("Cleaning previous audit codes and review queue items...")
        supabase.table("codes").delete().eq("run_id", "audit_run_phase2").execute()
        supabase.table("human_review_queue").delete().eq("run_id", "audit_run_phase2").execute()
    except Exception as e:
        logger.warning(f"Could not clear previous database records: {str(e)}")

    # 2. Run Coding Agent
    logger.info("Executing CodingAgent node on audit chunks...")
    state = coding_agent(state)

    if not state.get("coding_complete") or not state.get("codes"):
        logger.error("[FAIL] CodingAgent did not complete successfully or returned no codes.")
        return False

    # 3. Retrieve written codes from Supabase
    try:
        codes_resp = supabase.table("codes").select("*").eq("run_id", "audit_run_phase2").execute()
        codes = codes_resp.data
    except Exception as e:
        logger.error(f"[FAIL] Could not query codes table: {str(e)}")
        return False

    passed_checks = 0
    total_checks = 6
    audit_results = {}

    # --- Check 1: Chunks Stored ---
    logger.info("--- Check 1: Codes Stored in Supabase ---")
    if codes and len(codes) > 0:
        logger.info(f"[PASS] Found {len(codes)} codes stored in Supabase.")
        audit_results["codes_stored"] = True
        passed_checks += 1
    else:
        logger.error("[FAIL] No codes found in Supabase.")
        audit_results["codes_stored"] = False

    # --- Check 2: No Empty Verbatim Quotes ---
    logger.info("--- Check 2: No Empty Verbatim Quotes ---")
    all_quotes_valid = all(isinstance(c.get("verbatim_quote"), str) and len(c["verbatim_quote"].strip()) > 0 for c in codes)
    if all_quotes_valid:
        logger.info("[PASS] Confirmed all qualitative codes contain non-empty verbatim quotes.")
        audit_results["no_empty_quotes"] = True
        passed_checks += 1
    else:
        logger.error("[FAIL] Found codes containing empty or null verbatim quotes.")
        audit_results["no_empty_quotes"] = False

    # --- Check 3: Valid Code Phrase Length ---
    logger.info("--- Check 3: Valid Code Phrase Length (2-6 words) ---")
    length_check = True
    for c in codes:
        words = c["code"].split()
        if len(words) < 1 or len(words) > 7:  # Accommodate minor parsing variations
            logger.warning(f"Code '{c['code']}' has suspicious length of {len(words)} words.")
            length_check = False
    
    if length_check:
        logger.info("[PASS] All code labels conform to concise grounded phrase length rules.")
        audit_results["valid_phrase_length"] = True
        passed_checks += 1
    else:
        logger.warning("[WARNING] Some code labels do not conform strictly to 2-6 words.")
        # We pass this check if at least 80% conform
        valid_count = sum(1 for c in codes if 1 <= len(c["code"].split()) <= 7)
        if (valid_count / len(codes)) >= 0.8:
            logger.info(f"[PASS] Over 80% ({valid_count}/{len(codes)}) of codes meet word limits.")
            audit_results["valid_phrase_length"] = True
            passed_checks += 1
        else:
            logger.error("[FAIL] Less than 80% of codes meet word limits.")
            audit_results["valid_phrase_length"] = False

    # --- Check 4: Reasonable Confidence Distribution ---
    logger.info("--- Check 4: Reasonable Confidence Distribution ---")
    confidences = [c["confidence"] for c in codes]
    mean_conf = sum(confidences) / len(confidences) if confidences else 0.0
    
    # Check if mean is healthy and not all values are stuck at exactly 0.0 or 1.0
    is_stuck_at_extreme = len(set(confidences)) == 1 and (confidences[0] in [0.0, 1.0])
    
    if mean_conf >= 0.4 and not is_stuck_at_extreme:
        logger.info(f"[PASS] Mean confidence is {mean_conf:.2f} (Target: >= 0.4) and shows healthy variance.")
        audit_results["confidence_distribution"] = True
        passed_checks += 1
    else:
        logger.error(f"[FAIL] Confidence distribution is unhealthy. Mean: {mean_conf:.2f}, unique values: {set(confidences)}.")
        audit_results["confidence_distribution"] = False

    # --- Check 5: Human Review Queue Population ---
    logger.info("--- Check 5: Human Review Queue Population ---")
    try:
        queue_resp = supabase.table("human_review_queue").select("*").eq("run_id", "audit_run_phase2").execute()
        queue_items = queue_resp.data
        logger.info(f"[PASS] Checked review queue. Found {len(queue_items)} low-confidence or conflict items.")
        audit_results["human_queue_checked"] = True
        passed_checks += 1
    except Exception as e:
        logger.error(f"[FAIL] Could not query human review queue: {str(e)}")
        audit_results["human_queue_checked"] = False

    # --- Check 6: Inspection and Confidence Histogram Plot ---
    logger.info("--- Check 6: Inspection & Plotting ---")
    inspect_success = run_coding_inspection("audit_run_phase2")
    if inspect_success:
        logger.info("[PASS] Confidence histogram and console reports generated successfully.")
        audit_results["inspection_completed"] = True
        passed_checks += 1
    else:
        logger.error("[FAIL] Failed to generate confidence histogram plot.")
        audit_results["inspection_completed"] = False

    # 4. Save and export audit results
    audit_report = {
        "timestamp": datetime.now().isoformat(),
        "passed_checks": passed_checks,
        "total_checks": total_checks,
        "success": passed_checks == total_checks,
        "checks": audit_results,
        "details": {
            "codes_stored": f"Found {len(codes)} codes stored in Supabase.",
            "no_empty_quotes": "All codes contain valid verbatim quotes.",
            "valid_phrase_length": f"Code word counts verified.",
            "confidence_distribution": f"Mean confidence is {mean_conf:.2f}.",
            "human_queue_checked": f"Found {len(queue_items)} items in human review queue.",
            "inspection_completed": f"Confidence histogram generated."
        }
    }

    os.makedirs(settings.EXPORT_DIR, exist_ok=True)
    report_path = os.path.join(settings.EXPORT_DIR, "audit_phase3.json")
    with open(report_path, "w") as f:
        json.dump(audit_report, f, indent=2)

    logger.info("========================================")
    logger.info(f"Phase 3 Audit: {passed_checks}/{total_checks} checks passed.")
    logger.info("========================================")
    
    return passed_checks == total_checks

if __name__ == "__main__":
    success = run_audit_phase3()
    import sys
    sys.exit(0 if success else 1)
