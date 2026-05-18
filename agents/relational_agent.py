"""
RelationalAgent: Constructs the Neo4j AuraDB Knowledge Graph nodes and LLM-labelled relation edges from clusters.
"""

import os
import json
import numpy as np
from typing import List, Dict, Tuple, Optional
from sklearn.metrics.pairwise import cosine_similarity

from config import settings
from db.supabase_client import get_client
from db.neo4j_client import Neo4jClient
from utils.logging_utils import get_logger
from graph.state import PipelineState
from models.llm import GroqLLM
from prompts.relational_prompts import RELATIONAL_SYSTEM_PROMPT, RELATIONAL_USER_PROMPT, parse_relational_response

logger = get_logger("relational_agent")

def find_edge_candidates(
    clusters: List[Dict], 
    embeddings: np.ndarray, 
    labels: np.ndarray
) -> List[Tuple[int, int]]:
    """
    Identifies candidate edge pairs between clusters based on:
    1. Cross-cluster cosine similarity above a threshold.
    2. Shared paper count >= minimum.
    
    Returns a list of unique indices tuples (idx_a, idx_b) representing candidate cluster pairs.
    """
    n_clusters = len(clusters)
    if n_clusters < 2:
        return []

    logger.info(f"Finding edge candidates among {n_clusters} clusters...")
    
    threshold = getattr(settings, "KG_EDGE_CROSS_SIMILARITY_THRESHOLD", 0.35)
    min_shared_papers = getattr(settings, "KG_SHARED_PAPER_EDGE_MIN", 2)
    
    # Map cluster database ID to its index in the clusters list
    cluster_id_to_idx = {c["id"]: idx for idx, c in enumerate(clusters) if "id" in c}
    
    # Group code embeddings by cluster label (cluster ID)
    cluster_embs = {c["id"]: [] for c in clusters if "id" in c}
    for idx, lbl in enumerate(labels):
        if lbl in cluster_embs:
            cluster_embs[lbl].append(embeddings[idx])
            
    # Retrieve all codes to identify their papers
    supabase = get_client()
    try:
        codes_resp = supabase.table("codes").select("id, paper_id, cluster_id").eq("groundedness_status", "verified").execute()
        codes_data = codes_resp.data
    except Exception as e:
        logger.error(f"Failed to fetch codes for shared paper calculation: {str(e)}")
        codes_data = []
        
    cluster_papers = {c["id"]: set() for c in clusters if "id" in c}
    for code in codes_data:
        cid = code.get("cluster_id")
        pid = code.get("paper_id")
        if cid in cluster_papers and pid:
            cluster_papers[cid].add(pid)

    candidate_pairs = []
    
    for i in range(n_clusters):
        id_a = clusters[i].get("id")
        if not id_a:
            continue
            
        for j in range(i + 1, n_clusters):
            id_b = clusters[j].get("id")
            if not id_b:
                continue
                
            # Criterion 1: Cross-cluster mean cosine similarity
            embs_a = cluster_embs.get(id_a, [])
            embs_b = cluster_embs.get(id_b, [])
            
            mean_sim = 0.0
            if len(embs_a) > 0 and len(embs_b) > 0:
                sims = cosine_similarity(embs_a, embs_b)
                mean_sim = float(sims.mean())
                
            # Criterion 2: Shared paper count
            papers_a = cluster_papers.get(id_a, set())
            papers_b = cluster_papers.get(id_b, set())
            shared_papers = papers_a.intersection(papers_b)
            shared_count = len(shared_papers)
            
            logger.info(
                f"Cluster pair ('{clusters[i]['cluster_label']}', '{clusters[j]['cluster_label']}'): "
                f"Similarity={mean_sim:.4f} (Threshold={threshold}), Shared Papers={shared_count} (Min={min_shared_papers})"
            )
            
            if mean_sim >= threshold or shared_count >= min_shared_papers:
                candidate_pairs.append((i, j, mean_sim))

    # Cap at 50 candidate pairs, sorted by similarity descending
    candidate_pairs = sorted(candidate_pairs, key=lambda x: x[2], reverse=True)
    if len(candidate_pairs) > 50:
        logger.warning(f"Found {len(candidate_pairs)} edge candidates. Capping to top 50 by similarity.")
        candidate_pairs = candidate_pairs[:50]
        
    return [(c[0], c[1]) for c in candidate_pairs]

def label_edge(cluster_a: Dict, cluster_b: Dict, query: str) -> Dict:
    """
    Calls the LLM to identify the relationship between two clusters.
    """
    logger.info(f"Labelling relationship between '{cluster_a['cluster_label']}' and '{cluster_b['cluster_label']}'...")
    
    try:
        llm = GroqLLM()
        user_prompt = RELATIONAL_USER_PROMPT.format(
            query=query,
            cluster_a_label=cluster_a.get("cluster_label", "Unknown"),
            cluster_a_themes=cluster_a.get("key_themes", []),
            cluster_a_rep_code=cluster_a.get("representative_code", "None"),
            cluster_b_label=cluster_b.get("cluster_label", "Unknown"),
            cluster_b_themes=cluster_b.get("key_themes", []),
            cluster_b_rep_code=cluster_b.get("representative_code", "None")
        )
        
        response_text = llm.call_with_retry(prompt=user_prompt, system_prompt=RELATIONAL_SYSTEM_PROMPT)
        parsed = parse_relational_response(response_text)
        if parsed:
            return parsed
    except Exception as e:
        logger.error(f"Error during edge labelling LLM invocation: {str(e)}")
        
    # Default/fallback relationship if LLM invocation fails
    return {
        "relation": "is_parallel_to",
        "confidence": 0.5,
        "direction": "bidirectional"
    }

def relational_agent(state: PipelineState) -> PipelineState:
    """
    RelationalAgent execution node.
    Constructs the Neo4j Knowledge Graph by MERGING nodes and labelling relationship edges.
    Fails gracefully by exporting graph to local JSON if Neo4j is offline.
    """
    logger.info("========================================")
    logger.info("STARTING RELATIONAL AGENT MODULE (PHASE 6)")
    logger.info("========================================")
    
    state["current_stage"] = "relational"
    run_id = state.get("run_id", "test_run")
    query = state.get("query", "qualitative analysis")
    
    clusters = state.get("clusters", [])
    if not clusters:
        logger.warning("No clusters found in state. Skipping RelationalAgent.")
        state["kg_nodes"] = []
        state["kg_edges"] = []
        state["relational_complete"] = True
        return state
        
    # 1. Fetch verified codes and their embeddings to construct vectors for candidacy check
    supabase = get_client()
    try:
        codes_resp = supabase.table("codes").select("id, passage_id, cluster_id").eq("run_id", run_id).eq("groundedness_status", "verified").execute()
        verified_codes = codes_resp.data
    except Exception as e:
        error_msg = f"Failed to retrieve verified codes: {str(e)}"
        logger.error(error_msg)
        state["errors"].append(error_msg)
        state["kg_nodes"] = []
        state["kg_edges"] = []
        state["relational_complete"] = True
        return state

    if not verified_codes:
        logger.warning("No verified codes found. Skipping RelationalAgent.")
        state["kg_nodes"] = []
        state["kg_edges"] = []
        state["relational_complete"] = True
        return state

    # Fetch corresponding chunk embeddings
    passage_ids = list({c["passage_id"] for c in verified_codes if c.get("passage_id")})
    embeddings_map = {}
    if passage_ids:
        try:
            chunks_resp = supabase.table("chunks").select("passage_id, embedding").in_("passage_id", passage_ids).execute()
            for ch in chunks_resp.data:
                emb = ch.get("embedding")
                if emb:
                    if isinstance(emb, str):
                        emb = [float(x) for x in emb.strip("[]").split(",")]
                    embeddings_map[ch["passage_id"]] = emb
        except Exception as e:
            logger.error(f"Failed to fetch chunk embeddings: {str(e)}")

    aligned_embeddings = []
    aligned_labels = []
    
    for c in verified_codes:
        pid = c.get("passage_id")
        emb = embeddings_map.get(pid)
        cid = c.get("cluster_id")
        if emb and cid:
            aligned_embeddings.append(emb)
            aligned_labels.append(cid)

    if not aligned_embeddings:
        logger.error("No valid embeddings could be aligned with cluster assignments. Skipping edge creation.")
        state["errors"].append("RelationalAgent skipped: no aligned embeddings found.")
        state["kg_nodes"] = [c["id"] for c in clusters if "id" in c]
        state["kg_edges"] = []
        state["relational_complete"] = True
        return state
        
    embeddings = np.array(aligned_embeddings, dtype=float)
    labels = np.array(aligned_labels, dtype=object)

    # 2. Connect to Neo4j database
    neo4j_client = Neo4jClient()
    connected = neo4j_client.connect()
    
    # 3. Node Creation using MERGE
    kg_nodes = []
    for cluster in clusters:
        cid = cluster.get("id")
        if not cid:
            logger.warning(f"Cluster index '{cluster.get('cluster_index')}' is missing database ID. Generating node fallback.")
            cid = f"fallback_{cluster.get('cluster_index')}"
            cluster["id"] = cid
            
        kg_nodes.append(cid)
        
        # Scalar properties merge
        cypher_node = """
        MERGE (c:Cluster {cluster_id: $cluster_id, run_id: $run_id})
        SET c.cluster_index = $cluster_index,
            c.cluster_label = $cluster_label,
            c.coherence_score = $coherence_score,
            c.member_count = $member_count,
            c.representative_code = $representative_code,
            c.is_noise = $is_noise,
            c.flagged_for_review = $flagged_for_review,
            c.key_themes = $key_themes
        """
        params_node = {
            "cluster_id": cid,
            "run_id": run_id,
            "cluster_index": cluster.get("cluster_index"),
            "cluster_label": cluster.get("cluster_label"),
            "coherence_score": cluster.get("coherence_score"),
            "member_count": cluster.get("member_count"),
            "representative_code": cluster.get("representative_code"),
            "is_noise": cluster.get("is_noise", False),
            "flagged_for_review": cluster.get("flagged_for_review", False),
            "key_themes": cluster.get("key_themes", [])
        }
        
        try:
            neo4j_client.run_query(cypher_node, params_node, run_id=run_id)
        except Exception as e:
            logger.error(f"Failed to MERGE cluster node '{cluster.get('cluster_label')}': {str(e)}")

    # 4. Edge Candidacy & Labelling
    candidate_indices = find_edge_candidates(clusters, embeddings, labels)
    
    kg_edges = []
    for idx_a, idx_b in candidate_indices:
        cluster_a = clusters[idx_a]
        cluster_b = clusters[idx_b]
        
        edge_info = label_edge(cluster_a, cluster_b, query)
        
        edge_dict = {
            "source": cluster_a["id"],
            "target": cluster_b["id"],
            "relation": edge_info["relation"],
            "confidence": edge_info["confidence"],
            "direction": edge_info["direction"]
        }
        kg_edges.append(edge_dict)
        
        # Format relationship type cleanly for Neo4j naming rules
        rel_type = edge_info.get("relation", "is_parallel_to").strip().upper().replace(" ", "_")
        if not rel_type or not rel_type.replace("_", "").isalnum():
            # Fallback if the relation contains non-alphanumeric characters
            rel_type = "RELATED_TO"
            
        direction = edge_info.get("direction", "A_to_B")
        confidence = edge_info.get("confidence", 0.5)
        
        # Cypher merge relationship based on directionality
        if direction == "A_to_B":
            cypher_edge = f"""
            MATCH (a:Cluster {{cluster_id: $source, run_id: $run_id}})
            MATCH (b:Cluster {{cluster_id: $target, run_id: $run_id}})
            MERGE (a)-[r:{rel_type}]->(b)
            SET r.confidence = $confidence, r.run_id = $run_id
            """
        elif direction == "B_to_A":
            cypher_edge = f"""
            MATCH (a:Cluster {{cluster_id: $source, run_id: $run_id}})
            MATCH (b:Cluster {{cluster_id: $target, run_id: $run_id}})
            MERGE (b)-[r:{rel_type}]->(a)
            SET r.confidence = $confidence, r.run_id = $run_id
            """
        else:  # bidirectional or parallel
            cypher_edge = f"""
            MATCH (a:Cluster {{cluster_id: $source, run_id: $run_id}})
            MATCH (b:Cluster {{cluster_id: $target, run_id: $run_id}})
            MERGE (a)-[r1:{rel_type}]->(b)
            MERGE (b)-[r2:{rel_type}]->(a)
            SET r1.confidence = $confidence, r1.run_id = $run_id,
                r2.confidence = $confidence, r2.run_id = $run_id
            """
            
        params_edge = {
            "source": cluster_a["id"],
            "target": cluster_b["id"],
            "run_id": run_id,
            "confidence": confidence
        }
        
        try:
            neo4j_client.run_query(cypher_edge, params_edge, run_id=run_id)
        except Exception as e:
            logger.error(f"Failed to MERGE edge '{rel_type}' between '{cluster_a['cluster_label']}' and '{cluster_b['cluster_label']}': {str(e)}")

    # 5. Fallback Export: if Neo4j database was offline, serialize full graph spec to data/exports/
    if not neo4j_client.available:
        export_dir = getattr(settings, 'EXPORT_DIR', 'data/exports')
        os.makedirs(export_dir, exist_ok=True)
        graph_spec_path = os.path.join(export_dir, f"neo4j_graph_{run_id}.json")
        
        graph_spec = {
            "nodes": [
                {
                    "cluster_id": c["id"],
                    "cluster_label": c["cluster_label"],
                    "coherence_score": c["coherence_score"],
                    "member_count": c["member_count"],
                    "representative_code": c["representative_code"],
                    "key_themes": c["key_themes"]
                }
                for c in clusters
            ],
            "edges": kg_edges
        }
        
        try:
            with open(graph_spec_path, "w", encoding="utf-8") as f:
                json.dump(graph_spec, f, indent=2, ensure_ascii=False)
            logger.info(f"Neo4j unavailable — full graph spec successfully exported to file: {graph_spec_path}")
        except Exception as ex:
            logger.error(f"Failed to write full graph spec to {graph_spec_path}: {str(ex)}")

    neo4j_client.close()
    
    # 6. Update shared state
    state["kg_nodes"] = kg_nodes
    state["kg_edges"] = kg_edges
    state["relational_complete"] = True
    
    logger.info(f"RelationalAgent complete. Generated {len(kg_nodes)} nodes and {len(kg_edges)} conceptual relationship edges.")
    return state
