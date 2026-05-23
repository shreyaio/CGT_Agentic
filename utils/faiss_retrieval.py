"""
faiss_retrieval.py — FAISS index builder and retrieval for chunk embeddings.
Uses IndexFlatIP (inner product) on L2-normalised vectors = cosine similarity.
"""

import faiss
import numpy as np
from typing import Tuple

def build_index(embeddings: np.ndarray) -> faiss.Index:
    """Build and return a FAISS flat inner-product index."""
    emb = embeddings.astype("float32")
    faiss.normalize_L2(emb)
    index = faiss.IndexFlatIP(emb.shape[1])
    index.add(emb)
    return index

def search_top_k(index: faiss.Index, query: np.ndarray, k: int) -> Tuple[np.ndarray, np.ndarray]:
    """Returns (similarities, indices) for top-k nearest neighbours."""
    q = query.astype("float32").reshape(1, -1)
    faiss.normalize_L2(q)
    sims, idxs = index.search(q, k)
    return sims[0], idxs[0]

def search_in_sim_range(index: faiss.Index, query: np.ndarray,
                        sim_lower: float, sim_upper: float, k: int) -> Tuple[np.ndarray, np.ndarray]:
    """Retrieve k nearest neighbours within a cosine similarity range."""
    sims, idxs = search_top_k(index, query, index.ntotal)
    mask = (sims >= sim_lower) & (sims <= sim_upper)
    filtered_sims = sims[mask][:k]
    filtered_idxs = idxs[mask][:k]
    return filtered_sims, filtered_idxs
