"""
Baseline 2: SPECTER2 embeddings + K-Means clustering.
"""

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.cluster import KMeans

from db.supabase_client import get_client
from utils.logging_utils import get_logger
from evaluation.metrics import cluster_coherence, inter_cluster_distance, cluster_count_stability, traceability_rate

logger = get_logger("baseline_embeddings")

def run_baseline_embeddings(run_id: str = "audit_run_phase2") -> dict:
    """
    Executes SPECTER2 Embeddings + K-Means baseline.
    Bypasses LLM coding, runs K-Means directly on chunk SPECTER2 embeddings,
    extracts top 3 TF-IDF words per chunk as code labels, and computes metrics.
    """
    logger.info(f"Running Baseline Embeddings + K-Means for run_id: '{run_id}'...")
    
    supabase = get_client()
    try:
        chunks_resp = supabase.table("chunks").select("*").eq("run_id", run_id).execute()
        chunks = chunks_resp.data
    except Exception as e:
        logger.error(f"Failed to fetch chunks from Supabase: {str(e)}")
        return {}

    if not chunks:
        logger.warning(f"No chunks found for run_id: '{run_id}'. Embeddings baseline aborted.")
        return {}

    # Filter chunks with both text and embedding
    chunks = [ch for ch in chunks if ch.get("text") and ch.get("embedding")]
    
    texts = [ch["text"] for ch in chunks]
    if len(texts) < 2:
        logger.warning("Too few text chunks to execute embeddings baseline.")
        return {}

    # Extract high-dim SPECTER2 embeddings
    embeddings_list = []
    for ch in chunks:
        emb = ch.get("embedding")
        if emb:
            if isinstance(emb, str):
                emb = [float(x) for x in emb.strip("[]").split(",")]
            embeddings_list.append(emb)

    if not embeddings_list:
        logger.error("No SPECTER2 embeddings found on chunks. Baseline aborted.")
        return {}
        
    embeddings = np.array(embeddings_list, dtype=float)

    # 1. Fit K-Means directly on the SPECTER2 embeddings
    n_clusters = 3 if len(chunks) >= 3 else len(chunks)
    kmeans = KMeans(n_clusters=n_clusters, random_state=42)
    labels = kmeans.fit_predict(embeddings)

    # 2. Derive top 3 TF-IDF terms per chunk for qualitative labelling
    vectorizer = TfidfVectorizer(max_features=1000, stop_words="english")
    tfidf_matrix = vectorizer.fit_transform(texts)
    feature_names = vectorizer.get_feature_names_out()

    codes = []
    for idx, ch in enumerate(chunks):
        row = tfidf_matrix[idx].toarray()[0]
        top_indices = row.argsort()[-3:][::-1]
        terms = [feature_names[ti] for ti in top_indices if row[ti] > 0]
        code_label = ", ".join(terms) if terms else "unthemed"
        codes.append({
            "id": ch["id"],
            "code": code_label,
            "verbatim_quote": "",  # Embeddings baseline has no LLM/traceability quote
            "passage_id": ch["passage_id"],
            "paper_id": ch.get("paper_id")
        })

    # 3. Compute metrics
    coherence = cluster_coherence(embeddings, labels)
    inter_dist = inter_cluster_distance(embeddings, labels)
    stability = cluster_count_stability(embeddings)
    traceability = traceability_rate(codes)

    results = {
        "method": "Embeddings + K-Means",
        "clusters_count": n_clusters,
        "coherence": coherence,
        "inter_cluster_distance": inter_dist,
        "stability": stability,
        "traceability": traceability,
        "codes": codes
    }
    
    logger.info(f"Baseline Embeddings complete. Clusters: {n_clusters} | Coherence: {coherence:.4f}")
    return results
