"""
ClusteringAgent: Uses UMAP + HDBSCAN + GMM to cluster codes, computes coherence, and writes memos.
"""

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

    # Fetch embeddings in one batch
    try:
        # Supabase pgvector embedding is stored in the chunks table
        chunks_resp = supabase.table("chunks").select("passage_id, embedding").in_("passage_id", passage_ids).execute()
        chunks_data = chunks_resp.data
    except Exception as e:
        logger.error(f"Failed to query chunk embeddings: {str(e)}")
        return [], np.empty((0, 768))

    embedding_map = {}
    for ch in chunks_data:
        # Check if embedding exists and is a valid list/vector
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
    Implements the oversized-cluster GMM splitter if a single category is analytically unhelpful (>35%).
    """
    n_samples = len(embeddings)
    logger.info(f"Running clustering algorithms on {n_samples} code embeddings...")

    if n_samples < 15:
        logger.warning(f"Extremely small code set ({n_samples}). Bypassing standard UMAP/HDBSCAN parameters to avoid model crash/noise.")
        # Fallbacks: direct projections
        embeddings_2d = embeddings[:, :2] if embeddings.shape[1] >= 2 else np.zeros((n_samples, 2))
        embeddings_reduced = embeddings[:, :min(10, n_samples - 1)] if n_samples > 1 else embeddings
        
        # Group into min(5, n_samples) clusters using GMM to ensure at least 4-5 categories are generated
        n_comp = min(5, n_samples)
        if n_comp > 1:
            gmm = GaussianMixture(n_components=n_comp, covariance_type='diag', random_state=42)
            labels = gmm.fit_predict(embeddings_reduced)
        else:
            labels = np.zeros(n_samples, dtype=int)
        return labels, embeddings_2d, embeddings_reduced

    # 1. 2D UMAP for visualization only
    logger.info("Executing 2D UMAP projection...")
    reducer_2d = umap.UMAP(
        n_components=2,
        metric='cosine',
        random_state=42
    )
    embeddings_2d = reducer_2d.fit_transform(embeddings)

    # 2. High-Dimensional UMAP for clustering input
    n_comp = 20 if n_samples >= 50 else 10
    n_comp = min(n_comp, n_samples - 2)
    n_comp = max(2, n_comp)

    n_neighbors = min(10, n_samples - 1)
    n_neighbors = max(2, n_neighbors)

    logger.info(f"Executing High-Dim ({n_comp}D) UMAP reduction...")
    reducer_high = umap.UMAP(
        n_components=n_comp,
        n_neighbors=n_neighbors,
        min_dist=0.1,
        metric='cosine',
        random_state=42
    )
    embeddings_reduced = reducer_high.fit_transform(embeddings)

    # 3. Initial HDBSCAN clustering
    min_cluster_size = max(
        getattr(settings, "HDBSCAN_MIN_CLUSTER_SIZE_FLOOR", 3),
        int(n_samples * getattr(settings, "HDBSCAN_MIN_CLUSTER_SIZE_FRACTION", 0.04))
    )
    min_cluster_size = min(min_cluster_size, n_samples - 1)
    min_cluster_size = max(2, min_cluster_size)

    min_samples = getattr(settings, "HDBSCAN_MIN_SAMPLES", 2)
    min_samples = min(min_samples, min_cluster_size)

    logger.info(f"Running HDBSCAN (min_cluster_size={min_cluster_size}, min_samples={min_samples})...")
    clusterer = hdbscan.HDBSCAN(
        min_cluster_size=min_cluster_size,
        min_samples=min_samples,
        metric='euclidean',
        cluster_selection_method='eom'
    )
    labels = clusterer.fit_predict(embeddings_reduced)

    # 4. Critical Point: Oversized Cluster Splitter Handler
    max_fraction = getattr(settings, "MAX_CLUSTER_SIZE_FRACTION", 0.35)
    labels_list = labels.tolist()
    counts = Counter(labels_list)
    
    logger.info(f"Initial HDBSCAN labels generated: {dict(counts)}")

    for lbl, count in list(counts.items()):
        if lbl != -1 and count > (max_fraction * n_samples) and count >= 4:
            logger.warning(
                f"Cluster '{lbl}' is oversized ({count}/{n_samples} items, {count/n_samples:.1%}). "
                f"Triggering sub-clustering split handler..."
            )

            # Get indices of elements in this cluster
            indices = [i for i, l in enumerate(labels_list) if l == lbl]
            cluster_embs = embeddings[indices]

            # Re-run UMAP + HDBSCAN on just this subset with tight parameters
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

            # If HDBSCAN still failed to split (only one cluster), apply GMM
            if len(unique_sub - {-1}) <= 1:
                logger.info("HDBSCAN split yielded no distinct sub-clusters. Applying GMM (k=3) for hard partition...")
                gmm = GaussianMixture(n_components=3, covariance_type='full', random_state=42)
                gmm.fit(sub_reduced)
                sub_labels = gmm.predict(sub_reduced)

            # Update master labels list
            # Format: original label 'lbl' becomes 'lbl_0', 'lbl_1', 'lbl_2' depending on split
            for idx_in_sub, real_idx in enumerate(indices):
                sub_lbl = sub_labels[idx_in_sub]
                # Map -1 noise in sub-cluster to parent label L_0, others to L_1, L_2
                sub_suffix = f"_{sub_lbl}" if sub_lbl != -1 else "_0"
                labels_list[real_idx] = f"{lbl}{sub_suffix}"

            logger.info(f"Oversized cluster '{lbl}' split successfully completed.")

    # Enforce user request: if there are fewer than 4 distinct categories, use GMM to generate 4-5 categories
    unique_clusters = {lbl for lbl in labels_list if str(lbl) != "-1"}
    logger.info(f"Total categories identified by HDBSCAN: {len(unique_clusters)} ({unique_clusters})")
    if len(unique_clusters) < 4:
        n_comp = min(5, n_samples)
        logger.info(f"Category count ({len(unique_clusters)}) is less than requested 4-5. Enforcing GMM partition with {n_comp} components...")
        gmm = GaussianMixture(n_components=n_comp, covariance_type='diag', random_state=42)
        gmm_labels = gmm.fit_predict(embeddings_reduced)
        labels_list = gmm_labels.tolist()

    # Convert back to numpy array of strings or object type to support string suffixes
    return np.array(labels_list, dtype=object), embeddings_2d, embeddings_reduced

def compute_cluster_coherence(embeddings: np.ndarray, labels: np.ndarray) -> Dict[str, float]:
    """
    Computes mean pairwise cosine similarity of passage embeddings in each unique non-noise category.
    """
    logger.info("Computing cluster coherence scores...")
    coherence_map = {}
    unique_labels = set(labels.tolist())

    for lbl in unique_labels:
        # String representation of noise label -1 or parent noise is skipped
        if str(lbl) == "-1":
            coherence_map[str(lbl)] = 0.0
            continue

        indices = [i for i, l in enumerate(labels) if l == lbl]
        cluster_embs = embeddings[indices]

        n = len(cluster_embs)
        if n <= 1:
            coherence_map[str(lbl)] = 1.0
            continue

        # Pairwise cosine similarity matrix
        sims = cosine_similarity(cluster_embs)
        # Average upper triangle excluding self-similarity diagonal
        triu_idx = np.triu_indices(n, k=1)
        mean_sim = float(sims[triu_idx].mean())
        coherence_map[str(lbl)] = round(mean_sim, 4)

        logger.info(f"Cluster '{lbl}' Coherence: {coherence_map[str(lbl)]:.4f} (Size: {n})")

    return coherence_map

def generate_cluster_memo(
    llm: GroqLLM,
    query: str,
    cluster_label: str,
    cluster_codes: List[Dict]
) -> Dict:
    """
    Invokes the LLM to generate a structured synthesis memo for a cluster of codes.
    Uses robust JSON parsers and handles low coherence flags.
    """
    # 1. Format code lists with passages
    code_list_str = ""
    for idx, c in enumerate(cluster_codes):
        code_list_str += f"{idx+1}. Code: '{c['code']}' | Quote: \"{c['verbatim_quote']}\"\n"

    user_prompt = CLUSTERING_USER_PROMPT.format(
        query=query,
        code_list_with_passages=code_list_str
    )
    system_prompt = CLUSTERING_SYSTEM_PROMPT

    try:
        res_text = llm.call_with_retry(prompt=user_prompt, system_prompt=system_prompt)
        parsed = parse_clustering_memo(res_text)
        if parsed:
            return parsed
    except Exception as e:
        logger.error(f"Cluster memo LLM generation failed: {str(e)}")

    # Minimal fallback structure on failure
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

def clustering_agent(state: PipelineState) -> PipelineState:
    """
    ClusteringAgent execution node.
    Loads verified codes, retrieves chunk embeddings, reduces dimensionality with UMAP,
    clusters with HDBSCAN + GMM, computes coherence, writes results and structured memos,
    and updates databases.
    """
    logger.info("========================================")
    logger.info("STARTING CLUSTERING AGENT MODULE (PHASE 5)")
    logger.info("========================================")

    state["current_stage"] = "clustering"
    run_id = state.get("run_id", "test_run")
    query = state.get("query", "qualitative analysis")
    supabase = get_client()

    # 1. Fetch verified codes from Supabase
    logger.info(f"Retrieving verified codes for run_id: '{run_id}'...")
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

    logger.info(f"Retrieved {len(verified_codes)} verified codes.")

    # 2. Get embeddings and align codes
    aligned_codes, embeddings = get_code_embeddings(verified_codes)
    if len(aligned_codes) == 0:
        logger.error("No code embeddings could be retrieved from Supabase. Skipping clustering.")
        state["errors"].append("ClusteringAgent skipped: no embeddings available.")
        return state

    # 3. Run dimensionality reduction and HDBSCAN clustering
    labels, embs_2d, embs_reduced = run_clustering(embeddings)

    # 4. Compute category coherence scores
    coherence_scores = compute_cluster_coherence(embeddings, labels)

    # 5. Group codes by label to prepare memo generation
    cluster_groups = {}
    for idx, c in enumerate(aligned_codes):
        lbl = str(labels[idx])
        c["cluster_index_label"] = lbl
        c["emb_2d"] = embs_2d[idx].tolist()
        if lbl not in cluster_groups:
            cluster_groups[lbl] = []
        cluster_groups[lbl].append(c)

    # Initialize GroqLLM for memo synthesis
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

    # 6. Generate memos and write clusters to Supabase
    for lbl, group in cluster_groups.items():
        if lbl == "-1":
            # Noise codes
            logger.info(f"Grouping {len(group)} codes as noise (-1)...")
            for c in group:
                noise_codes.append(c)
                # Update code record in Supabase indicating it is noise
                try:
                    supabase.table("codes").update({
                        "cluster_id": None
                    }).eq("id", c["id"]).execute()
                except Exception as e:
                    logger.error(f"Failed to update noise code record: {str(e)}")
            continue

        logger.info(f"Synthesizing structured qualitative memo for Category '{lbl}' ({len(group)} member codes)...")
        
        # Generate memo
        memo = generate_cluster_memo(llm, query, lbl, group)
        coherence = coherence_scores.get(lbl, 1.0)
        
        # Parse cluster index if it was split (e.g. "0_1" or "0")
        is_sub = "_" in lbl
        parent_id = None # Relational splitting parent reference in Phase 2
        
        cluster_record = {
            "cluster_index": int(lbl.split("_")[0]) if not is_sub else int(lbl.split("_")[0]),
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

        # Save cluster to Supabase clusters table
        try:
            db_resp = supabase.table("clusters").insert(cluster_record).execute()
            if db_resp.data:
                cluster_id = db_resp.data[0]["id"]
                cluster_record["id"] = cluster_id
                clusters_saved.append(cluster_record)
                
                logger.info(f"Category '{memo['cluster_label']}' saved successfully with ID: {cluster_id}")

                # Update member codes with cluster_id
                for c in group:
                    c["cluster_id"] = cluster_id
                    supabase.table("codes").update({
                        "cluster_id": cluster_id
                    }).eq("id", c["id"]).execute()

                # If low coherence, route to human review queue
                if coherence < coherence_warning_threshold:
                    logger.warning(f"Low coherence category '{memo['cluster_label']}' ({coherence:.3f}). Routing to human review queue.")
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

    # 7. Update state variables
    state["clusters"] = clusters_saved
    state["noise_codes"] = noise_codes
    state["clustering_complete"] = True

    # Check overall noise rate
    noise_rate = len(noise_codes) / len(aligned_codes) if len(aligned_codes) > 0 else 0.0
    logger.info(f"Clustering complete. Created {len(clusters_saved)} categories. Noise rate: {noise_rate:.1%}")

    noise_warning = getattr(settings, "NOISE_RATE_WARNING", 0.30)
    if noise_rate > noise_warning:
        warn_msg = f"Clustering noise rate is high: {noise_rate:.1%} (Target: <= {noise_warning:.1%}). Review coding heterogeneity."
        logger.warning(warn_msg)
        state["errors"].append(warn_msg)

    return state
