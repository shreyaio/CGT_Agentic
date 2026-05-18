"""
Text chunking and diversity sampling utilities.
Splits research text into standardized overlapping chunks,
and applies Maximal Marginal Relevance (MMR) selection to full-text documents.
"""

import numpy as np
from typing import List, Dict
from langchain_text_splitters import RecursiveCharacterTextSplitter
from sentence_transformers import SentenceTransformer

from config import settings
from utils.logging_utils import get_logger

logger = get_logger(__name__)

# Initialize local lightweight MiniLM model for diversity sampling
# This is loaded globally as a singleton once needed
_fast_model = None

def get_fast_model() -> SentenceTransformer:
    """
    Singleton getter for fast local MiniLM model used in diversity sampling.
    """
    global _fast_model
    if _fast_model is None:
        logger.info("Initializing fast local sentence-transformer (all-MiniLM-L6-v2) for diversity sampling...")
        _fast_model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
    return _fast_model

def chunk_text(text: str, paper_id: str, source: str) -> List[Dict]:
    """
    Splits text into overlapping chunks using RecursiveCharacterTextSplitter.
    If the source is 'fulltext', applies greedy diversity sampling (MMR)
    to select at most MAX_CHUNKS_PER_PAPER chunks.
    """
    if not text or not text.strip():
        return []

    # 1. Apply Recursive Character Chunking
    # Character sizes approximated from tokens (4 characters per token average)
    char_chunk_size = settings.CHUNK_SIZE_TOKENS * 4
    char_chunk_overlap = settings.CHUNK_OVERLAP_TOKENS * 4

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=char_chunk_size,
        chunk_overlap=char_chunk_overlap,
        length_function=len,
        separators=["\n\n", "\n", " ", ""]
    )

    raw_chunks = splitter.split_text(text)
    logger.info(f"Split document {paper_id} ({source}) into {len(raw_chunks)} raw chunks.")

    # Convert to initial structured dictionaries
    chunks = []
    for idx, chunk_txt in enumerate(raw_chunks):
        chunks.append({
            "passage_id": f"{paper_id}_{idx:04d}",
            "paper_id": paper_id,
            "chunk_index": idx,
            "text": chunk_txt,
            "chunk_source": source,
            "page_number": None
        })

    # 2. Apply Diversity Sampling if fulltext and over limit
    max_chunks = getattr(settings, 'MAX_CHUNKS_PER_PAPER', 15)
    if source == "fulltext" and len(chunks) > max_chunks:
        logger.info(f"Applying diversity sampling (MMR) to select top {max_chunks} of {len(chunks)} chunks for {paper_id}...")
        try:
            fast_model = get_fast_model()
            texts = [c["text"] for c in chunks]
            
            # Encode texts to 384-dimensional embeddings
            embeddings = fast_model.encode(texts, convert_to_numpy=True)
            
            # Normalize embeddings to compute cosine similarity via dot product
            norms = np.linalg.norm(embeddings, axis=1, keepdims=True)
            # Avoid division by zero
            normalized_emb = embeddings / np.where(norms == 0, 1.0, norms)
            sim_matrix = np.dot(normalized_emb, normalized_emb.T)

            # Greedily select the most diverse set of chunks
            selected_indices = [0]  # Start with the first chunk (introductory context)
            
            while len(selected_indices) < max_chunks:
                best_candidate = -1
                min_max_sim = float("inf")
                
                for candidate in range(len(chunks)):
                    if candidate in selected_indices:
                        continue
                    
                    # Compute maximum similarity to any already-selected chunk
                    max_sim = max(sim_matrix[candidate, selected] for selected in selected_indices)
                    
                    # We want to select the candidate that minimizes this maximum similarity
                    if max_sim < min_max_sim:
                        min_max_sim = max_sim
                        best_candidate = candidate
                
                if best_candidate != -1:
                    selected_indices.append(best_candidate)
                else:
                    break

            # Sort selected indices to preserve the original reading/chronological order
            selected_indices.sort()
            chunks = [chunks[i] for i in selected_indices]
            
            # Re-index remaining chunks
            for idx, c in enumerate(chunks):
                c["chunk_index"] = idx
                c["passage_id"] = f"{paper_id}_{idx:04d}"

            logger.info(f"Successfully selected {len(chunks)} diverse chunks for {paper_id}.")

        except Exception as e:
            logger.error(f"Diversity sampling failed for {paper_id}, falling back to top sequential chunks. Error: {str(e)}")
            # Fallback: slice top sequential chunks
            chunks = chunks[:max_chunks]
            for idx, c in enumerate(chunks):
                c["chunk_index"] = idx
                c["passage_id"] = f"{paper_id}_{idx:04d}"

    return chunks
