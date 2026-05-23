"""
tests/test_salience.py — Standalone inspection script for salience scoring.
"""

import os
import sys
import uuid
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

# Add CWD to path
sys.path.append(os.getcwd())

from dotenv import load_dotenv
load_dotenv()

# Force auto-accept
os.environ["CGT_AUTO_ACCEPT"] = "true"

from config import settings
settings.MIN_PAPERS_TO_PROCEED = 1
settings.MAX_PAPERS_PER_QUERY = 3

from db.supabase_client import get_client
from agents.ingest_agent import ingest_agent
from agents.salience_filter_agent import salience_filter_agent

def main():
    run_id = f"salience_test_{uuid.uuid4().hex[:8]}"
    state = {
        "query": "computational grounded theory",
        "query_tag": "test_tag",
        "run_id": run_id,
        "total_llm_calls": 0,
        "errors": []
    }
    
    print("Step 1: Running IngestAgent...")
    state = ingest_agent(state)
    if state.get("errors"):
        print(f"IngestAgent failed: {state['errors']}")
        return
        
    print("\nStep 2: Running SalienceFilterAgent...")
    state = salience_filter_agent(state)
    if state.get("errors"):
        print(f"SalienceFilterAgent failed: {state['errors']}")
        return
        
    # Query scores from database
    client = get_client()
    db_resp = client.table("salience_scores").select("*").eq("run_id", run_id).execute()
    records = db_resp.data
    
    total_chunks = len(records)
    included = [r for r in records if r["included"]]
    excluded = [r for r in records if not r["included"]]
    scores = [r["composite_salience"] for r in records]
    
    print("\n" + "="*50)
    print("SALIENCE FILTER ANALYSIS REPORT")
    print("="*50)
    print(f"Total Chunks:        {total_chunks}")
    print(f"Included Chunks:     {len(included)}")
    print(f"Excluded Chunks:     {len(excluded)}")
    if total_chunks > 0:
        retention = len(included) / total_chunks * 100
        print(f"Retention Rate:      {retention:.1f}%")
        mean_score = np.mean(scores)
        std_score = np.std(scores)
        threshold = mean_score + 0.2 * std_score
        print(f"Mean Score:          {mean_score:.4f}")
        print(f"Std Dev:             {std_score:.4f}")
        print(f"Adaptive Threshold:  {threshold:.4f}")
    print("="*50)
    
    # Excerpts
    # Let's get the text of each chunk from the database
    db_chunks_resp = client.table("chunks").select("passage_id", "text").eq("run_id", run_id).execute()
    chunk_map = {c["passage_id"]: c["text"] for c in db_chunks_resp.data}
    
    # Sort records by composite score descending
    sorted_records = sorted(records, key=lambda x: x["composite_salience"], reverse=True)
    
    print("\nTOP 5 HIGHEST-SALIENCE CHUNKS:")
    for idx, r in enumerate(sorted_records[:5], start=1):
        txt = chunk_map.get(r["passage_id"], "")
        excerpt = txt[:120].replace('\n', ' ') + "..." if len(txt) > 120 else txt
        print(f"{idx}. Score: {r['composite_salience']:.4f} | ID: {r['passage_id']} | Text: {excerpt}")
        
    print("\nBOTTOM 5 LOWEST-SALIENCE CHUNKS:")
    for idx, r in enumerate(reversed(sorted_records[-5:]), start=1):
        txt = chunk_map.get(r["passage_id"], "")
        excerpt = txt[:120].replace('\n', ' ') + "..." if len(txt) > 120 else txt
        print(f"{idx}. Score: {r['composite_salience']:.4f} | ID: {r['passage_id']} | Text: {excerpt}")
        
    # Generate Plot
    if scores:
        plt.figure(figsize=(8, 5))
        plt.hist(scores, bins=15, color='royalblue', edgecolor='black', alpha=0.7)
        plt.axvline(threshold, color='red', linestyle='dashed', linewidth=2, label=f'Threshold ({threshold:.4f})')
        plt.title('Distribution of Salience Scores')
        plt.xlabel('Composite Salience Score')
        plt.ylabel('Chunk Count')
        plt.legend()
        
        plot_dir = os.path.join("outputs", run_id, "coding")
        os.makedirs(plot_dir, exist_ok=True)
        plot_path = os.path.join(plot_dir, "salience_histogram.png")
        plt.savefig(plot_path, dpi=150)
        plt.close()
        print(f"\nHistogram successfully saved to: {plot_path}")
        
    # Clean up DB
    print("\nCleaning up database records...")
    client.table("salience_scores").delete().eq("run_id", run_id).execute()
    client.table("chunks").delete().eq("run_id", run_id).execute()
    client.table("papers").delete().eq("run_id", run_id).execute()
    client.table("human_review_queue").delete().eq("run_id", run_id).execute()
    print("Database cleanup completed successfully.")

if __name__ == "__main__":
    main()
