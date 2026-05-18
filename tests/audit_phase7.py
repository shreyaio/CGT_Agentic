"""
Phase 7 Audit: Quantitative Pipeline Evaluation & Benchmarking.
Executes the three baselines, computes comparative metrics, exports comparison tables and spot-check CSVs,
saves comparative charts, and executes the audit gates.
"""

import os
import csv
import json
from datetime import datetime
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from db.supabase_client import get_client
from utils.logging_utils import get_logger
from config import settings
from evaluation.metrics import (
    cluster_coherence,
    inter_cluster_distance,
    cluster_count_stability,
    traceability_rate,
    spot_check_sampler
)
from evaluation.baseline_tfidf import run_baseline_tfidf
from evaluation.baseline_embeddings import run_baseline_embeddings
from evaluation.baseline_single_agent import run_baseline_single_agent

logger = get_logger("audit_phase7")

def run_audit_phase7():
    logger.info("========================================")
    logger.info("STARTING PHASE 7 AUDIT GATES")
    logger.info("========================================")

    run_id = "audit_run_phase2"
    query = "grounded theory qualitative coding"
    export_dir = getattr(settings, 'EXPORT_DIR', 'data/exports')
    os.makedirs(export_dir, exist_ok=True)

    passed_checks = 0
    total_checks = 5  # We have 5 checks: 3 baselines complete (checks 1-3), minimum 2 clusters (check 4), visualization/outputs (check 5)
    audit_results = {}

    # 1. Run all three baselines
    logger.info("Running Baseline 1: TF-IDF + K-Means...")
    tfidf_results = run_baseline_tfidf(run_id)
    b1_ok = bool(tfidf_results)
    audit_results["baseline_tfidf_complete"] = b1_ok
    if b1_ok:
        logger.info("[PASS] Baseline 1: TF-IDF + K-Means completed successfully.")
        passed_checks += 1
    else:
        logger.error("[FAIL] Baseline 1: TF-IDF + K-Means failed to complete.")

    logger.info("Running Baseline 2: Embeddings + K-Means...")
    embeddings_results = run_baseline_embeddings(run_id)
    b2_ok = bool(embeddings_results)
    audit_results["baseline_embeddings_complete"] = b2_ok
    if b2_ok:
        logger.info("[PASS] Baseline 2: Embeddings + K-Means completed successfully.")
        passed_checks += 1
    else:
        logger.error("[FAIL] Baseline 2: Embeddings + K-Means failed to complete.")

    logger.info("Running Baseline 3: Single-Agent LangChain...")
    single_agent_results = run_baseline_single_agent(run_id, query)
    b3_ok = bool(single_agent_results)
    audit_results["baseline_single_agent_complete"] = b3_ok
    if b3_ok:
        logger.info("[PASS] Baseline 3: Single-Agent LangChain completed successfully.")
        passed_checks += 1
    else:
        logger.error("[FAIL] Baseline 3: Single-Agent LangChain failed to complete.")

    # 2. Retrieve the Main Pipeline's performance from Supabase
    logger.info("Loading Main Pipeline results from Supabase...")
    supabase = get_client()
    try:
        clusters_resp = supabase.table("clusters").select("*").eq("run_id", run_id).execute()
        main_clusters = clusters_resp.data
        
        codes_resp = supabase.table("codes").select("*").eq("run_id", run_id).eq("groundedness_status", "verified").execute()
        main_codes = codes_resp.data
    except Exception as e:
        logger.error(f"[FAIL] Could not query main pipeline data from Supabase: {str(e)}")
        return False

    if not main_clusters:
        logger.error("[FAIL] No main pipeline clusters found in Supabase. Phase 7 audit aborted.")
        return False

    # Fetch corresponding chunk embeddings
    passage_ids = list({c["passage_id"] for c in main_codes if c.get("passage_id")})
    embedding_map = {}
    if passage_ids:
        try:
            chunks_resp = supabase.table("chunks").select("passage_id, embedding").in_("passage_id", passage_ids).execute()
            for ch in chunks_resp.data:
                emb = ch.get("embedding")
                if emb:
                    if isinstance(emb, str):
                        emb = [float(x) for x in emb.strip("[]").split(",")]
                    embedding_map[ch["passage_id"]] = emb
        except Exception as e:
            logger.error(f"Failed to fetch chunk embeddings: {str(e)}")

    aligned_embeddings = []
    aligned_labels = []
    aligned_codes = []
    for c in main_codes:
        pid = c.get("passage_id")
        emb = embedding_map.get(pid)
        cid = c.get("cluster_id")
        if emb and cid:
            aligned_embeddings.append(emb)
            aligned_labels.append(cid)
            aligned_codes.append(c)

    if not aligned_embeddings:
        logger.error("[FAIL] No SPECTER2 embeddings could be aligned with main pipeline clusters.")
        return False

    main_embs_arr = np.array(aligned_embeddings, dtype=float)
    main_labels_arr = np.array(aligned_labels, dtype=object)

    logger.info("Computing metrics for Main Pipeline...")
    main_coherence = cluster_coherence(main_embs_arr, main_labels_arr)
    main_inter_dist = inter_cluster_distance(main_embs_arr, main_labels_arr)
    main_stability = cluster_count_stability(main_embs_arr)
    main_traceability = traceability_rate(aligned_codes)

    main_results = {
        "method": "Multi-Agent Pipeline",
        "clusters_count": len(main_clusters),
        "coherence": main_coherence,
        "inter_cluster_distance": main_inter_dist,
        "stability": main_stability,
        "traceability": main_traceability,
        "codes": aligned_codes
    }

    # 3. Check 4: Verifies the main pipeline and all baselines produce at least 2 clusters
    logger.info("--- Check 4: Minimum Category Counts Verification ---")
    min_clusters_ok = True
    methods_data = [main_results, tfidf_results, embeddings_results, single_agent_results]
    for method in methods_data:
        if not method or method.get("clusters_count", 0) < 2:
            logger.error(f"[FAIL] Method '{method.get('method')}' yielded fewer than 2 clusters.")
            min_clusters_ok = False
            
    audit_results["min_clusters_passed"] = min_clusters_ok
    if min_clusters_ok:
        logger.info("[PASS] Verified all methods produced at least 2 structured thematic clusters.")
        passed_checks += 1

    # 4. Save comparison table as CSV
    logger.info("Saving baseline comparison CSV table...")
    csv_path = os.path.join(export_dir, f"baseline_comparison_{run_id}.csv")
    try:
        with open(csv_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["Method", "Clusters", "Coherence", "Inter-cluster dist", "Stability", "Traceability"])
            for m in methods_data:
                if m:
                    writer.writerow([
                        m["method"],
                        m["clusters_count"],
                        f"{m['coherence']:.4f}",
                        f"{m['inter_cluster_distance']:.4f}",
                        f"{m['stability']:.4f}",
                        f"{m['traceability']:.2%}"
                    ])
        logger.info(f"Saved comparison CSV to: {csv_path}")
        
        # Display ascii comparison table to console
        print("\n" + "="*95)
        print(f"CGT Multi-Agent Pipeline vs Baselines Benchmarking Report ({run_id})")
        print("="*95)
        print(f"{'Method':<28} | {'Clusters':<8} | {'Coherence':<10} | {'Inter-Cluster Dist':<18} | {'Stability':<10} | {'Traceability':<12}")
        print("-"*95)
        for m in methods_data:
            if m:
                print(f"{m['method']:<28} | {m['clusters_count']:<8} | {m['coherence']:<10.4f} | {m['inter_cluster_distance']:<18.4f} | {m['stability']:<10.4f} | {m['traceability']:<12.2%}")
        print("="*95 + "\n")
        
    except Exception as e:
        logger.error(f"Failed to export baseline comparison CSV: {str(e)}")

    # 5. Generates comparison grouped bar chart
    logger.info("Generating comparative bar charts...")
    png_path = os.path.join(export_dir, f"baseline_comparison_{run_id}.png")
    try:
        metrics_keys = ["Coherence", "Inter-cluster Dist", "Stability (lower=better)", "Traceability"]
        x = np.arange(len(metrics_keys))
        width = 0.2

        plt.figure(figsize=(12, 7))
        
        # Pull values for plot
        y_main = [main_results["coherence"], main_results["inter_cluster_distance"], main_results["stability"], main_results["traceability"]]
        y_tfidf = [tfidf_results["coherence"], tfidf_results["inter_cluster_distance"], tfidf_results["stability"], tfidf_results["traceability"]] if tfidf_results else [0, 0, 0, 0]
        y_embs = [embeddings_results["coherence"], embeddings_results["inter_cluster_distance"], embeddings_results["stability"], embeddings_results["traceability"]] if embeddings_results else [0, 0, 0, 0]
        y_sa = [single_agent_results["coherence"], single_agent_results["inter_cluster_distance"], single_agent_results["stability"], single_agent_results["traceability"]] if single_agent_results else [0, 0, 0, 0]

        plt.bar(x - 1.5*width, y_main, width, label="Multi-Agent Pipeline", color="navy")
        plt.bar(x - 0.5*width, y_tfidf, width, label="TF-IDF + K-Means", color="skyblue")
        plt.bar(x + 0.5*width, y_embs, width, label="Embeddings + K-Means", color="teal")
        plt.bar(x + 1.5*width, y_sa, width, label="Single-Agent LangChain", color="gray")

        plt.title("Quantitative Pipeline Comparative Evaluation Benchmarks", fontsize=14, weight="bold")
        plt.xticks(x, metrics_keys)
        plt.ylabel("Metric Scale Score")
        plt.legend()
        plt.grid(True, linestyle="--", alpha=0.3)
        plt.tight_layout()
        plt.savefig(png_path, dpi=300)
        plt.close()
        logger.info(f"Saved comparison bar chart to: {png_path}")
        
    except Exception as e:
        logger.error(f"Failed to generate grouped bar chart: {str(e)}")
        plt.close()

    # 6. Saves spot-check sample for human rating
    logger.info("Generating spot-check qualitative evaluation sample...")
    spot_sample = spot_check_sampler(main_codes, n=30)
    
    spot_check_path = os.path.join(export_dir, f"spot_check_{run_id}.csv")
    try:
        # Load chunk texts for mapping
        spot_passage_ids = [c["passage_id"] for c in spot_sample if c.get("passage_id")]
        chunk_text_map = {}
        if spot_passage_ids:
            chunks_resp = supabase.table("chunks").select("passage_id, text").in_("passage_id", spot_passage_ids).execute()
            chunk_text_map = {ch["passage_id"]: ch["text"] for ch in chunks_resp.data}
            
        with open(spot_check_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["code_id", "code_label", "verbatim_quote", "text_passage", "validity_rating_1_to_5"])
            for c in spot_sample:
                writer.writerow([
                    c.get("id"),
                    c.get("code"),
                    c.get("verbatim_quote", ""),
                    chunk_text_map.get(c.get("passage_id"), ""),
                    ""  # Left empty for human rating
                ])
        logger.info(f"Saved spot-check evaluation sample CSV to: {spot_check_path}")
        
        # Check 5 is visual assets / files generated successfully
        assets_ok = os.path.exists(csv_path) and os.path.exists(png_path) and os.path.exists(spot_check_path)
        audit_results["visuals_generated"] = assets_ok
        if assets_ok:
            logger.info("[PASS] Verified comparative CSV tables, grouped bar charts, and spot-check files were generated successfully.")
            passed_checks += 1
            
    except Exception as e:
        logger.error(f"Failed to create spot check sample: {str(e)}")
        audit_results["visuals_generated"] = False

    # 7. Write Phase 7 JSON audit report
    audit_report = {
        "timestamp": datetime.now().isoformat(),
        "passed_checks": passed_checks,
        "total_checks": total_checks,
        "success": passed_checks == total_checks,
        "checks": audit_results,
        "details": {
            "comparison_csv": csv_path,
            "comparison_png": png_path,
            "spot_check_csv": spot_check_path,
            "metrics": {
                "multi_agent": {
                    "coherence": round(main_coherence, 4),
                    "inter_cluster_distance": round(main_inter_dist, 4),
                    "stability": round(main_stability, 4),
                    "traceability": round(main_traceability, 4)
                }
            }
        }
    }

    report_path = os.path.join(export_dir, "audit_phase7.json")
    try:
        with open(report_path, "w", encoding="utf-8") as f:
            json.dump(audit_report, f, indent=2)
        logger.info(f"Saved Phase 7 audit report to: {report_path}")
    except Exception as ex:
        logger.error(f"Failed to save audit report: {str(ex)}")

    logger.info("========================================")
    logger.info(f"Phase 7 Audit: {passed_checks}/{total_checks} checks passed.")
    logger.info("========================================")
    
    return passed_checks == total_checks

if __name__ == "__main__":
    success = run_audit_phase7()
    import sys
    sys.exit(0 if success else 1)
