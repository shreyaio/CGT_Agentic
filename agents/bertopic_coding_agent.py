"""
bertopic_coding_agent.py — Stage 4: BERTopic + KeyBERT + cluster-level LLM coding.
"""

import os
import sys
import time
import json
import numpy as np
from typing import List, Dict, Tuple, Optional
from collections import Counter

from bertopic import BERTopic
from umap import UMAP
from hdbscan import HDBSCAN
from keybert import KeyBERT
from sklearn.mixture import GaussianMixture
from sklearn.metrics.pairwise import cosine_similarity

from config import settings
from db.supabase_client import get_client
from utils.logging_utils import get_logger
from graph.state import PipelineState
from models.llm import GroqLLM
from prompts.bertopic_coding_prompts import BERTOPIC_CODING_PROMPT, parse_bertopic_coding_response
from utils.observability import stage_complete
from utils.isr_exporter import log_llm_call

logger = get_logger("bertopic_coding_agent")

def get_chunk_embeddings(passage_ids: List[str], run_id: str) -> List[Dict]:
    """Retrieves text and SPECTER2 embeddings from Supabase chunks table."""
    if not passage_ids:
        return []
    logger.info(f"Retrieving embeddings for {len(passage_ids)} passage chunks from Supabase...")
    supabase = get_client()
    try:
        resp = supabase.table("chunks").select("passage_id", "text", "embedding", "paper_id").in_("passage_id", passage_ids).execute()
        return resp.data or []
    except Exception as e:
        logger.error(f"Failed to query chunk embeddings: {e}")
        return []

def run_bertopic_clustering(texts: List[str], embeddings: np.ndarray) -> np.ndarray:
    """Runs UMAP + HDBSCAN + BERTopic on chunk texts and embeddings."""
    n_samples = len(texts)
    
    # Safe fallback for extremely small corpora
    if n_samples < 4:
        logger.info(f"Corpus size too small ({n_samples}). Mapping all to topic 0.")
        return np.zeros(n_samples, dtype=int)
        
    # Get parameters from settings
    umap_n_neighbors = getattr(settings, 'UMAP_N_NEIGHBORS', 10)
    umap_min_dist = getattr(settings, 'UMAP_MIN_DIST', 0.1)
    umap_high_dim = getattr(settings, 'UMAP_HIGH_DIM', 20)
    random_seed = getattr(settings, 'BERTOPIC_RANDOM_SEED', 42)
    
    hdbscan_min_fraction = getattr(settings, 'HDBSCAN_MIN_CLUSTER_SIZE_FRACTION', 0.04)
    hdbscan_min_floor = getattr(settings, 'HDBSCAN_MIN_CLUSTER_SIZE_FLOOR', 3)
    hdbscan_min_samples = getattr(settings, 'HDBSCAN_MIN_SAMPLES', 2)
    
    min_cluster_size = max(hdbscan_min_floor, int(n_samples * hdbscan_min_fraction))
    min_cluster_size = min(min_cluster_size, n_samples - 1)
    min_cluster_size = max(2, min_cluster_size)
    
    min_samples = min(hdbscan_min_samples, min_cluster_size)
    
    # Keep n_neighbors safe
    n_neighbors = min(umap_n_neighbors, n_samples - 1)
    n_neighbors = max(2, n_neighbors)
    
    # Keep UMAP dimensions safe
    umap_dim = min(umap_high_dim, n_samples - 2)
    umap_dim = max(2, umap_dim)
    
    logger.info(f"Initializing UMAP (neighbors={n_neighbors}, dim={umap_dim}) and HDBSCAN (min_cluster_size={min_cluster_size})...")
    
    umap_model = UMAP(
        n_neighbors=n_neighbors,
        n_components=umap_dim,
        min_dist=umap_min_dist,
        metric='cosine',
        random_state=random_seed
    )
    
    hdbscan_model = HDBSCAN(
        min_cluster_size=min_cluster_size,
        min_samples=min_samples,
        metric='euclidean',
        cluster_selection_method='eom',
        prediction_data=True
    )
    
    nr_topics = getattr(settings, 'BERTOPIC_NR_TOPICS', 'auto')
    top_n_words = getattr(settings, 'BERTOPIC_TOP_N_WORDS', 10)
    outlier_prob = getattr(settings, 'BERTOPIC_OUTLIER_MIN_PROBABILITY', 0.20)
    
    try:
        topic_model = BERTopic(
            umap_model=umap_model,
            hdbscan_model=hdbscan_model,
            nr_topics=nr_topics,
            top_n_words=top_n_words,
            calculate_probabilities=True,
            verbose=False
        )
        topics, probs = topic_model.fit_transform(texts, embeddings=embeddings)
        
        # Outlier reduction
        try:
            topics = topic_model.reduce_outliers(texts, topics, threshold=outlier_prob)
            logger.info("Outlier reduction completed successfully.")
        except Exception as oe:
            logger.warning(f"Outlier reduction skipped: {oe}")
            
        return np.array(topics)
    except Exception as e:
        logger.warning(f"BERTopic execution failed: {e}. Falling back to clean single cluster partition.")
        return np.zeros(n_samples, dtype=int)

def compute_cluster_coherence(embeddings: np.ndarray, topics: np.ndarray) -> Dict[str, float]:
    """Computes mean pairwise cosine similarity of passage embeddings in each unique non-noise topic."""
    coherence_map = {}
    unique_topics = set(topics.tolist())
    
    for t in unique_topics:
        if str(t) == "-1":
            coherence_map[str(t)] = 0.0
            continue
            
        indices = [i for i, val in enumerate(topics) if val == t]
        cluster_embs = embeddings[indices]
        n = len(cluster_embs)
        
        if n <= 1:
            coherence_map[str(t)] = 1.0
            continue
            
        sims = cosine_similarity(cluster_embs)
        triu_idx = np.triu_indices(n, k=1)
        mean_sim = float(sims[triu_idx].mean()) if len(triu_idx[0]) > 0 else 1.0
        coherence_map[str(t)] = round(mean_sim, 4)
        
    return coherence_map

def bertopic_coding_agent(state: PipelineState) -> PipelineState:
    """
    Stage 4: BERTopic + KeyBERT + one LLM call per cluster.
    Produces codes, candidate keyphrases, cluster memos.
    """
    logger.info("========================================")
    logger.info("STARTING BERTOPIC CODING AGENT (STAGE 4)")
    logger.info("========================================")
    
    state["current_stage"] = "bertopic_coding"
    run_id = state.get("run_id", "test_run")
    query = state.get("query", "qualitative analysis")
    
    salience_ids = state.get("salience_filtered_passage_ids", [])
    if not salience_ids:
        logger.error("No salience passage IDs found in state. Skipping coding agent.")
        state["errors"].append("BERTopicCodingAgent skipped: no salience IDs in state.")
        return state
        
    start_time = time.time()
    
    # 4a — Retrieve embeddings
    db_chunks = get_chunk_embeddings(salience_ids, run_id)
    if not db_chunks:
        logger.error("No chunk records or embeddings could be fetched from Supabase.")
        state["errors"].append("BERTopicCodingAgent skipped: DB query failed.")
        return state
        
    # Align chunks and filter to those with embeddings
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
        logger.error("No chunks possessed valid SPECTER2 embeddings. Skipping coding agent.")
        state["errors"].append("BERTopicCodingAgent skipped: 0 chunks with embeddings.")
        return state
        
    embeddings = np.array(embedding_vectors, dtype=float)
    texts = [c["text"] for c in aligned_chunks]
    
    n_chunks = len(texts)
    logger.info(f"Loaded {n_chunks} text chunks with valid SPECTER2 embeddings.")
    
    # 4b — BERTopic Initial Clustering
    topics = run_bertopic_clustering(texts, embeddings)
    
    # 4e — Oversized cluster handling (Sub-clustering split)
    max_fraction = getattr(settings, "MAX_CLUSTER_SIZE_FRACTION", 0.35)
    counts = Counter(topics.tolist())
    logger.info(f"Initial topic distribution count: {dict(counts)}")
    
    topics_list = topics.tolist()
    
    for t, count in list(counts.items()):
        if t != -1 and count > (max_fraction * n_chunks) and count >= 4:
            logger.warning(f"Topic {t} is oversized ({count}/{n_chunks} chunks). Triggering tight sub-clustering...")
            
            indices = [i for i, val in enumerate(topics_list) if val == t]
            sub_embs = embeddings[indices]
            sub_texts = [texts[i] for i in indices]
            
            sub_n_samples = len(sub_embs)
            sub_n_comp = min(5, sub_n_samples - 2)
            sub_n_comp = max(2, sub_n_comp)
            
            sub_reducer = UMAP(
                n_components=sub_n_comp,
                n_neighbors=max(2, min(5, sub_n_samples - 1)),
                metric='cosine',
                random_state=42
            )
            sub_reduced = sub_reducer.fit_transform(sub_embs)
            
            sub_clusterer = HDBSCAN(
                min_cluster_size=2,
                min_samples=1,
                metric='euclidean',
                cluster_selection_method='eom'
            )
            sub_labels = sub_clusterer.fit_predict(sub_reduced)
            
            # GMM hard split fallback
            if len(set(sub_labels) - {-1}) <= 1:
                logger.info("HDBSCAN sub-split failed to branch. Applying GMM (k=3) split...")
                gmm = GaussianMixture(n_components=min(3, sub_n_samples), covariance_type='full', random_state=42)
                sub_labels = gmm.fit_predict(sub_reduced)
                
            for sub_idx_in_cluster, real_idx in enumerate(indices):
                sub_lbl = sub_labels[sub_idx_in_cluster]
                suffix = f"_{sub_lbl}" if sub_lbl != -1 else "_0"
                topics_list[real_idx] = f"{t}{suffix}"
                
            logger.info(f"Topic {t} sub-clustering successfully completed.")
            
    # Convert topics back to unified array of strings
    topics = np.array([str(x) for x in topics_list], dtype=object)
    logger.info(f"Final resolved topic labels distribution: {dict(Counter(topics.tolist()))}")
    
    # Compute coherence
    coherence_scores = compute_cluster_coherence(embeddings, topics)
    
    # 4c — KeyBERT keyphrase candidate extraction
    logger.info("Initializing KeyBERT keyword extractor...")
    try:
        kw_model = KeyBERT()
    except Exception as ke:
        logger.error(f"Failed to load KeyBERT: {ke}")
        kw_model = None
        
    unique_topics = set(topics.tolist())
    topic_keyphrases = {}
    
    kb_top_n = getattr(settings, 'KEYBERT_TOP_N', 5)
    kb_ngram = getattr(settings, 'KEYBERT_NGRAM_RANGE', (2, 4))
    kb_candidates = getattr(settings, 'KEYBERT_NR_CANDIDATES', 20)
    
    cluster_observability_details = {}
    
    for t in unique_topics:
        if t == "-1":
            continue
            
        member_indices = [i for i, val in enumerate(topics) if val == t]
        member_texts = [texts[idx] for idx in member_indices]
        combined_text = " ".join(member_texts)
        
        coherence = 1.0
        keybert_mode = "None"
        
        if kw_model:
            try:
                cluster_embeddings = embeddings[member_indices]
                if len(cluster_embeddings) > 1:
                    pairwise_sims = cosine_similarity(cluster_embeddings)
                    np.fill_diagonal(pairwise_sims, 0)
                    coherence = float(pairwise_sims.mean())
                else:
                    coherence = 1.0
                
                coherence_threshold = getattr(settings, "KEYBERT_HIGH_COHERENCE_THRESHOLD", 0.60)
                
                if coherence >= coherence_threshold:
                    keybert_mode = "MMR"
                    kws = kw_model.extract_keywords(
                        combined_text,
                        keyphrase_ngram_range=kb_ngram,
                        stop_words='english',
                        use_mmr=True, diversity=0.3,
                        nr_candidates=kb_candidates,
                        top_n=kb_top_n
                    )
                else:
                    keybert_mode = "MaxSum"
                    kws = kw_model.extract_keywords(
                        combined_text,
                        keyphrase_ngram_range=kb_ngram,
                        stop_words='english',
                        use_maxsum=True,
                        nr_candidates=kb_candidates,
                        top_n=kb_top_n
                    )
                topic_keyphrases[t] = [k[0] for k in kws]
            except Exception as e:
                logger.warning(f"KeyBERT extraction failed for topic {t}: {e}")
                topic_keyphrases[t] = ["grounded concept"]
        else:
            topic_keyphrases[t] = ["grounded concept"]
            
        cluster_observability_details[str(t)] = {
            "coherence": round(coherence, 4),
            "keybert_mode": keybert_mode
        }
            
    # Initialize GroqLLM for cluster labeling
    try:
        llm = GroqLLM()
    except Exception as e:
        error_msg = f"Failed to initialize GroqLLM: {e}"
        logger.error(error_msg)
        state["errors"].append(error_msg)
        return state
        
    # Group chunks by resolved topic
    chunk_groups = {}
    for idx, c in enumerate(aligned_chunks):
        t = topics[idx]
        if t not in chunk_groups:
            chunk_groups[t] = []
        chunk_groups[t].append((idx, c))
        
    supabase = get_client()
    clusters_saved = []
    all_codes_saved = []
    
    coherence_warning_threshold = getattr(settings, "CLUSTER_COHERENCE_WARNING_THRESHOLD", 0.45)
    llm_calls_made = 0
    
    # 4d — LLM Call per Cluster
    for t, group in chunk_groups.items():
        if t == "-1":
            # Process noise chunks
            logger.info(f"Flagging {len(group)} chunks as noise (-1). No cluster LLM call needed.")
            for _, c in group:
                try:
                    # Insert minimal noise code entry
                    db_resp = supabase.table("codes").insert({
                        "passage_id": c["passage_id"],
                        "paper_id": c["paper_id"],
                        "code": "noise",
                        "verbatim_quote": c["text"][:150],
                        "reasoning": "Classified as outlier noise by HDBSCAN.",
                        "confidence": 0.0,
                        "in_vivo": False,
                        "cluster_id": None,
                        "coding_method": "bertopic_keybert",
                        "groundedness_status": "rejected",
                        "flagged_for_review": True,
                        "run_id": run_id
                    }).execute()
                    if db_resp.data:
                        all_codes_saved.append(db_resp.data[0])
                except Exception as ex:
                    logger.warning(f"Failed to record noise code: {ex}")
            continue
            
        # Get member indices and calculate centroid
        member_idxs = [item[0] for item in group]
        member_embs = embeddings[member_idxs]
        
        centroid = member_embs.mean(axis=0)
        centroid_norm = centroid / (np.linalg.norm(centroid) + 1e-9)
        member_norms = member_embs / (np.linalg.norm(member_embs, axis=1, keepdims=True) + 1e-9)
        similarities = np.dot(member_norms, centroid_norm)
        
        # Sort and get 3-5 closest passages
        top_sorted_sub_idxs = np.argsort(similarities)[::-1][:5]
        repr_idxs = [member_idxs[i] for i in top_sorted_sub_idxs]
        repr_chunks = [texts[idx] for idx in repr_idxs]
        
        # Candidate keywords and prompt rendering
        keyphrases = topic_keyphrases.get(t, ["grounded concept"])
        top_words = keyphrases[:3]  # Use top keyphrases as proxy for words if c-TF-IDF is fully local
        
        formatted_passages = "\n\n".join([f"Passage {i+1}:\n{txt}" for i, txt in enumerate(repr_chunks)])
        
        system_prompt = "You are an expert qualitative researcher doing computational grounded theory (CGT) coding."
        user_prompt = BERTOPIC_CODING_PROMPT.format(
            query=query,
            top_words=", ".join(top_words),
            keyphrases=", ".join(keyphrases),
            passages=formatted_passages
        )
        
        logger.info(f"Invoking LLM for cluster coding on Topic '{t}' ({len(group)} member chunks)...")
        start_llm = time.time()
        res_text = None
        
        try:
            res_text = llm.call_with_retry(prompt=user_prompt, system_prompt=system_prompt)
            llm_calls_made += 1
        except Exception as le:
            logger.error(f"LLM call failed for topic {t}: {le}")
            
        latency_ms = int((time.time() - start_llm) * 1000)
        
        parsed = None
        if res_text:
            parsed = parse_bertopic_coding_response(res_text)
            
            # Log ISR call
            in_tokens = len(user_prompt + system_prompt) // 4
            out_tokens = len(res_text) // 4
            log_llm_call(
                run_id=run_id,
                stage="bertopic_coding",
                purpose=f"cluster level open coding synthesis for topic {t}",
                model=llm.primary_model,
                input_tokens=in_tokens,
                output_tokens=out_tokens,
                latency_ms=latency_ms,
                reasoning_role="grounded_theory_specialist"
            )
            
        # Fallback on LLM failure
        if not parsed:
            logger.warning(f"LLM parsing failed for topic {t}. Falling back to default values.")
            fallback_label = keyphrases[0] if keyphrases else "conceptual theme"
            parsed = {
                "code": fallback_label,
                "verbatim_quote": repr_chunks[0][:150] if repr_chunks else "grounded text",
                "reasoning": "Fallback theme generated due to parse failure.",
                "confidence": 0.40,
                "in_vivo": False,
                "memo": {
                    "cluster_label": f"Category {t}",
                    "purpose": "Automatic cluster synthesis.",
                    "key_themes": [fallback_label],
                    "representative_code": fallback_label,
                    "methodology_note": "Failed to invoke structured LLM analysis.",
                    "boundary_note": "Unconstrained.",
                    "coherence_note": "Semantic alignment unmeasured.",
                    "phase_in_gt": "open coding"
                }
            }
            
        # 1. Insert Cluster Row
        coherence = coherence_scores.get(t, 1.0)
        memo = parsed["memo"]
        
        is_sub = "_" in t
        cluster_index_int = int(t.split("_")[0])
        
        cluster_record = {
            "cluster_index": cluster_index_int,
            "cluster_label": memo["cluster_label"],
            "coherence_score": coherence,
            "member_count": len(group),
            "member_code_ids": None, # Will populate below
            "representative_code": parsed["code"],
            "key_themes": memo["key_themes"],
            "memo": memo,
            "is_noise": False,
            "flagged_for_review": coherence < coherence_warning_threshold,
            "run_id": run_id,
            "bertopic_top_words": top_words
        }
        
        cluster_id = None
        try:
            db_cluster = supabase.table("clusters").insert(cluster_record).execute()
            if db_cluster.data:
                cluster_id = db_cluster.data[0]["id"]
                cluster_record["id"] = cluster_id
                clusters_saved.append(cluster_record)
        except Exception as ce:
            logger.error(f"Failed to insert cluster record for topic {t}: {ce}")
            
        # 2. Insert Code Row for each chunk in the cluster
        topic_code_ids = []
        for _, ch in group:
            chunk_text_str = ch["text"]
            
            # Ground the verbatim quote: if chunk_text_str contains LLM's quote, keep it.
            # Otherwise, use the chunk's own text (up to 300 chars) to guarantee Gate 2 (non-empty verbatim_quote)
            verbatim = parsed["verbatim_quote"]
            if verbatim.lower() not in chunk_text_str.lower():
                verbatim = chunk_text_str[:250] + "..." if len(chunk_text_str) > 250 else chunk_text_str
                
            code_record = {
                "passage_id": ch["passage_id"],
                "paper_id": ch["paper_id"],
                "code": parsed["code"],
                "verbatim_quote": verbatim,
                "reasoning": parsed["reasoning"],
                "confidence": parsed["confidence"],
                "in_vivo": parsed["in_vivo"],
                "cluster_id": cluster_id,
                "coding_method": "bertopic_keybert",
                "candidate_codes": keyphrases,
                "groundedness_status": "pending",
                "flagged_for_review": False,
                "run_id": run_id,
                "groundedness_version": "v2"
            }
            
            try:
                db_code = supabase.table("codes").insert(code_record).execute()
                if db_code.data:
                    code_id = db_code.data[0]["id"]
                    topic_code_ids.append(code_id)
                    all_codes_saved.append(db_code.data[0])
            except Exception as coe:
                logger.error(f"Failed to insert code record for chunk {ch['passage_id']}: {coe}")
                
        # 3. Update Cluster's member_code_ids circular reference
        if cluster_id and topic_code_ids:
            try:
                supabase.table("clusters").update({
                    "member_code_ids": topic_code_ids
                }).eq("id", cluster_id).execute()
            except Exception as ue:
                logger.warning(f"Failed to update cluster member IDs reference: {ue}")
                
    # Update state variables
    state["bertopic_clusters"] = clusters_saved
    state["codes"] = all_codes_saved
    state["coding_complete"] = True
    
    # Calculate noise metrics
    noise_count = sum(1 for c in all_codes_saved if c["code"] == "noise")
    noise_rate = noise_count / len(all_codes_saved) if all_codes_saved else 0.0
    
    elapsed_s = time.time() - start_time
    metrics = {
        "n_topics": len(unique_topics - {"-1"}),
        "noise_chunks": noise_count,
        "noise_rate": f"{noise_rate * 100:.1f}%",
        "LLM_calls_used": llm_calls_made,
        "cluster_keybert_modes": str(cluster_observability_details),
        "elapsed_s": f"{elapsed_s:.2f}s"
    }
    
    stage_complete("Stage 4 — BERTopic Coding Agent", metrics, run_id, elapsed_s)
    
    return state
