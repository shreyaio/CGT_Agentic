"""
Inspection and confidence distribution visualization script for CodingAgent codes.
"""

import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns
from db.supabase_client import get_client
from utils.logging_utils import get_logger
from config import settings

logger = get_logger("test_coding")

def run_coding_inspection(run_id: str = "audit_run_phase3"):
    """
    Retrieves codes for a given run_id, prints a sample of 10 codes,
    and plots their confidence score distribution.
    """
    logger.info(f"Starting CodingAgent inspection for run_id: '{run_id}'...")
    
    supabase = get_client()
    try:
        res = supabase.table("codes").select("*").eq("run_id", run_id).execute()
        codes = res.data
    except Exception as e:
        logger.error(f"Failed to fetch codes: {str(e)}")
        return False

    if not codes:
        logger.warning("No codes found in database for this run.")
        return False

    logger.info(f"Retrieved {len(codes)} codes from database.")

    # 1. Print sample of 10 codes
    logger.info("--- Sample of up to 10 Codes & Verbatim Quotes ---")
    sample_size = min(10, len(codes))
    for idx, c in enumerate(codes[:sample_size]):
        print(f"{idx+1}. Code: '{c['code']}' | Confidence: {c['confidence']:.2f} | In-Vivo: {c['in_vivo']}")
        print(f"   Quote: \"{c['verbatim_quote']}\"")
        print(f"   Reasoning: {c['reasoning']}\n")

    # 2. Plot confidence distribution
    confidences = [c["confidence"] for c in codes]
    
    os.makedirs(settings.EXPORT_DIR, exist_ok=True)
    plot_path = os.path.join(settings.EXPORT_DIR, f"coding_confidence_{run_id}.png")

    plt.figure(figsize=(8, 5))
    sns.histplot(confidences, bins=10, kde=True, color="teal")
    plt.title(f"Qualitative Codes Confidence Score Distribution ({run_id})")
    plt.xlabel("Confidence Score")
    plt.ylabel("Frequency")
    plt.grid(True, linestyle="--", alpha=0.5)
    
    plt.savefig(plot_path, dpi=300, bbox_inches="tight")
    plt.close()
    
    logger.info(f"Saved confidence score distribution histogram to: {plot_path}")
    return True

if __name__ == "__main__":
    run_coding_inspection()
