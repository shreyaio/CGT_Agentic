"""
evaluation_agent.py — Stage 8 Evaluation Agent node.
Runs baselines, evaluates V2 system, exports comparisons and researcher spot-checks.
"""

import os
import csv
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from typing import List, Dict

from config import settings
from db.supabase_client import get_client
from utils.logging_utils import get_logger
from graph.state import PipelineState
from utils.observability import stage_complete

# Import baselines
from evaluation.baseline_tfidf import run_baseline_tfidf
from evaluation.baseline_embeddings import run_baseline_embeddings
from evaluation.baseline_single_agent import run_baseline_single_agent

# Import metrics
from evaluation.metrics import (
    cluster_coherence,
    inter_cluster_distance,
    cluster_count_stability,
    traceability_rate,
    spot_check_sampler,
    epistemic_calibration_score,
    contradiction_recall
)

logger = get_logger("evaluation_agent")

def evaluation_agent(state: PipelineState) -> PipelineState:
    """
    Stage 8: Evaluation Agent execution node.
    Runs Tf-Idf, Embeddings, and Single-Agent baselines against the V2 Multi-Agent system.
    Generates comparison tables, plots, and qualitative researcher spot-checks.
    """
    logger.info("========================================")
    logger.info("STARTING EVALUATION AGENT (STAGE 8)")
    logger.info("========================================")
    
    state["current_stage"] = "evaluation"
    run_id = state.get("run_id", "test_run")
    query = state.get("query", "qualitative analysis")
    supabase = get_client()
    
    # 1. Fetch verified codes and embeddings for V2 System
    try:
        codes_resp = supabase.table("codes").select("*").eq("run_id", run_id).eq("groundedness_status", "verified").execute()
        verified_codes = codes_resp.data or []
    except Exception as e:
        logger.error(f"Failed to query verified codes: {e}")
        verified_codes = []
        
    if not verified_codes:
        logger.warning("No verified codes found. Evaluation skipped.")
        state["errors"].append("EvaluationAgent skipped: no verified codes available.")
        return state
        
    # Get passage embeddings for metrics evaluation
    from agents.clustering_agent import get_code_embeddings
    aligned_codes, embeddings = get_code_embeddings(verified_codes)
    
    v2_coherence = 0.0
    v2_inter_dist = 0.0
    v2_stability = 0.0
    v2_traceability = 0.0
    v2_clusters_count = 0
    
    if len(aligned_codes) > 0:
        # Group by cluster ID
        labels_list = []
        cluster_id_to_num = {}
        for c in aligned_codes:
            cid = c.get("cluster_id") or "noise"
            if cid not in cluster_id_to_num:
                cluster_id_to_num[cid] = len(cluster_id_to_num)
            labels_list.append(cluster_id_to_num[cid])
            
        labels = np.array(labels_list)
        
        v2_coherence = cluster_coherence(embeddings, labels)
        v2_inter_dist = inter_cluster_distance(embeddings, labels)
        v2_stability = cluster_count_stability(embeddings)
        v2_traceability = traceability_rate(aligned_codes)
        v2_clusters_count = len(set(labels_list) - {cluster_id_to_num.get("noise")})
        
    # 2. Run Baselines
    logger.info("Executing baseline runs...")
    tfidf_res = run_baseline_tfidf(run_id)
    embeddings_res = run_baseline_embeddings(run_id)
    single_agent_res = run_baseline_single_agent(run_id, query)
    
    # 3. Compile Comparison Metrics
    methods_data = []
    
    # Baseline 1: TF-IDF
    methods_data.append({
        "Method": tfidf_res.get("method", "TF-IDF + K-Means"),
        "Clusters Count": tfidf_res.get("clusters_count", 0),
        "Coherence": tfidf_res.get("coherence", 0.0),
        "Inter-Cluster Distance": tfidf_res.get("inter_cluster_distance", 0.0),
        "Stability": tfidf_res.get("stability", 0.0),
        "Traceability": tfidf_res.get("traceability", 0.0),
        "Epistemic Calibration": float("nan"),
        "Contradiction Recall": float("nan")
    })
    
    # Baseline 2: Embeddings
    methods_data.append({
        "Method": embeddings_res.get("method", "Embeddings + K-Means"),
        "Clusters Count": embeddings_res.get("clusters_count", 0),
        "Coherence": embeddings_res.get("coherence", 0.0),
        "Inter-Cluster Distance": embeddings_res.get("inter_cluster_distance", 0.0),
        "Stability": embeddings_res.get("stability", 0.0),
        "Traceability": embeddings_res.get("traceability", 0.0),
        "Epistemic Calibration": float("nan"),
        "Contradiction Recall": float("nan")
    })
    
    # Baseline 3: Single-Agent
    methods_data.append({
        "Method": single_agent_res.get("method", "Single-Agent LangChain"),
        "Clusters Count": single_agent_res.get("clusters_count", 0),
        "Coherence": single_agent_res.get("coherence", 0.0),
        "Inter-Cluster Distance": single_agent_res.get("inter_cluster_distance", 0.0),
        "Stability": single_agent_res.get("stability", 0.0),
        "Traceability": single_agent_res.get("traceability", 0.0),
        "Epistemic Calibration": float("nan"),
        "Contradiction Recall": float("nan")
    })
    
    # System: CGT V2 Multi-Agent
    methods_data.append({
        "Method": "CGT Multi-Agent V2",
        "Clusters Count": v2_clusters_count,
        "Coherence": v2_coherence,
        "Inter-Cluster Distance": v2_inter_dist,
        "Stability": v2_stability,
        "Traceability": v2_traceability,
        "Epistemic Calibration": float("nan"), # Pending human annotations
        "Contradiction Recall": float("nan")   # Pending human annotations
    })
    
    # Create outputs evaluation directory
    eval_dir = os.path.join("outputs", run_id, "evaluation")
    os.makedirs(eval_dir, exist_ok=True)
    
    # 4. Save baseline_comparison.csv
    csv_path = os.path.join(eval_dir, "baseline_comparison.csv")
    try:
        with open(csv_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow([
                "method", "clusters_count", "coherence", 
                "inter_cluster_distance", "stability", "traceability",
                "epistemic_calibration", "contradiction_recall"
            ])
            for m in methods_data:
                writer.writerow([
                    m["Method"],
                    m["Clusters Count"],
                    f"{m['Coherence']:.4f}",
                    f"{m['Inter-Cluster Distance']:.4f}",
                    f"{m['Stability']:.4f}",
                    f"{m['Traceability']:.4f}",
                    "Pending" if np.isnan(m["Epistemic Calibration"]) else f"{m['Epistemic Calibration']:.4f}",
                    "Pending" if np.isnan(m["Contradiction Recall"]) else f"{m['Contradiction Recall']:.4f}"
                ])
        logger.info(f"Saved baseline_comparison.csv to {csv_path}")
    except Exception as e:
        logger.warning(f"Could not save comparison CSV: {e}")
        
    # 5. Generate comparison_chart.png
    try:
        plt.figure(figsize=(10, 6))
        
        methods = [m["Method"] for m in methods_data]
        coherences = [m["Coherence"] for m in methods_data]
        distances = [m["Inter-Cluster Distance"] for m in methods_data]
        traceabilities = [m["Traceability"] for m in methods_data]
        
        x = np.arange(len(methods))
        width = 0.25
        
        plt.bar(x - width, coherences, width, label='Coherence', color='skyblue', edgecolor='black')
        plt.bar(x, distances, width, label='Inter-Cluster Distance', color='salmon', edgecolor='black')
        plt.bar(x + width, traceabilities, width, label='Traceability', color='lightgreen', edgecolor='black')
        
        plt.xlabel('Methodology')
        plt.ylabel('Score')
        plt.title('Methodological Baseline Comparison (CGT Multi-Agent vs Baselines)')
        plt.xticks(x, methods)
        plt.legend()
        plt.grid(axis='y', linestyle='--', alpha=0.7)
        plt.tight_layout()
        
        plot_path = os.path.join(eval_dir, "comparison_chart.png")
        plt.savefig(plot_path)
        plt.close()
        logger.info(f"Saved comparison_chart.png to {plot_path}")
    except Exception as e:
        logger.warning(f"Could not generate comparison chart: {e}")
        
    # 6. Generate researcher spotcheck CSV
    spot_check_codes = spot_check_sampler(verified_codes, n=30)
    spot_csv_path = os.path.join(eval_dir, "spot_check_sample.csv")
    try:
        with open(spot_csv_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow([
                "code_id", "code", "verbatim_quote", "epistemic_status", 
                "human_epistemic_status", "human_is_contested"
            ])
            for c in spot_check_codes:
                writer.writerow([
                    c.get("id"),
                    c.get("code"),
                    c.get("verbatim_quote"),
                    c.get("epistemic_status"),
                    "", # Left blank for human calibration input
                    ""  # Left blank for human calibration input
                ])
        logger.info(f"Saved spot_check_sample.csv to {spot_csv_path}")
    except Exception as e:
        logger.warning(f"Could not save spot-check sample CSV: {e}")
        
    # 7. Print Terminal Rich-style Table
    try:
        from rich.table import Table
        from rich.console import Console
        
        console = Console()
        table = Table(title="CGT Methodology Baseline Comparison Table", title_style="bold magenta")
        
        table.add_column("Method", style="cyan", no_wrap=True)
        table.add_column("Clusters", justify="right", style="green")
        table.add_column("Coherence", justify="right", style="green")
        table.add_column("Inter-Dist", justify="right", style="green")
        table.add_column("Stability", justify="right", style="green")
        table.add_column("Traceability", justify="right", style="green")
        table.add_column("Calibration", justify="right", style="yellow")
        table.add_column("Contr Recall", justify="right", style="yellow")
        
        for m in methods_data:
            table.add_row(
                m["Method"],
                str(m["Clusters Count"]),
                f"{m['Coherence']:.4f}",
                f"{m['Inter-Cluster Distance']:.4f}",
                f"{m['Stability']:.4f}",
                f"{m['Traceability']:.4f}",
                "Pending" if np.isnan(m["Epistemic Calibration"]) else f"{m['Epistemic Calibration']:.4f}",
                "Pending" if np.isnan(m["Contradiction Recall"]) else f"{m['Contradiction Recall']:.4f}"
            )
            
        console.print(table)
    except Exception as e:
        logger.warning(f"Could not print rich table: {e}")
        # Plain-text table fallback
        print("\n" + "="*80)
        print("CGT METHODOLOGY BASELINE COMPARISON TABLE")
        print("="*80)
        for m in methods_data:
            print(f"{m['Method']:<25} | Cl: {m['Clusters Count']:<2} | Coh: {m['Coherence']:.4f} | Dist: {m['Inter-Cluster Distance']:.4f} | Stab: {m['Stability']:.4f} | Trace: {m['Traceability']:.4f} | Calib: Pending | Recall: Pending")
        print("="*80 + "\n")
        
    # 8. Complete Stage Complete Observability
    stage_complete("Stage 8 — Evaluation Agent", {
        "compared_methods": len(methods_data),
        "v2_coherence": f"{v2_coherence:.4f}",
        "v2_traceability": f"{v2_traceability:.4f}"
    }, run_id, 1.0)
    
    state["evaluation_complete"] = True
    return state
