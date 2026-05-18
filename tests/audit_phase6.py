"""
Phase 6 Audit: Relational Agent & Knowledge Graph Gate Verification.
Runs RelationalAgent, executes the 4 audit gates, generates visual assets, and writes JSON report.
"""

import os
import json
from datetime import datetime
from db.supabase_client import get_client
from db.neo4j_client import Neo4jClient
from utils.logging_utils import get_logger
from graph.state import PipelineState
from agents.relational_agent import relational_agent
from tests.test_relational import run_relational_inspection
from config import settings

logger = get_logger("audit_phase6")

def run_audit_phase6():
    logger.info("========================================")
    logger.info("STARTING PHASE 6 AUDIT GATES")
    logger.info("========================================")

    run_id = "audit_run_phase2"
    query = "grounded theory qualitative coding"
    
    # 1. Clean previous Neo4j nodes/edges and local files to ensure clean and correct audit run
    logger.info(f"Cleaning previous Knowledge Graph nodes for run_id: '{run_id}'...")
    neo4j_client = Neo4jClient()
    if neo4j_client.connect():
        try:
            neo4j_client.run_query("MATCH (c:Cluster {run_id: $run_id}) DETACH DELETE c", {"run_id": run_id})
            logger.info("Successfully cleaned previous Neo4j database records.")
        except Exception as e:
            logger.warning(f"Could not clean live Neo4j database nodes: {str(e)}")
        finally:
            neo4j_client.close()
            
    # Clean offline files
    export_dir = getattr(settings, 'EXPORT_DIR', 'data/exports')
    spec_path = os.path.join(export_dir, f"neo4j_graph_{run_id}.json")
    csv_path = os.path.join(export_dir, f"relational_edges_{run_id}.csv")
    png_path = os.path.join(export_dir, f"knowledge_graph_visual_{run_id}.png")
    
    for path in [spec_path, csv_path, png_path]:
        if os.path.exists(path):
            try:
                os.remove(path)
                logger.info(f"Removed old asset file: {path}")
            except Exception as e:
                logger.warning(f"Could not remove old asset file {path}: {str(e)}")

    # 2. Retrieve clusters and codes from Supabase to populate input state
    supabase = get_client()
    try:
        clusters_resp = supabase.table("clusters").select("*").eq("run_id", run_id).execute()
        clusters = clusters_resp.data
    except Exception as e:
        logger.error(f"[FAIL] Could not query Supabase clusters: {str(e)}")
        return False
        
    logger.info(f"Retrieved {len(clusters)} categories from Supabase to map.")

    # 3. Setup PipelineState
    state: PipelineState = {
        "query": query,
        "query_tag": "grounded_theory",
        "papers": [],
        "paper_ids": [],
        "chunks_embedded": True,
        "chunk_count": 53,
        "codes": [],
        "coding_complete": True,
        "verified_codes": [],
        "rejected_codes": [],
        "groundedness_complete": True,
        "clusters": clusters,
        "noise_codes": [],
        "clustering_complete": True,
        "kg_nodes": [],
        "kg_edges": [],
        "relational_complete": False,
        "human_review_queue": [],
        "current_stage": "clustering",
        "errors": [],
        "run_id": run_id
    }

    # 4. Run RelationalAgent Node
    logger.info("Executing RelationalAgent node...")
    state = relational_agent(state)

    if not state.get("relational_complete"):
        logger.error("[FAIL] RelationalAgent failed to run or complete.")
        return False

    passed_checks = 0
    total_checks = 4
    audit_results = {}

    kg_nodes = state.get("kg_nodes", [])
    kg_edges = state.get("kg_edges", [])

    # Check if Neo4j client is available for live validation
    neo4j_client = Neo4jClient()
    neo4j_client.connect()
    
    # --- Check 1: Neo4j has matching nodes or offline spec exists ---
    logger.info("--- Check 1: Node Verification (Live Neo4j or Offline Spec) ---")
    node_ok = False
    if neo4j_client.available:
        try:
            results = neo4j_client.run_query("MATCH (c:Cluster {run_id: $run_id}) RETURN count(c) AS count", {"run_id": run_id})
            live_count = results[0]["count"] if results else 0
            if live_count > 0:
                logger.info(f"[PASS] Found {live_count} live Cluster nodes in Neo4j database.")
                node_ok = True
            else:
                logger.error("[FAIL] No nodes found in live Neo4j database for this run.")
        except Exception as e:
            logger.warning(f"Error querying live Neo4j nodes: {str(e)}")
            
    # Check offline fallback if live test failed or database was offline
    if not node_ok:
        if os.path.exists(spec_path):
            logger.info("[PASS] Confirmed offline fallback JSON graph spec exists at destination.")
            node_ok = True
        else:
            logger.error("[FAIL] No live Neo4j nodes AND no offline fallback JSON graph spec found.")
            
    audit_results["nodes_exist"] = node_ok
    if node_ok:
        passed_checks += 1

    # --- Check 2: Edge count > 0 ---
    logger.info("--- Check 2: Relational Edge Count Verification ---")
    if len(kg_edges) > 0:
        logger.info(f"[PASS] Knowledge Graph successfully generated {len(kg_edges)} relationship edges.")
        audit_results["edges_exist"] = True
        passed_checks += 1
    else:
        logger.error("[FAIL] Knowledge Graph contains 0 relationship edges. Check cross-similarity thresholds.")
        audit_results["edges_exist"] = False

    # --- Check 3: Edges have relation and confidence fields ---
    logger.info("--- Check 3: Edge Attribute Schema Validation ---")
    schema_ok = True
    if not kg_edges:
        schema_ok = False
    else:
        for edge in kg_edges:
            if "relation" not in edge or "confidence" not in edge:
                logger.error(f"[FAIL] Malformed edge metadata missing required fields: {edge}")
                schema_ok = False
                break
                
    if schema_ok:
        logger.info("[PASS] Verified all relationship edges contain correct 'relation' and 'confidence' schema fields.")
        audit_results["edge_schema_valid"] = True
        passed_checks += 1
    else:
        audit_results["edge_schema_valid"] = False

    # --- Check 4: No self-loops ---
    logger.info("--- Check 4: Self-Loop Containment Check ---")
    self_loops = False
    for edge in kg_edges:
        if edge.get("source") == edge.get("target"):
            logger.error(f"[FAIL] Found invalid self-loop on node: {edge.get('source')}")
            self_loops = True
            break
            
    if not self_loops:
        logger.info("[PASS] Confirmed Knowledge Graph contains no invalid self-loops (source != target).")
        audit_results["no_self_loops"] = True
        passed_checks += 1
    else:
        audit_results["no_self_loops"] = False

    # Close live client session
    neo4j_client.close()

    # --- Generate Inspection Visual Assets ---
    logger.info("--- Asset Generation: Running Relational Visualizations ---")
    inspect_ok = run_relational_inspection(run_id)
    
    # 5. Export audit results to JSON
    audit_report = {
        "timestamp": datetime.now().isoformat(),
        "passed_checks": passed_checks,
        "total_checks": total_checks,
        "success": passed_checks >= 3,  # Gate check: 3/4 must pass
        "checks": audit_results,
        "details": {
            "node_count": len(kg_nodes),
            "edge_count": len(kg_edges),
            "visuals_generated": inspect_ok,
            "neo4j_available": neo4j_client.available
        }
    }

    report_path = os.path.join(export_dir, "audit_phase6.json")
    try:
        with open(report_path, "w", encoding="utf-8") as f:
            json.dump(audit_report, f, indent=2)
        logger.info(f"Saved Phase 6 audit report to: {report_path}")
    except Exception as ex:
        logger.error(f"Failed to save audit report: {str(ex)}")

    logger.info("========================================")
    logger.info(f"Phase 6 Audit: {passed_checks}/{total_checks} checks passed.")
    logger.info("========================================")
    
    return passed_checks >= 3

if __name__ == "__main__":
    success = run_audit_phase6()
    import sys
    sys.exit(0 if success else 1)
