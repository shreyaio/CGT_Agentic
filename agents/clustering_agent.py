"""
ClusteringAgent: Uses UMAP + HDBSCAN + GMM to cluster codes, computes coherence, and writes memos.
Supports Stage 6 cluster finalisation in V2.
"""

import os
import time
import numpy as np
import umap
import hdbscan
from typing import List, Dict, Tuple, Optional
from collections import Counter
from sklearn.mixture import GaussianMixture
from sklearn.metrics.pairwise import cosine_similarity

from config import settings
from db.supabase_client import get_client
from utils.logging_utils import get_logger
from graph.state import PipelineState
from models.llm import GroqLLM
from prompts.clustering_prompts import CLUSTERING_SYSTEM_PROMPT, CLUSTERING_USER_PROMPT, parse_clustering_memo
from utils.observability import stage_complete

logger = get_logger("clustering_agent")

def get_code_embeddings(verified_codes: List[Dict]) -> Tuple[List[Dict], np.ndarray]:
    """
    Retrieves the source chunk SPECTER2 embeddings from Supabase for all verified codes.
    Returns enriched codes list and a NumPy array of shape (n_codes, 768).
    """
    logger.info("Retrieving passage embeddings for verified codes from Supabase...")
    supabase = get_client()

    passage_ids = list({c["passage_id"] for c in verified_codes})
    if not passage_ids:
        return [], np.empty((0, 768))

    try:
        chunks_resp = supabase.table("chunks").select("passage_id, embedding").in_("passage_id", passage_ids).execute()
        chunks_data = chunks_resp.data
    except Exception as e:
        logger.error(f"Failed to query chunk embeddings: {str(e)}")
        return [], np.empty((0, 768))

    embedding_map = {}
    for ch in chunks_data:
        if ch.get("embedding") is not None:
            embedding_map[ch["passage_id"]] = ch["embedding"]

    enriched_codes = []
    embedding_vectors = []

    for c in verified_codes:
        pid = c["passage_id"]
        emb = embedding_map.get(pid)
        if emb:
            if isinstance(emb, str):
                emb = [float(x) for x in emb.strip("[]").split(",")]
            c["embedding"] = emb
            enriched_codes.append(c)
            embedding_vectors.append(emb)
        else:
            logger.warning(f"Could not find SPECTER2 embedding for passage '{pid}'. Excluding from clustering.")

    return enriched_codes, np.array(embedding_vectors, dtype=float)

def run_clustering(embeddings: np.ndarray) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    Runs 2D UMAP (visualization) and High-Dim UMAP followed by HDBSCAN clustering.
    Used in baseline legacy flows.
    """
    n_samples = len(embeddings)
    logger.info(f"Running clustering algorithms on {n_samples} code embeddings...")

    if n_samples < 15:
        logger.warning(f"Extremely small code set ({n_samples}). Bypassing standard UMAP/HDBSCAN parameters.")
        embeddings_2d = embeddings[:, :2] if embeddings.shape[1] >= 2 else np.zeros((n_samples, 2))
        embeddings_reduced = embeddings[:, :min(10, n_samples - 1)] if n_samples > 1 else embeddings
        
        n_comp = min(5, n_samples)
        if n_comp > 1:
            gmm = GaussianMixture(n_components=n_comp, covariance_type='diag', random_state=42)
            labels = gmm.fit_predict(embeddings_reduced)
        else:
            labels = np.zeros(n_samples, dtype=int)
        return labels, embeddings_2d, embeddings_reduced

    reducer_2d = umap.UMAP(n_components=2, metric='cosine', random_state=42)
    embeddings_2d = reducer_2d.fit_transform(embeddings)

    n_comp = 20 if n_samples >= 50 else 10
    n_comp = min(n_comp, n_samples - 2)
    n_comp = max(2, n_comp)

    n_neighbors = min(10, n_samples - 1)
    n_neighbors = max(2, n_neighbors)

    reducer_high = umap.UMAP(
        n_components=n_comp,
        n_neighbors=n_neighbors,
        min_dist=0.1,
        metric='cosine',
        random_state=42
    )
    embeddings_reduced = reducer_high.fit_transform(embeddings)

    min_cluster_size = max(
        getattr(settings, "HDBSCAN_MIN_CLUSTER_SIZE_FLOOR", 3),
        int(n_samples * getattr(settings, "HDBSCAN_MIN_CLUSTER_SIZE_FRACTION", 0.04))
    )
    min_cluster_size = min(min_cluster_size, n_samples - 1)
    min_cluster_size = max(2, min_cluster_size)

    min_samples = getattr(settings, "HDBSCAN_MIN_SAMPLES", 2)
    min_samples = min(min_samples, min_cluster_size)

    clusterer = hdbscan.HDBSCAN(
        min_cluster_size=min_cluster_size,
        min_samples=min_samples,
        metric='euclidean',
        cluster_selection_method='eom'
    )
    labels = clusterer.fit_predict(embeddings_reduced)

    max_fraction = getattr(settings, "MAX_CLUSTER_SIZE_FRACTION", 0.35)
    labels_list = labels.tolist()
    counts = Counter(labels_list)

    for lbl, count in list(counts.items()):
        if lbl != -1 and count > (max_fraction * n_samples) and count >= 4:
            indices = [i for i, l in enumerate(labels_list) if l == lbl]
            cluster_embs = embeddings[indices]
            sub_n_samples = len(cluster_embs)
            sub_n_comp = min(5, sub_n_samples - 2)
            sub_n_comp = max(2, sub_n_comp)

            sub_reducer = umap.UMAP(
                n_components=sub_n_comp,
                n_neighbors=max(2, min(5, sub_n_samples - 1)),
                metric='cosine',
                random_state=42
            )
            sub_reduced = sub_reducer.fit_transform(cluster_embs)

            sub_clusterer = hdbscan.HDBSCAN(
                min_cluster_size=2,
                min_samples=1,
                metric='euclidean',
                cluster_selection_method='eom'
            )
            sub_labels = sub_clusterer.fit_predict(sub_reduced)
            unique_sub = set(sub_labels)

            if len(unique_sub - {-1}) <= 1:
                gmm = GaussianMixture(n_components=3, covariance_type='full', random_state=42)
                gmm.fit(sub_reduced)
                sub_labels = gmm.predict(sub_reduced)

            for idx_in_sub, real_idx in enumerate(indices):
                sub_lbl = sub_labels[idx_in_sub]
                sub_suffix = f"_{sub_lbl}" if sub_lbl != -1 else "_0"
                labels_list[real_idx] = f"{lbl}{sub_suffix}"

    unique_clusters = {lbl for lbl in labels_list if str(lbl) != "-1"}
    if len(unique_clusters) < 4:
        n_comp = min(5, n_samples)
        gmm = GaussianMixture(n_components=n_comp, covariance_type='diag', random_state=42)
        gmm_labels = gmm.fit_predict(embeddings_reduced)
        labels_list = gmm_labels.tolist()

    return np.array(labels_list, dtype=object), embeddings_2d, embeddings_reduced

def compute_cluster_coherence(embeddings: np.ndarray, labels: np.ndarray) -> Dict[str, float]:
    """
    Computes mean pairwise cosine similarity of passage embeddings in each unique category.
    """
    coherence_map = {}
    unique_labels = set(labels.tolist())

    for lbl in unique_labels:
        if str(lbl) == "-1":
            coherence_map[str(lbl)] = 0.0
            continue

        indices = [i for i, l in enumerate(labels) if l == lbl]
        cluster_embs = embeddings[indices]

        n = len(cluster_embs)
        if n <= 1:
            coherence_map[str(lbl)] = 1.0
            continue

        sims = cosine_similarity(cluster_embs)
        triu_idx = np.triu_indices(n, k=1)
        mean_sim = float(sims[triu_idx].mean())
        coherence_map[str(lbl)] = round(mean_sim, 4)

    return coherence_map

def generate_cluster_memo(llm: GroqLLM, query: str, cluster_label: str, cluster_codes: List[Dict]) -> Dict:
    code_list_str = ""
    for idx, c in enumerate(cluster_codes):
        code_list_str += f"{idx+1}. Code: '{c['code']}' | Quote: \"{c['verbatim_quote']}\"\n"

    user_prompt = CLUSTERING_USER_PROMPT.format(query=query, code_list_with_passages=code_list_str)
    system_prompt = CLUSTERING_SYSTEM_PROMPT

    try:
        res_text = llm.call_with_retry(prompt=user_prompt, system_prompt=system_prompt)
        parsed = parse_clustering_memo(res_text)
        if parsed:
            return parsed
    except Exception as e:
        logger.error(f"Cluster memo LLM generation failed: {str(e)}")

    return {
        "cluster_label": f"Category {cluster_label}",
        "purpose": "Memo generation failed.",
        "key_themes": ["Unable to synthesize"],
        "representative_code": cluster_codes[0]["code"] if cluster_codes else "None",
        "methodology_note": "Failed to parse LLM analysis.",
        "boundary_note": "Excludes ungrounded concepts.",
        "coherence_note": "Semantic alignment unmeasured.",
        "phase_in_gt": "mixed"
    }

def _finalise_clusters(state: PipelineState) -> PipelineState:
    """
    Stage 6: Finalize clusters. Computes coherence, updates clusters in Supabase,
    and generates premium visualizations (UMAP, coherence, and dendrogram).
    """
    logger.info("========================================")
    logger.info("FINALISING BERTOPIC CLUSTERS (STAGE 6)")
    logger.info("========================================")
    
    state["current_stage"] = "clustering"
    run_id = state.get("run_id", "test_run")
    supabase = get_client()
    
    try:
        codes_resp = supabase.table("codes").select("*").eq("run_id", run_id).eq("groundedness_status", "verified").execute()
        verified_codes = codes_resp.data or []
    except Exception as e:
        logger.error(f"Failed to retrieve verified codes: {e}")
        state["errors"].append(f"Clustering finalisation failed: {e}")
        return state
        
    if not verified_codes:
        logger.warning("No verified codes found. Skipping cluster finalisation.")
        return state
        
    aligned_codes, embeddings = get_code_embeddings(verified_codes)
    if len(aligned_codes) == 0:
        logger.error("No code embeddings could be retrieved. Skipping finalisation.")
        return state
        
    embedding_map = {c["id"]: embeddings[i] for i, c in enumerate(aligned_codes)}
    
    try:
        clusters_resp = supabase.table("clusters").select("*").eq("run_id", run_id).execute()
        db_clusters = clusters_resp.data or []
    except Exception as e:
        logger.error(f"Failed to retrieve clusters from DB: {e}")
        db_clusters = []
        
    if not db_clusters:
        logger.warning("No clusters found in database. Skipping finalisation.")
        return state
        
    cluster_groups = {}
    for c in verified_codes:
        cid = c.get("cluster_id")
        if cid is not None:
            if cid not in cluster_groups:
                cluster_groups[cid] = []
            cluster_groups[cid].append(c)
            
    coherences = {}
    clusters_map = {cl["id"]: cl for cl in db_clusters}
    tension_ids = state.get("tension_cluster_ids", [])
    
    for cl_id, group in cluster_groups.items():
        group_embs = [embedding_map[c["id"]] for c in group if c["id"] in embedding_map]
        
        if len(group_embs) > 1:
            sims = cosine_similarity(np.array(group_embs))
            triu_idx = np.triu_indices(len(group_embs), k=1)
            coherence = float(sims[triu_idx].mean())
        else:
            coherence = 1.0
            
        coherences[cl_id] = coherence
        is_tension = str(cl_id) in tension_ids
        
        if cl_id in clusters_map:
            clusters_map[cl_id]["coherence_score"] = coherence
            clusters_map[cl_id]["is_tension_cluster"] = is_tension
            
            try:
                supabase.table("clusters").update({
                    "coherence_score": coherence,
                    "is_tension_cluster": is_tension
                }).eq("id", cl_id).execute()
            except Exception as e:
                logger.warning(f"Failed to update cluster coherence: {e}")
                
    clustering_dir = os.path.join("outputs", run_id, "clustering")
    os.makedirs(clustering_dir, exist_ok=True)
    
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    
    # 2D UMAP plot
    try:
        if len(embeddings) >= 2:
            reducer = umap.UMAP(n_components=2, metric='cosine', random_state=42)
            embs_2d = reducer.fit_transform(embeddings)
            
            plt.figure(figsize=(8, 6))
            unique_cluster_ids = list(cluster_groups.keys())
            for u_id in unique_cluster_ids:
                idxs = [i for i, c in enumerate(aligned_codes) if c.get("cluster_id") == u_id]
                if idxs:
                    cl_name = clusters_map.get(u_id, {}).get("cluster_label", f"Cluster {u_id}")
                    plt.scatter(embs_2d[idxs, 0], embs_2d[idxs, 1], label=cl_name, alpha=0.7, edgecolors='black')
            plt.title("2D UMAP Projection of Qualitative Code Embeddings")
            plt.legend(bbox_to_anchor=(1.05, 1), loc='upper left')
            plt.tight_layout()
            plt.savefig(os.path.join(clustering_dir, "umap_clusters.png"))
            plt.close()
            logger.info("Saved umap_clusters.png plot.")
        else:
            plt.figure(figsize=(8, 6))
            plt.text(0.5, 0.5, "Not enough code embeddings to generate UMAP projection", ha='center', va='center')
            plt.savefig(os.path.join(clustering_dir, "umap_clusters.png"))
            plt.close()
            logger.info("Saved fallback placeholder umap_clusters.png plot.")
    except Exception as e:
        logger.warning(f"Could not generate UMAP plot: {e}")
        
    # Coherence scores bar chart
    try:
        if clusters_map:
            plt.figure(figsize=(8, 5))
            labels_plot = [cl.get("cluster_label") or f"Cluster {cl_id}" for cl_id, cl in clusters_map.items()]
            scores_plot = [coherences.get(cl_id, 1.0) for cl_id in clusters_map.keys()]
            
            plt.barh(labels_plot, scores_plot, color='lightgreen', edgecolor='black')
            plt.axvline(x=0.45, color='red', linestyle='--', label='Warning Threshold (0.45)')
            plt.title("Thematic Cluster Coherence Scores")
            plt.xlabel("Coherence (Mean Cosine Similarity)")
            plt.legend()
            plt.tight_layout()
            plt.savefig(os.path.join(clustering_dir, "coherence_scores.png"))
            plt.close()
            logger.info("Saved coherence_scores.png plot.")
    except Exception as e:
        logger.warning(f"Could not generate coherence score plot: {e}")
        
    # Hierarchical Dendrogram
    try:
        from scipy.cluster.hierarchy import dendrogram, linkage
        centroids = []
        cl_labels = []
        for cl_id, group in cluster_groups.items():
            group_embs = [embedding_map[c["id"]] for c in group if c["id"] in embedding_map]
            if group_embs:
                centroids.append(np.mean(group_embs, axis=0))
                cl_labels.append(clusters_map[cl_id].get("cluster_label") or f"Cluster {cl_id}")
                
        if len(centroids) >= 2:
            linkage_matrix = linkage(np.array(centroids), method='ward')
            plt.figure(figsize=(10, 6))
            dendrogram(linkage_matrix, labels=cl_labels, orientation='top', leaf_rotation=45)
            plt.title("Hierarchical Dendrogram of Thematic Clusters")
            plt.tight_layout()
            plt.savefig(os.path.join(clustering_dir, "dendrogram.png"))
            plt.close()
            logger.info("Saved dendrogram.png plot.")
        else:
            plt.figure(figsize=(6, 4))
            plt.text(0.5, 0.5, "Not enough clusters for dendrogram", ha='center', va='center')
            plt.savefig(os.path.join(clustering_dir, "dendrogram.png"))
            plt.close()
    except Exception as e:
        logger.warning(f"Could not generate dendrogram: {e}")
        
    # Export csv
    try:
        import csv
        csv_path = os.path.join(clustering_dir, "cluster_report.csv")
        with open(csv_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["cluster_id", "cluster_label", "coherence_score", "member_count", "is_tension_cluster"])
            for cl_id, cl in clusters_map.items():
                writer.writerow([
                    cl_id,
                    cl.get("cluster_label"),
                    f"{coherences.get(cl_id, 1.0):.4f}",
                    cl.get("member_count"),
                    cl.get("is_tension_cluster", False)
                ])
        logger.info(f"Saved cluster_report.csv to {csv_path}")
    except Exception as e:
        logger.warning(f"Could not save cluster report CSV: {e}")
        
    state["clusters"] = list(clusters_map.values())
    state["clustering_complete"] = True
    
    stage_complete("Stage 6 — Cluster Finalisation", {
        "finalised_clusters_count": len(clusters_map),
        "mean_coherence": f"{np.mean(list(coherences.values())):.4f}" if coherences else "1.0000"
    }, run_id, 1.0)
    
    return state

def _run_full_clustering(state: PipelineState) -> PipelineState:
    logger.info("========================================")
    logger.info("RUNNING FULL PIPELINE CLUSTERING PATH (LEGACY)")
    logger.info("========================================")
    
    run_id = state.get("run_id", "test_run")
    query = state.get("query", "qualitative analysis")
    supabase = get_client()

    try:
        codes_resp = supabase.table("codes").select("*").eq("run_id", run_id).eq("groundedness_status", "verified").execute()
        verified_codes = codes_resp.data
    except Exception as e:
        error_msg = f"Failed to retrieve verified codes: {str(e)}"
        logger.error(error_msg)
        state["errors"].append(error_msg)
        return state

    if not verified_codes:
        logger.warning(f"No verified codes found for run_id: '{run_id}'. Skipping clustering.")
        state["errors"].append("ClusteringAgent skipped: no verified codes found.")
        return state

    aligned_codes, embeddings = get_code_embeddings(verified_codes)
    if len(aligned_codes) == 0:
        logger.error("No code embeddings could be retrieved. Skipping.")
        return state

    labels, embs_2d, embs_reduced = run_clustering(embeddings)
    coherence_scores = compute_cluster_coherence(embeddings, labels)

    cluster_groups = {}
    for idx, c in enumerate(aligned_codes):
        lbl = str(labels[idx])
        c["cluster_index_label"] = lbl
        c["emb_2d"] = embs_2d[idx].tolist()
        if lbl not in cluster_groups:
            cluster_groups[lbl] = []
        cluster_groups[lbl].append(c)

    try:
        llm = GroqLLM()
    except Exception as e:
        error_msg = f"Failed to initialize GroqLLM: {str(e)}"
        logger.error(error_msg)
        state["errors"].append(error_msg)
        return state

    clusters_saved = []
    noise_codes = []
    coherence_warning_threshold = getattr(settings, "CLUSTER_COHERENCE_WARNING_THRESHOLD", 0.45)

    for lbl, group in cluster_groups.items():
        if lbl == "-1":
            for c in group:
                noise_codes.append(c)
                try:
                    supabase.table("codes").update({"cluster_id": None}).eq("id", c["id"]).execute()
                except Exception as e:
                    logger.error(f"Failed to update noise code record: {str(e)}")
            continue

        memo = generate_cluster_memo(llm, query, lbl, group)
        coherence = coherence_scores.get(lbl, 1.0)
        
        cluster_record = {
            "cluster_index": int(lbl.split("_")[0]),
            "cluster_label": memo["cluster_label"],
            "coherence_score": coherence,
            "member_count": len(group),
            "member_code_ids": [c["id"] for c in group],
            "representative_code": memo["representative_code"],
            "key_themes": memo["key_themes"],
            "memo": memo,
            "is_noise": False,
            "flagged_for_review": coherence < coherence_warning_threshold,
            "run_id": run_id
        }

        try:
            db_resp = supabase.table("clusters").insert(cluster_record).execute()
            if db_resp.data:
                cluster_id = db_resp.data[0]["id"]
                cluster_record["id"] = cluster_id
                clusters_saved.append(cluster_record)
                
                for c in group:
                    c["cluster_id"] = cluster_id
                    supabase.table("codes").update({"cluster_id": cluster_id}).eq("id", c["id"]).execute()

                if coherence < coherence_warning_threshold:
                    supabase.table("human_review_queue").insert({
                        "item_type": "cluster",
                        "item_id": cluster_id,
                        "reason": "Low coherence cluster",
                        "context": {
                            "cluster_label": memo["cluster_label"],
                            "coherence_score": coherence,
                            "codes": [c["code"] for c in group]
                        },
                        "status": "pending",
                        "run_id": run_id
                    }).execute()
        except Exception as e:
            logger.error(f"Failed to save cluster record: {str(e)}")

    state["clusters"] = clusters_saved
    state["noise_codes"] = noise_codes
    state["clustering_complete"] = True
    return state

def clustering_agent(state: PipelineState) -> PipelineState:
    """
    ClusteringAgent execution node. Routes to the finalized path in V2 or full path in legacy/baselines.
    """
    # If state contains bertopic_clusters, or if we have already built the clusters, run finalization
    if state.get("bertopic_clusters") or state.get("codes") and any("cluster_id" in c for c in state["codes"]):
        return _finalise_clusters(state)
    else:
        return _run_full_clustering(state)
