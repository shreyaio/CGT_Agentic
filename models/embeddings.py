"""
Embedding model class for SPECTER2 academic embeddings.
Supports local sentence-transformers execution, HuggingFace Inference API call,
and a robust 60-second wait retry mechanism with local MiniLM-L6-v2 zero-padded fallback.
"""

import os
import time
import numpy as np
from typing import List, Dict
from sentence_transformers import SentenceTransformer
from huggingface_hub import InferenceClient

from config import settings
from utils.logging_utils import get_logger

logger = get_logger(__name__)

class EmbeddingModel:
    """
    Loads and runs the academic SPECTER2 embedding model.
    Provides batch processing, automatic API-to-local fallback, and dimensions matching.
    """

    def __init__(self):
        self.use_local = getattr(settings, 'SPECTER2_USE_LOCAL', False)
        self.token = os.getenv("HUGGINGFACE_TOKEN")
        self.local_model = None
        self.client = None
        self.fallback_model = None

        if self.use_local:
            logger.info("Configured to use LOCAL SPECTER2 model via SentenceTransformers.")
            try:
                self.local_model = SentenceTransformer("allenai/specter2_base")
                logger.info("Successfully loaded local SPECTER2 model (allenai/specter2_base).")
            except Exception as e:
                logger.error(f"Failed to load local SPECTER2 model: {str(e)}. Defaulting to Inference API.")
                self.use_local = False

        if not self.use_local:
            logger.info("Configured to use HuggingFace INFERENCE API for SPECTER2.")
            if not self.token:
                logger.warning("HUGGINGFACE_TOKEN environment variable is not set. API calls might fail due to rate limits.")
            self.client = InferenceClient(token=self.token)
        self.api_failed = False

    def _get_fallback_model(self) -> SentenceTransformer:
        """
        Loads the fallback MiniLM model locally on demand.
        """
        if self.fallback_model is None:
            logger.info("Initializing local fallback embedding model (sentence-transformers/all-MiniLM-L6-v2)...")
            self.fallback_model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
        return self.fallback_model

    def _use_local_fallback(self, texts: List[str], chunks: List[Dict]) -> List[Dict]:
        """
        Applies local sentence-transformers fallback embedding and pads it to 768 dimensions.
        """
        try:
            fallback = self._get_fallback_model()
            fallback_embs = fallback.encode(texts, convert_to_numpy=True)
            
            for idx, c in enumerate(chunks):
                # Local MiniLM is 384 dimensions. To store in vector(768) table,
                # we zero-pad the remaining 384 dimensions to avoid pgvector dimension mismatch.
                minilm_vec = fallback_embs[idx].tolist()
                padded_vec = minilm_vec + [0.0] * 384
                
                c["embedding"] = padded_vec
                c["embedding_model"] = "fallback_minilm"
                
            logger.info(f"Successfully processed {len(chunks)} chunks using zero-padded MiniLM fallback.")
            return chunks
        except Exception as fallback_err:
            logger.error(f"Fallback embedding model also failed: {str(fallback_err)}")
            raise fallback_err

    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        """
        Embeds a list of texts using SPECTER2.
        Returns a list of 768-dimensional float vectors.
        """
        if self.use_local:
            # Local sentence-transformers execution
            embeddings = self.local_model.encode(texts, convert_to_numpy=True)
            return [x.tolist() for x in embeddings]
        else:
            # HuggingFace Inference API call
            embeddings = []
            for idx, text in enumerate(texts):
                # Request feature extraction for single text to bypass API payload size constraints
                res = self.client.feature_extraction(text, model="allenai/specter2")
                
                # Parse standard HuggingFace outputs (could be numpy, bytes, or parsed lists)
                if hasattr(res, "tolist"):
                    vector = res.tolist()
                elif isinstance(res, bytes):
                    import json
                    vector = json.loads(res.decode("utf-8"))
                else:
                    vector = list(res)
                
                # Check for standard nested structures (list of lists of floats)
                if isinstance(vector, list) and len(vector) > 0 and isinstance(vector[0], list):
                    vector = vector[0]
                    
                embeddings.append([float(x) for x in vector])
            return embeddings

    def embed_batch(self, chunks: List[Dict], batch_size: int = 16) -> List[Dict]:
        """
        Processes a list of chunks, populating 'embedding' and 'embedding_model' columns.
        Includes a 60-second retry mechanism for API calls and switches to local MiniLM fallback
        on final error.
        """
        if not chunks:
            return []

        logger.info(f"Embedding batch of {len(chunks)} chunks...")
        texts = [c["text"] for c in chunks]

        # Fast-path fallback if API has previously failed in this execution
        if not self.use_local and self.api_failed:
            logger.info("HF Inference API previously failed. Skipping API call and using local MiniLM fallback directly.")
            return self._use_local_fallback(texts, chunks)

        try:
            # Attempt A: Standard SPECTER2 embedding (local or API)
            try:
                embeddings = self.embed_texts(texts)
                for idx, c in enumerate(chunks):
                    c["embedding"] = embeddings[idx]
                    c["embedding_model"] = "specter2"
                return chunks
            except Exception as api_err:
                if self.use_local:
                    # If local failed, raise immediately (no API retry)
                    raise api_err

                # Connection or rate limit error on HF Hub
                logger.warning(f"SPECTER2 API call failed: {str(api_err)}. Retrying in 60 seconds...")
                time.sleep(60)
                
                # Attempt B: Retry once
                embeddings = self.embed_texts(texts)
                for idx, c in enumerate(chunks):
                    c["embedding"] = embeddings[idx]
                    c["embedding_model"] = "specter2"
                logger.info("Successfully recovered from API error on second attempt.")
                return chunks

        except Exception as final_err:
            # Attempt C: Trigger Fallback local MiniLM model
            logger.error(f"SPECTER2 embedding process failed completely: {str(final_err)}. Switching to local MiniLM-L6-v2 fallback.")
            if not self.use_local:
                self.api_failed = True
            return self._use_local_fallback(texts, chunks)
