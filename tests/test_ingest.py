"""
Inspection and visualization script for IngestAgent outputs.
Queries papers from Supabase, prints summary table, flags anomalies,
and generates publication year and journal distribution plots.
"""

import os
import sys
import json
import matplotlib
matplotlib.use('Agg')  # Force non-interactive Agg backend to avoid Tcl/Tk errors
import matplotlib.pyplot as plt
import seaborn as sns

# Reconfigure stdout to support UTF-8 on Windows terminal and prevent charmap encoding crashes
if hasattr(sys.stdout, 'reconfigure'):
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass

# Add root folder to sys.path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from dotenv import load_dotenv
load_dotenv()

from db.supabase_client import get_client
from utils.logging_utils import get_logger
from config import settings

logger = get_logger("test_ingest")

def inspect_ingest(run_id: str, query_tag: str) -> dict:
    """
    Queries, visualizes, and summarizes the ingested papers matching run_id.
    Saves plots to data/exports/ingest_inspection_{run_id}.png.
    """
    logger.info(f"Starting Ingest inspection for run_id: '{run_id}', tag: '{query_tag}'...")
    
    supabase = get_client()
    try:
        response = supabase.table("papers").select("*").eq("run_id", run_id).execute()
        papers = response.data
    except Exception as e:
        logger.error(f"Failed to query papers from Supabase: {str(e)}")
        return {"success": False, "error": str(e)}

    if not papers:
        logger.warning(f"No papers found in Supabase for run_id: '{run_id}'")
        return {"success": False, "error": "No papers found"}

    logger.info(f"Found {len(papers)} papers in database.")

    # 1. Print Summary Table
    print("\n" + "="*80)
    print(f"INGESTED PAPERS INSPECTION - RUN: {run_id}")
    print("="*80)
    print(f"{'#':<3} {'OpenAlex ID':<25} {'Title (truncated)':<40} {'Year':<5} {'Citations':<10}")
    print("-"*80)
    
    anomalies = []
    years = []
    journals = {}

    for idx, paper in enumerate(papers, start=1):
        title = paper.get("title") or "Untitled"
        title_trunc = title[:37] + "..." if len(title) > 40 else title
        year = paper.get("year") or 0
        citations = paper.get("citation_count") or 0
        openalex_id = paper.get("openalex_id", "").split("/")[-1]
        
        years.append(year)
        journal = paper.get("journal") or "Unknown"
        journals[journal] = journals.get(journal, 0) + 1

        # Flag anomaly if abstract is missing
        abstract = paper.get("abstract", "")
        if not abstract or len(abstract.strip()) < 10:
            anomalies.append({
                "openalex_id": paper.get("openalex_id"),
                "title": title,
                "issue": "Empty or extremely short abstract"
            })

        print(f"{idx:<3} {openalex_id:<25} {title_trunc:<40} {year:<5} {citations:<10}")

    print("-"*80)
    print(f"Total Papers inspected: {len(papers)}")
    print(f"Anomalies found: {len(anomalies)}")
    for a in anomalies:
        print(f"  [ANOMALY] [{a['openalex_id']}] '{a['title']}' -> {a['issue']}")
    print("="*80 + "\n")

    # 2. Plotting (Matplotlib & Seaborn)
    # Set premium styling
    sns.set_theme(style="whitegrid")
    fig, axes = plt.subplots(1, 2, figsize=(15, 6))

    # Plot A: Histogram of Publication Years
    sns.histplot(years, bins=max(1, max(years) - min(years) + 1) if years else 5, 
                 kde=False, ax=axes[0], color="#2b5c8f", edgecolor="black")
    axes[0].set_title("Publication Year Distribution", fontsize=14, fontweight="bold", pad=15)
    axes[0].set_xlabel("Year", fontsize=12)
    axes[0].set_ylabel("Count", fontsize=12)
    axes[0].ticklabel_format(useOffset=False, style='plain')
    
    # Plot B: Barplot of Top Journals/Sources
    sorted_journals = sorted(journals.items(), key=lambda x: x[1], reverse=True)[:8]
    j_names = [j[0][:20] + "..." if len(j[0]) > 20 else j[0] for j in sorted_journals]
    j_counts = [j[1] for j in sorted_journals]
    
    sns.barplot(x=j_counts, y=j_names, ax=axes[1], palette="Blues_r", hue=j_names, legend=False)
    axes[1].set_title("Top Journals / Publication Sources", fontsize=14, fontweight="bold", pad=15)
    axes[1].set_xlabel("Paper Count", fontsize=12)
    axes[1].set_ylabel("Source", fontsize=12)

    plt.tight_layout()
    
    # Create export directory
    export_dir = getattr(settings, 'EXPORT_DIR', 'data/exports')
    os.makedirs(export_dir, exist_ok=True)
    
    plot_path = os.path.join(export_dir, f"ingest_inspection_{run_id}.png")
    plt.savefig(plot_path, dpi=150)
    plt.close()
    logger.info(f"Saved inspection plots to: {plot_path}")

    # 3. Save Inspection Report to JSON
    report_data = {
        "run_id": run_id,
        "query_tag": query_tag,
        "total_papers": len(papers),
        "anomalies_count": len(anomalies),
        "anomalies": anomalies,
        "year_stats": {
            "min": min(years) if years else None,
            "max": max(years) if years else None,
            "average": sum(years)/len(years) if years else None
        },
        "sources": journals,
        "saved_plot_path": plot_path,
        "papers": papers  # Include complete paper metadata fields for all papers
    }
    
    report_path = os.path.join(export_dir, f"ingest_report_{run_id}.json")
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report_data, f, indent=2, ensure_ascii=False)
    logger.info(f"Saved inspection report to: {report_path}")

    return report_data

if __name__ == "__main__":
    # Test execution using latest run or default parameters
    inspect_ingest(run_id="test_run_123", query_tag="test_tag")
