"""
test_groundedness_v2.py — Test script for Groundedness Agent V2.
"""

import os
import sys
import argparse
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from typing import Dict, Any, List
from collections import Counter

# Add CWD to sys path
sys.path.append(os.getcwd())

from config import settings
from db.supabase_client import get_client
from utils.logging_utils import get_logger

logger = get_logger("test_groundedness_v2")

def run_tests():
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-id", type=str, default=None, help="The active CGT run ID to audit")
    args = parser.parse_args()
    
    client = get_client()
    run_id = args.run_id
    
    if not run_id:
        try:
            resp = client.table("runs").select("id").order("created_at", desc=True).limit(1).execute()
            if resp.data:
                run_id = resp.data[0]["id"]
            else:
                run_id = "test_run"
        except Exception:
            run_id = "test_run"
            
    print(f"Running Groundedness V2 test audit for run_id: '{run_id}'...")
    
    # 1. Fetch codes
    try:
        codes_resp = client.table("codes").select("*").eq("run_id", run_id).execute()
        codes = codes_resp.data or []
    except Exception as e:
        print(f"Error querying codes: {e}")
        return
        
    if not codes:
        print(f"No codes found in Supabase for run_id: {run_id}. Please run the pipeline first!")
        return
        
    print(f"Found {len(codes)} codes in database.")
    
    # Extract scores
    S_scores = [c.get("semantic_support_score") for c in codes if c.get("semantic_support_score") is not None]
    E_scores = [c.get("entailment_score") for c in codes if c.get("entailment_score") is not None]
    C_scores = [c.get("contradiction_score") for c in codes if c.get("contradiction_score") is not None]
    G_scores = [c.get("groundedness_score") for c in codes if c.get("groundedness_score") is not None]
    
    if not S_scores:
        print("Codes do not have groundedness v2 scores yet!")
        return
        
    print("\n" + "="*50)
    print("S/E/C/G SCORE DISTRIBUTIONS")
    print("="*50)
    for name, arr in [("Semantic Support (S)", S_scores),
                      ("Entailment (E)", E_scores),
                      ("Contradiction (C)", C_scores),
                      ("Composite Groundedness (G)", G_scores)]:
        print(f"{name}:")
        print(f"  Mean: {np.mean(arr):.4f}")
        print(f"  Std:  {np.std(arr):.4f}")
        print(f"  Min:  {np.min(arr):.4f}")
        print(f"  Max:  {np.max(arr):.4f}")
        
    # Epistemic status breakdown
    statuses = [c.get("epistemic_status") for c in codes if c.get("epistemic_status") is not None]
    counts = Counter(statuses)
    total = len(statuses)
    
    print("\n" + "="*50)
    print("EPISTEMIC STATUS BREAKDOWN")
    print("="*50)
    for status, count in counts.items():
        pct = (count / total) * 100
        print(f"{status:<15}: {count:<4} ({pct:.1f}%)")
        
    # Example codes per epistemic category
    print("\n" + "="*50)
    print("EXAMPLE CODES PER EPISTEMIC CATEGORY")
    print("="*50)
    unique_statuses = set(statuses)
    for status in unique_statuses:
        status_codes = [c for c in codes if c.get("epistemic_status") == status][:2]
        print(f"\nEpistemic Category: {status.upper()}")
        for sc in status_codes:
            print(f"  - Code: '{sc.get('code')}'")
            print(f"    Quote: \"{sc.get('verbatim_quote', '')[:100]}...\"")
            print(f"    Scores: G={sc.get('groundedness_score', 0.0):.3f} | S={sc.get('semantic_support_score', 0.0):.3f} | E={sc.get('entailment_score', 0.0):.3f} | C={sc.get('contradiction_score', 0.0):.3f}")
            
    # Flag tension clusters
    try:
        clusters_resp = client.table("clusters").select("*").eq("run_id", run_id).execute()
        clusters = clusters_resp.data or []
    except Exception as e:
        clusters = []
        
    tension_clusters = [cl for cl in clusters if cl.get("is_tension_cluster") is True]
    
    print("\n" + "="*50)
    print("TENSION CLUSTERS IDENTIFIED")
    print("="*50)
    if tension_clusters:
        for tc in tension_clusters:
            print(f"  - Cluster Index: {tc.get('cluster_index')} | Label: '{tc.get('cluster_label')}' | Coherence: {tc.get('coherence_score', 0.0):.3f}")
    else:
        print("  None detected.")
        
    # Plot 4-panel histogram
    print("\nGenerating 4-panel score distributions plot...")
    fig, axs = plt.subplots(2, 2, figsize=(10, 8))
    
    axs[0, 0].hist(S_scores, bins=10, color='skyblue', edgecolor='black')
    axs[0, 0].set_title('Semantic Support (S) Score')
    axs[0, 0].set_xlabel('Score')
    axs[0, 0].set_ylabel('Frequency')
    
    axs[0, 1].hist(E_scores, bins=10, color='lightgreen', edgecolor='black')
    axs[0, 1].set_title('Entailment (E) Score')
    axs[0, 1].set_xlabel('Score')
    axs[0, 1].set_ylabel('Frequency')
    
    axs[1, 0].hist(C_scores, bins=10, color='salmon', edgecolor='black')
    axs[1, 0].set_title('Contradiction (C) Score')
    axs[1, 0].set_xlabel('Score')
    axs[1, 0].set_ylabel('Frequency')
    
    axs[1, 1].hist(G_scores, bins=10, color='violet', edgecolor='black')
    axs[1, 1].set_title('Composite Groundedness (G) Score')
    axs[1, 1].set_xlabel('Score')
    axs[1, 1].set_ylabel('Frequency')
    
    plt.tight_layout()
    
    plot_dir = os.path.join("outputs", run_id, "groundedness")
    os.makedirs(plot_dir, exist_ok=True)
    plot_path = os.path.join(plot_dir, "score_distributions.png")
    plt.savefig(plot_path)
    plt.close()
    
    print(f"Saved score distribution plot to: {plot_path}")
    print("\nTest Script Execution Completed Successfully!")

if __name__ == "__main__":
    run_tests()
