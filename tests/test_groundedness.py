"""
Inspection and pass-rate validation script for GroundednessAgent checks.
"""

import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns
from db.supabase_client import get_client
from utils.logging_utils import get_logger
from config import settings

logger = get_logger("test_groundedness")

def run_groundedness_inspection(run_id: str = "audit_run_phase2"):
    """
    Analyzes groundedness results for a run, prints pass rate statistics,
    and generates a visual pie chart of verification outcomes.
    """
    logger.info(f"Starting Groundedness inspection for run_id: '{run_id}'...")
    
    supabase = get_client()
    try:
        # Fetch log entries
        res = supabase.table("groundedness_log").select("*").eq("run_id", run_id).execute()
        logs = res.data
        
        # Fetch codes to display
        codes_res = supabase.table("codes").select("*").eq("run_id", run_id).execute()
        codes_map = {c["id"]: c for c in codes_res.data}
    except Exception as e:
        logger.error(f"Failed to fetch groundedness logs: {str(e)}")
        return False

    if not logs:
        logger.warning("No groundedness verification logs found in the database for this run.")
        return False

    total_checked = len(logs)
    verified = sum(1 for l in logs if l["final_status"] == "verified")
    rejected = sum(1 for l in logs if l["final_status"] == "rejected")
    pass_rate = verified / total_checked if total_checked > 0 else 0.0

    logger.info(f"--- Groundedness Statistics ---")
    logger.info(f"Total Codes Checked: {total_checked}")
    logger.info(f"Verified: {verified} ({pass_rate:.1%})")
    logger.info(f"Rejected: {rejected} ({1 - pass_rate:.1%})")

    # Rejection reason breakdown
    rejection_reasons = [l["rejection_reason"] for l in logs if l["final_status"] == "rejected" and l.get("rejection_reason")]
    if rejection_reasons:
        from collections import Counter
        logger.info(f"Rejection Reason Breakdown: {dict(Counter(rejection_reasons))}")

    # Spot-check prints
    logger.info("--- Groundedness Spot-Checks ---")
    
    # Print up to 3 verified
    verified_logs = [l for l in logs if l["final_status"] == "verified"][:3]
    if verified_logs:
        logger.info("\n=== Sample Verified Codes ===")
        for idx, l in enumerate(verified_logs):
            c = codes_map.get(l["code_id"])
            if c:
                print(f"{idx+1}. Code: '{c['code']}'")
                print(f"   Quote: \"{c['verbatim_quote']}\"")
                print(f"   LLM Explanation: {l['explanation']}\n")

    # Print up to 3 rejected
    rejected_logs = [l for l in logs if l["final_status"] == "rejected"][:3]
    if rejected_logs:
        logger.info("=== Sample Rejected Codes ===")
        for idx, l in enumerate(rejected_logs):
            c = codes_map.get(l["code_id"])
            if c:
                print(f"{idx+1}. Code: '{c['code']}'")
                print(f"   Quote: \"{c['verbatim_quote']}\"")
                print(f"   Rejection Reason: {l['rejection_reason']}")
                print(f"   LLM Explanation: {l['explanation']}\n")

    # 2. Export verification outcomes pie chart
    os.makedirs(settings.EXPORT_DIR, exist_ok=True)
    plot_path = os.path.join(settings.EXPORT_DIR, f"groundedness_outcomes_{run_id}.png")

    plt.figure(figsize=(6, 6))
    labels = ["Verified", "Rejected"]
    sizes = [verified, rejected]
    colors = ["#2ec4b6", "#e71d36"]
    explode = (0.05, 0) if rejected > 0 else (0, 0)

    plt.pie(
        sizes, 
        explode=explode, 
        labels=labels, 
        colors=colors, 
        autopct="%1.1f%%", 
        startangle=140,
        textprops={'fontsize': 12, 'weight': 'bold'}
    )
    plt.title(f"Groundedness Verification Outcomes ({run_id})", fontsize=14, weight="bold")
    
    plt.savefig(plot_path, dpi=300, bbox_inches="tight")
    plt.close()
    
    logger.info(f"Saved verification outcomes plot to: {plot_path}")
    return True

if __name__ == "__main__":
    run_groundedness_inspection()
