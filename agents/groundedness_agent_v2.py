"""
groundedness_agent_v2.py — Stage 5: Three-level groundedness using local NLI and FAISS.
"""

import os
import sys
import time
import json
import numpy as np
from typing import List, Dict, Tuple, Optional
from collections import Counter

from config import settings
from db.supabase_client import get_client
from utils.logging_utils import get_logger
from graph.state import PipelineState
from utils.nli_verifier import score_entailment
from utils.faiss_retrieval import build_index, search_top_k, search_in_sim_range
from utils.observability import stage_complete

logger = get_logger("groundedness_agent_v2")

def assign_epistemic_status(S: float, E: float, C: float) -> str:
    """Classifies a code into one of the 5 grounded theory epistemic labels."""
    if E >= 0.6 and C <= 0.3 and S >= 0.5:   return "grounded"
    if E >= 0.6 and C >= 0.5 and S >= 0.5:   return "contested"
    if E >= 0.6 and C <= 0.3 and S < 0.5:    return "isolated"
    if E < 0.4 and C <= 0.3:                  return "speculative"
    if E < 0.4 and C >= 0.5:                  return "contradicted"
    return "contested"  # default for borderline cases

def export_groundedness_reports(results: List[Dict], run_id: str):
    """Exports CSV and JSON reports to outputs/{run_id}/groundedness/."""
    import csv
    export_dir = os.path.join("outputs", run_id, "groundedness")
    os.makedirs(export_dir, exist_ok=True)
    
    # 1. Export CSV
    csv_path = os.path.join(export_dir, "groundedness_log.csv")
    try:
        with open(csv_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["code_id", "passage_id", "code", "S_score", "E_score", "C_score", "G_score", "epistemic_status", "groundedness_status"])
            for r in results:
                writer.writerow([
                    r["code_id"],
                    r["passage_id"],
                    r["code"],
                    f"{r['S']:.4f}",
                    f"{r['E']:.4f}",
                    f"{r['C']:.4f}",
                    f"{r['G']:.4f}",
                    r["epistemic_status"],
                    r["groundedness_status"]
                ])
        logger.info(f"Groundedness logs successfully exported to: {csv_path}")
    except Exception as e:
        logger.warning(f"Could not export groundedness CSV: {e}")
        
    # 2. Export Summary JSON
    try:
        counts = Counter(r["epistemic_status"] for r in results)
        summary = {
            "run_id": run_id,
            "total_codes": len(results),
            "epistemic_counts": dict(counts),
            "epistemic_percentages": {k: f"{v/len(results)*100:.1f}%" for k, v in counts.items()} if results else {}
        }
        json_path = os.path.join(export_dir, "epistemic_summary.json")
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(summary, f, indent=2)
        logger.info(f"Epistemic summary JSON successfully exported to: {json_path}")
    except Exception as e:
        logger.warning(f"Could not export epistemic summary JSON: {e}")

def groundedness_agent_v2(state: PipelineState) -> PipelineState:
    """
    Stage 5: Three-level groundedness using local NLI and FAISS. Zero API calls.
    Assigns S, E, C scores and composite G. Classifies epistemic status.
    """
    logger.info("=========================================")
    logger.info("STARTING GROUNDEDNESS AGENT V2 (STAGE 5)")
    logger.info("=========================================")
    
    state["current_stage"] = "groundedness"
    run_id = state.get("run_id", "test_run")
    codes = state.get("codes", [])
    
    if not codes:
        logger.warning("No codes found in state. Skipping groundedness verification.")
        state["errors"].append("GroundednessAgentV2 skipped: no codes in state.")
        return state
        
    start_time = time.time()
    
    # 5a — Retrieve chunks and build FAISS index
    client = get_client()
    try:
        db_resp = client.table("chunks").select("passage_id", "embedding", "text").eq("run_id", run_id).execute()
        db_chunks = db_resp.data or []
    except Exception as e:
        logger.error(f"Failed to query database chunks: {e}")
        state["errors"].append(f"GroundednessAgentV2 failed: DB query error {e}")
        return state
        
    if not db_chunks:
        logger.warning("No chunks found in database. Bypassing groundedness.")
        return state
        
    # Align and build flat vector representation
    aligned_chunks = []
    embedding_vectors = []
    
    for ch in db_chunks:
        emb = ch.get("embedding")
        if emb:
            if isinstance(emb, str):
                emb = [float(x) for x in emb.strip("[]").split(",")]
            aligned_chunks.append(ch)
            embedding_vectors.append(emb)
            
    if not aligned_chunks:
        logger.error("No chunk records contained valid embeddings. Skipping groundedness.")
        state["errors"].append("GroundednessAgentV2 skipped: 0 embeddings available.")
        return state
        
    embeddings_arr = np.array(embedding_vectors, dtype="float32")
    index = build_index(embeddings_arr)
    logger.info(f"Successfully built FAISS index over {index.ntotal} local passage embeddings.")
    
    # Constants from settings
    alpha = getattr(settings, "GROUNDEDNESS_ALPHA", 0.25)
    beta = getattr(settings, "GROUNDEDNESS_BETA", 0.55)
    gamma = getattr(settings, "GROUNDEDNESS_GAMMA", 0.20)
    
    sim_lower = getattr(settings, "CONTRADICTION_SIM_LOWER", 0.30)
    sim_upper = getattr(settings, "CONTRADICTION_SIM_UPPER", 0.50)
    k_contra = getattr(settings, "CONTRADICTION_RETRIEVAL_K", 5)
    
    results = []
    
    # 5b — Process each code
    for code_idx, c in enumerate(codes):
        passage_id = c["passage_id"]
        code_text = c["code"]
        code_id = c.get("id")
        
        # 1. Fetch chunk index
        chunk_idx = next((i for i, ch in enumerate(aligned_chunks) if ch["passage_id"] == passage_id), None)
        if chunk_idx is not None:
            code_embedding = embeddings_arr[chunk_idx]
            source_text = aligned_chunks[chunk_idx]["text"]
        else:
            code_embedding = np.zeros(embeddings_arr.shape[1], dtype="float32")
            source_text = c.get("verbatim_quote", "")
            
        # Level 1 — Semantic Support (S)
        sims, idxs = search_top_k(index, code_embedding, k=min(5, index.ntotal))
        S = float(np.mean(sims)) if len(sims) > 0 else 0.0
        
        # Level 2 — Entailment (E)
        nli_res = score_entailment(premise=source_text, hypothesis=code_text)
        E = nli_res["entailment"]
        
        # Level 3 — Contradiction (C)
        sims_c, idxs_c = search_in_sim_range(index, code_embedding, sim_lower, sim_upper, k=k_contra)
        c_scores = []
        c_texts = []
        neutral_gate = getattr(settings, "CONTRADICTION_NEUTRAL_GATE", 0.50)
        for idx_c in idxs_c:
            candidate_text = aligned_chunks[idx_c]["text"]
            res = score_entailment(premise=candidate_text, hypothesis=code_text)
            # Only count this passage if the model is engaged — i.e., not predominantly neutral
            if res["neutral"] < neutral_gate:
                c_scores.append(res["contradiction"])
                c_texts.append(candidate_text)
            
        if c_scores:
            max_idx = int(np.argmax(c_scores))
            C = float(c_scores[max_idx])
            contesting_passage = c_texts[max_idx]
        else:
            C = 0.0
            contesting_passage = "No conflicting passages detected in retrieval range."
        
        # Composite Groundedness (G)
        G = alpha * (S * E) + beta * E - gamma * C
        
        # Epistemic status
        epistemic = assign_epistemic_status(S, E, C)
        
        results.append({
            "code_id": code_id,
            "passage_id": passage_id,
            "code": code_text,
            "S": S,
            "E": E,
            "C": C,
            "G": G,
            "epistemic_status": epistemic,
            "source_text": source_text,
            "contesting_passage": contesting_passage
        })
        
    # 5c — Adaptive thresholds
    g_scores = [r["G"] for r in results]
    verified_percentile = getattr(settings, "GROUNDEDNESS_VERIFIED_PERCENTILE", 60)
    rejected_percentile = getattr(settings, "GROUNDEDNESS_REJECTED_PERCENTILE", 30)
    
    verified_threshold = np.percentile(g_scores, verified_percentile) if g_scores else 0.5
    rejected_threshold = np.percentile(g_scores, rejected_percentile) if g_scores else 0.3
    
    logger.info(f"Adaptive Groundedness Thresholds — Verified threshold: {verified_threshold:.4f}, Rejected threshold: {rejected_threshold:.4f}")
    
    # Update status lists
    verified_codes = []
    rejected_codes = []
    contested_codes = []
    
    for r in results:
        g_val = r["G"]
        if g_val >= verified_threshold:
            status = "verified"
        elif g_val < rejected_threshold:
            status = "rejected"
        else:
            status = "pending"  # Borders/Contested are left pending for HI-2 review
            
        r["groundedness_status"] = status
        
        # Write to DB codes table
        try:
            client.table("codes").update({
                "semantic_support_score": r["S"],
                "entailment_score": r["E"],
                "contradiction_score": r["C"],
                "groundedness_score": r["G"],
                "epistemic_status": r["epistemic_status"],
                "groundedness_status": status,
                "groundedness_version": "v2"
            }).eq("id", r["code_id"]).execute()
        except Exception as e:
            logger.warning(f"Failed to update code database fields: {e}")
            
        # Write to groundedness_log table
        try:
            client.table("groundedness_log").insert({
                "code_id": r["code_id"],
                "quote_verified": bool(r["E"] >= 0.6),
                "entailment_result": bool(r["E"] >= 0.6),
                "entailment_confidence": r["E"],
                "rejection_reason": r["epistemic_status"],
                "explanation": f"S={r['S']:.3f}, E={r['E']:.3f}, C={r['C']:.3f}",
                "final_status": status,
                "run_id": run_id
            }).execute()
        except Exception as e:
            logger.warning(f"Failed to record groundedness log entry: {e}")
            
        # Add to state lists
        code_ref = next((co for co in codes if co.get("id") == r["code_id"]), None)
        if code_ref:
            code_ref["semantic_support_score"] = r["S"]
            code_ref["entailment_score"] = r["E"]
            code_ref["contradiction_score"] = r["C"]
            code_ref["groundedness_score"] = r["G"]
            code_ref["epistemic_status"] = r["epistemic_status"]
            code_ref["groundedness_status"] = status
            code_ref["source_text"] = r["source_text"]
            code_ref["contesting_passage"] = r["contesting_passage"]
            
            if status == "verified":
                verified_codes.append(code_ref)
            elif status == "rejected":
                rejected_codes.append(code_ref)
            else:
                contested_codes.append(code_ref)
                
    # 5e — Compute epistemic_distribution per cluster
    try:
        # Load cluster ids
        cluster_ids = list({co["cluster_id"] for co in codes if co.get("cluster_id") is not None})
        tension_cluster_ids = []
        
        for cl_id in cluster_ids:
            cluster_codes = [co for co in codes if co.get("cluster_id") == cl_id]
            total_member_codes = len(cluster_codes)
            
            if total_member_codes > 0:
                dist = dict(Counter(co.get("epistemic_status", "contested") for co in cluster_codes))
                # Calculate tension fraction (contested + contradicted)
                tension_count = dist.get("contested", 0) + dist.get("contradicted", 0)
                tension_rate = tension_count / total_member_codes
                is_tension = bool(tension_rate > 0.40)
                
                if is_tension:
                    tension_cluster_ids.append(str(cl_id))
                    
                # Update clusters table
                client.table("clusters").update({
                    "epistemic_distribution": dist,
                    "is_tension_cluster": is_tension
                }).eq("id", cl_id).execute()
                
        state["tension_cluster_ids"] = tension_cluster_ids
    except Exception as e:
        logger.warning(f"Failed to update cluster epistemic distributions: {e}")
        
    state["verified_codes"] = verified_codes
    state["rejected_codes"] = rejected_codes
    
    # Export reports
    export_groundedness_reports(results, run_id)
    
    elapsed_s = time.time() - start_time
    metrics = {
        "total_codes_evaluated": len(results),
        "verified_count": len(verified_codes),
        "rejected_count": len(rejected_codes),
        "contested_count": len(contested_codes),
        "verified_threshold": f"{verified_threshold:.4f}",
        "rejected_threshold": f"{rejected_threshold:.4f}",
        "elapsed_s": f"{elapsed_s:.2f}s"
    }
    
    stage_complete("Stage 5 — Groundedness Agent V2", metrics, run_id, elapsed_s)
    
    return state
