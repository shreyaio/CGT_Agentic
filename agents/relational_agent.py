"""
RelationalAgent: Constructs the Neo4j AuraDB Knowledge Graph nodes and LLM-labelled relation edges from clusters.
Supports Stage 7 relational mapping with epistemic tension features in V2.
"""

import os
import json
import time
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
from utils.observability import stage_complete

logger = get_logger("relational_agent")

def find_edge_candidates(
    clusters: List[Dict], 
    embeddings: np.ndarray, 
    labels: np.ndarray
) -> List[Tuple[int, int]]:
    """
    Identifies candidate edge pairs between clusters based on cross-cluster cosine similarity.
    """
    n_clusters = len(clusters)
    if n_clusters < 2:
        return []

    logger.info(f"Finding edge candidates among {n_clusters} clusters...")
    threshold = getattr(settings, "KG_EDGE_CROSS_SIMILARITY_THRESHOLD", 0.35)
    min_shared_papers = getattr(settings, "KG_SHARED_PAPER_EDGE_MIN", 2)
    
    cluster_embs = {c["id"]: [] for c in clusters if "id" in c}
    for idx, lbl in enumerate(labels):
        if lbl in cluster_embs:
            cluster_embs[lbl].append(embeddings[idx])
            
    supabase = get_client()
    try:
        codes_resp = supabase.table("codes").select("id, paper_id, cluster_id").eq("groundedness_status", "verified").execute()
        codes_data = codes_resp.data or []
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
                
            embs_a = cluster_embs.get(id_a, [])
            embs_b = cluster_embs.get(id_b, [])
            
            mean_sim = 0.0
            if len(embs_a) > 0 and len(embs_b) > 0:
                sims = cosine_similarity(embs_a, embs_b)
                mean_sim = float(sims.mean())
                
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

    candidate_pairs = sorted(candidate_pairs, key=lambda x: x[2], reverse=True)
    if len(candidate_pairs) > 50:
        candidate_pairs = candidate_pairs[:50]
        
    return [(c[0], c[1]) for c in candidate_pairs]

def label_edge(cluster_a: Dict, cluster_b: Dict, query: str, is_tension_edge: bool = False) -> Dict:
    """
    Calls the LLM to identify the relationship between two clusters, considering qualitative tensions.
    """
    logger.info(f"Labelling relationship between '{cluster_a['cluster_label']}' and '{cluster_b['cluster_label']}'...")
    
    tension_note = ""
    if is_tension_edge:
        tension_note = "NOTE: Both clusters contain contested or contradicted codes. The edge between them may represent a methodological tension or unresolved debate."
        
    try:
        from config.settings import KG_RELATION_TYPES
        relation_types_str = "\n".join(f"- {r}" for r in KG_RELATION_TYPES)
        system_prompt = RELATIONAL_SYSTEM_PROMPT.format(relation_types=relation_types_str)
        
        llm = GroqLLM()
        user_prompt = RELATIONAL_USER_PROMPT.format(
            query=query,
            cluster_a_label=cluster_a.get("cluster_label", "Unknown"),
            cluster_a_themes=cluster_a.get("key_themes", []),
            cluster_a_rep_code=cluster_a.get("representative_code", "None"),
            cluster_b_label=cluster_b.get("cluster_label", "Unknown"),
            cluster_b_themes=cluster_b.get("key_themes", []),
            cluster_b_rep_code=cluster_b.get("representative_code", "None"),
            tension_note=tension_note
        )
        
        response_text = llm.call_with_retry(prompt=user_prompt, system_prompt=system_prompt)
        parsed = parse_relational_response(response_text)
        if parsed:
            relationship = parsed.get("relationship", "EXTENDS")
            if relationship not in KG_RELATION_TYPES:
                logger.warning(f"LLM returned out-of-taxonomy relationship '{relationship}' — defaulting to EXTENDS")
                relationship = "EXTENDS"
                
            return {
                "relation": relationship,
                "confidence": float(parsed.get("strength", 0.5)),
                "direction": parsed.get("direction", "A_to_B"),
                "relation_note": parsed.get("relation_note", ""),
                "tension_note": parsed.get("tension_note", "")
            }
    except Exception as e:
        logger.error(f"Error during edge labelling LLM invocation: {str(e)}")
        
    return {
        "relation": "EXTENDS",
        "confidence": 0.5,
        "direction": "bidirectional"
    }

def relational_agent(state: PipelineState) -> PipelineState:
    """
    RelationalAgent execution node.
    Constructs the Neo4j Knowledge Graph by MERGING nodes and labelling relationship edges.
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
        
    start_time = time.time()
    
    # 1. Fetch verified codes and embeddings
    supabase = get_client()
    try:
        codes_resp = supabase.table("codes").select("id, passage_id, cluster_id").eq("run_id", run_id).eq("groundedness_status", "verified").execute()
        verified_codes = codes_resp.data or []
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
        logger.error("No valid embeddings could be aligned with cluster assignments.")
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
            cid = f"fallback_{cluster.get('cluster_index')}"
            cluster["id"] = cid
            
        kg_nodes.append(cid)
        
        # Epistemic distribution as JSON string
        dist_json = json.dumps(cluster.get("epistemic_distribution") or {})
        is_tension = bool(cluster.get("is_tension_cluster", False))
        
        cypher_node = """
        MERGE (c:Cluster {cluster_id: $cluster_id, run_id: $run_id})
        SET c.cluster_index = $cluster_index,
            c.cluster_label = $cluster_label,
            c.coherence_score = $coherence_score,
            c.member_count = $member_count,
            c.representative_code = $representative_code,
            c.is_noise = $is_noise,
            c.flagged_for_review = $flagged_for_review,
            c.key_themes = $key_themes,
            c.epistemic_distribution = $epistemic_distribution,
            c.is_tension_cluster = $is_tension_cluster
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
            "key_themes": cluster.get("key_themes", []),
            "epistemic_distribution": dist_json,
            "is_tension_cluster": is_tension
        }
        
        try:
            neo4j_client.run_query(cypher_node, params_node, run_id=run_id)
        except Exception as e:
            logger.error(f"Failed to MERGE cluster node '{cluster.get('cluster_label')}': {str(e)}")

    # 4. Edge Candidacy & Labelling
    candidate_indices = find_edge_candidates(clusters, embeddings, labels)
    
    kg_edges = []
    tension_edges_count = 0
    
    for idx_a, idx_b in candidate_indices:
        cluster_a = clusters[idx_a]
        cluster_b = clusters[idx_b]
        
        # Tension edge condition
        is_tension_edge = bool(cluster_a.get("is_tension_cluster") and cluster_b.get("is_tension_cluster"))
        if is_tension_edge:
            tension_edges_count += 1
            
        edge_info = label_edge(cluster_a, cluster_b, query, is_tension_edge)
        
        edge_dict = {
            "source": cluster_a["id"],
            "target": cluster_b["id"],
            "relation": edge_info["relation"],
            "confidence": edge_info["confidence"],
            "direction": edge_info["direction"],
            "is_tension_edge": is_tension_edge
        }
        kg_edges.append(edge_dict)
        
        rel_type = edge_info.get("relation", "is_parallel_to").strip().upper().replace(" ", "_")
        if not rel_type or not rel_type.replace("_", "").isalnum():
            rel_type = "RELATED_TO"
            
        direction = edge_info.get("direction", "A_to_B")
        confidence = edge_info.get("confidence", 0.5)
        
        if direction == "A_to_B":
            cypher_edge = f"""
            MATCH (a:Cluster {{cluster_id: $source, run_id: $run_id}})
            MATCH (b:Cluster {{cluster_id: $target, run_id: $run_id}})
            MERGE (a)-[r:{rel_type}]->(b)
            SET r.confidence = $confidence, r.run_id = $run_id, r.is_tension_edge = $is_tension_edge
            """
        elif direction == "B_to_A":
            cypher_edge = f"""
            MATCH (a:Cluster {{cluster_id: $source, run_id: $run_id}})
            MATCH (b:Cluster {{cluster_id: $target, run_id: $run_id}})
            MERGE (b)-[r:{rel_type}]->(a)
            SET r.confidence = $confidence, r.run_id = $run_id, r.is_tension_edge = $is_tension_edge
            """
        else:  # bidirectional or parallel
            cypher_edge = f"""
            MATCH (a:Cluster {{cluster_id: $source, run_id: $run_id}})
            MATCH (b:Cluster {{cluster_id: $target, run_id: $run_id}})
            MERGE (a)-[r1:{rel_type}]->(b)
            MERGE (b)-[r2:{rel_type}]->(a)
            SET r1.confidence = $confidence, r1.run_id = $run_id, r1.is_tension_edge = $is_tension_edge,
                r2.confidence = $confidence, r2.run_id = $run_id, r2.is_tension_edge = $is_tension_edge
            """
            
        params_edge = {
            "source": cluster_a["id"],
            "target": cluster_b["id"],
            "run_id": run_id,
            "confidence": confidence,
            "is_tension_edge": is_tension_edge
        }
        
        try:
            neo4j_client.run_query(cypher_edge, params_edge, run_id=run_id)
        except Exception as e:
            logger.error(f"Failed to MERGE edge '{rel_type}' between '{cluster_a['cluster_label']}' and '{cluster_b['cluster_label']}': {str(e)}")

    # 5. Fallback Export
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
                    "key_themes": c["key_themes"],
                    "epistemic_distribution": c.get("epistemic_distribution"),
                    "is_tension_cluster": c.get("is_tension_cluster", False)
                }
                for c in clusters
            ],
            "edges": kg_edges
        }
        
        try:
            with open(graph_spec_path, "w", encoding="utf-8") as f:
                json.dump(graph_spec, f, indent=2, ensure_ascii=False)
            logger.info(f"Neo4j unavailable — exported graph spec to file: {graph_spec_path}")
        except Exception as ex:
            logger.error(f"Failed to write graph spec: {str(ex)}")

    neo4j_client.close()
    
    state["kg_nodes"] = kg_nodes
    state["kg_edges"] = kg_edges
    state["relational_complete"] = True
    
    elapsed_s = time.time() - start_time
    
    stage_complete("Stage 7 — Relational Agent v2", {
        "nodes_created": len(kg_nodes),
        "edges_created": len(kg_edges),
        "tension_edges_created": tension_edges_count
    }, run_id, elapsed_s)
    
    logger.info(f"RelationalAgent complete. Generated {len(kg_nodes)} nodes and {len(kg_edges)} edges (including {tension_edges_count} tension edges).")
    return state
