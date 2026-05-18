"""
Metrics module calculating cluster coherence, inter-cluster distance, stability, and traceability.
"""

import random
import numpy as np
from typing import List, Dict
from sklearn.metrics.pairwise import cosine_similarity

def cluster_coherence(embeddings: np.ndarray, labels: np.ndarray) -> float:
    """
    Computes the mean intra-cluster cosine similarity of all clusters (excluding noise label -1).
    """
    if len(embeddings) == 0:
        return 0.0
        
    unique_labels = set(labels.tolist())
    coherences = []
    
    for lbl in unique_labels:
        if str(lbl) == "-1":
            continue
            
        indices = [i for i, l in enumerate(labels) if l == lbl]
        cluster_embs = embeddings[indices]
        n = len(cluster_embs)
        
        if n <= 1:
            coherences.append(1.0)
            continue
            
        sims = cosine_similarity(cluster_embs)
        triu_idx = np.triu_indices(n, k=1)
        mean_sim = float(sims[triu_idx].mean())
        coherences.append(mean_sim)
        
    return float(np.mean(coherences)) if coherences else 0.0

def inter_cluster_distance(embeddings: np.ndarray, labels: np.ndarray) -> float:
    """
    Computes the mean pairwise cosine distance (1 - cosine similarity) between cluster centroids.
    """
    if len(embeddings) == 0:
        return 0.0
        
    unique_labels = set(labels.tolist())
    centroids = []
    
    for lbl in unique_labels:
        if str(lbl) == "-1":
            continue
            
        indices = [i for i, l in enumerate(labels) if l == lbl]
        cluster_embs = embeddings[indices]
        
        if len(cluster_embs) > 0:
            centroids.append(np.mean(cluster_embs, axis=0))
            
    n_centroids = len(centroids)
    if n_centroids < 2:
        return 0.0
        
    sims = cosine_similarity(centroids)
    distances = 1.0 - sims
    triu_idx = np.triu_indices(n_centroids, k=1)
    
    return float(distances[triu_idx].mean())

def cluster_count_stability(embeddings: np.ndarray, n_seeds: int = 10) -> float:
    """
    Computes the standard deviation of cluster counts (excluding noise) over multiple UMAP + HDBSCAN runs
    varying the random state/seed to measure clustering stability.
    """
    n_samples = len(embeddings)
    if n_samples < 5:
        return 0.0
        
    import umap
    import hdbscan
    
    cluster_counts = []
    for seed in range(n_seeds):
        n_comp = min(20, n_samples - 2)
        n_comp = max(2, n_comp)
        n_neighbors = min(10, n_samples - 1)
        n_neighbors = max(2, n_neighbors)
        
        try:
            # Vary seed in UMAP projection to introduce stochasticity
            reducer = umap.UMAP(
                n_components=n_comp,
                n_neighbors=n_neighbors,
                min_dist=0.1,
                metric='cosine',
                random_state=seed
            )
            reduced = reducer.fit_transform(embeddings)
            
            min_size = max(3, int(n_samples * 0.04))
            min_size = min(min_size, n_samples - 1)
            min_size = max(2, min_size)
            
            clusterer = hdbscan.HDBSCAN(
                min_cluster_size=min_size,
                min_samples=1,
                metric='euclidean'
            )
            labels = clusterer.fit_predict(reduced)
            unique_lbls = set(labels.tolist()) - {-1}
            cluster_counts.append(len(unique_lbls))
        except Exception:
            cluster_counts.append(1)
            
    return float(np.std(cluster_counts))

def traceability_rate(codes: List[Dict]) -> float:
    """
    Computes the fraction of codes containing a valid non-empty verbatim quote.
    """
    if not codes:
        return 0.0
        
    traceable = sum(1 for c in codes if c.get("verbatim_quote") and str(c.get("verbatim_quote")).strip())
    return float(traceable / len(codes))

def spot_check_sampler(codes: List[Dict], n: int = 30) -> List[Dict]:
    """
    Selects a deterministic/seeded random sample of n codes for qualitative human evaluation.
    """
    if not codes:
        return []
        
    sample_size = min(n, len(codes))
    # Seed for consistent audit reproduction
    random.seed(42)
    return random.sample(codes, sample_size)
