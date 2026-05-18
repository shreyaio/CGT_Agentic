"""
Inspection and NetworkX graph visualization script for RelationalAgent knowledge graph.
"""

import os
import csv
import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import networkx as nx
from typing import Dict, List, Any

from db.supabase_client import get_client
from db.neo4j_client import Neo4jClient
from utils.logging_utils import get_logger
from config import settings

logger = get_logger("test_relational")

def run_relational_inspection(run_id: str = "audit_run_phase2") -> bool:
    """
    Orchestrates knowledge graph inspection.
    Retrieves nodes and edges, prints adjacency list, saves a CSV table, and exports PNG visualization.
    """
    logger.info(f"Starting Relational Agent inspection for run_id: '{run_id}'...")
    
    nodes = []
    edges = []
    
    # 1. Attempt to fetch from Neo4j first
    neo4j_client = Neo4jClient()
    if neo4j_client.connect():
        try:
            logger.info("Fetching graph data from live Neo4j instance...")
            
            # Fetch cluster nodes
            node_query = "MATCH (c:Cluster {run_id: $run_id}) RETURN c"
            node_results = neo4j_client.run_query(node_query, {"run_id": run_id})
            for record in node_results:
                node_data = record["c"]
                nodes.append({
                    "cluster_id": node_data["cluster_id"],
                    "cluster_label": node_data["cluster_label"],
                    "coherence_score": node_data.get("coherence_score", 1.0),
                    "member_count": node_data.get("member_count", 0),
                    "representative_code": node_data.get("representative_code", "None"),
                    "key_themes": node_data.get("key_themes", [])
                })
                
            # Fetch relationships
            edge_query = """
            MATCH (a:Cluster {run_id: $run_id})-[r]->(b:Cluster {run_id: $run_id})
            RETURN a.cluster_id AS source, b.cluster_id AS target, type(r) AS relation, r.confidence AS confidence
            """
            edge_results = neo4j_client.run_query(edge_query, {"run_id": run_id})
            
            # Avoid duplicating bidirectional relationships in edges list
            seen_edges = set()
            for record in edge_results:
                edge_key = (record["source"], record["target"], record["relation"])
                if edge_key not in seen_edges:
                    seen_edges.add(edge_key)
                    edges.append({
                        "source": record["source"],
                        "target": record["target"],
                        "relation": record["relation"],
                        "confidence": record.get("confidence", 0.5),
                        "direction": "A_to_B"  # Default assumption from the Cypher direction
                    })
                    
        except Exception as e:
            logger.error(f"Error fetching from Neo4j: {str(e)}")
        finally:
            neo4j_client.close()
            
    # 2. Fall back to reading local exported spec if Neo4j returned nothing or was offline
    if not nodes:
        logger.info("Neo4j database returned no nodes or was offline. Reading from exported graph spec...")
        export_dir = getattr(settings, 'EXPORT_DIR', 'data/exports')
        spec_path = os.path.join(export_dir, f"neo4j_graph_{run_id}.json")
        
        if os.path.exists(spec_path):
            try:
                with open(spec_path, "r", encoding="utf-8") as f:
                    spec_data = json.load(f)
                    nodes = spec_data.get("nodes", [])
                    edges = spec_data.get("edges", [])
            except Exception as e:
                logger.error(f"Failed to read exported JSON graph spec: {str(e)}")
                return False
        else:
            # Reconstruct from Supabase tables as third-level fallback
            logger.info("No offline graph spec found. Querying Supabase clusters to construct visualization...")
            supabase = get_client()
            try:
                clusters_resp = supabase.table("clusters").select("*").eq("run_id", run_id).execute()
                clusters = clusters_resp.data
                for c in clusters:
                    nodes.append({
                        "cluster_id": c["id"],
                        "cluster_label": c["cluster_label"],
                        "coherence_score": c["coherence_score"],
                        "member_count": c["member_count"],
                        "representative_code": c["representative_code"],
                        "key_themes": c["key_themes"]
                    })
            except Exception as e:
                logger.error(f"Supabase query failed: {str(e)}")
                return False

    if not nodes:
        logger.warning(f"No nodes found for run_id: '{run_id}'. Skipping RelationalAgent visualization.")
        return False

    logger.info(f"Graph loaded. Node count: {len(nodes)} | Edge count: {len(edges)}")

    # 3. Print Adjacency Table to Console
    print("\n" + "="*80)
    print(f"CGT Axial Coding Knowledge Graph Adjacency Table ({run_id})")
    print("="*80)
    print(f"{'Source Cluster':<25} -- {'Relationship Type':<18} --> {'Target Cluster':<25} (Conf)")
    print("-"*80)
    
    cluster_label_map = {n["cluster_id"]: n["cluster_label"] for n in nodes}
    
    for edge in edges:
        src_lbl = cluster_label_map.get(edge["source"], edge["source"])
        tgt_lbl = cluster_label_map.get(edge["target"], edge["target"])
        rel = edge["relation"]
        conf = edge["confidence"]
        print(f"{src_lbl[:24]:<25} -- {rel:<18} --> {tgt_lbl[:24]:<25} ({conf:.2f})")
    print("="*80 + "\n")

    # 4. Export Adjacency List to CSV
    export_dir = getattr(settings, 'EXPORT_DIR', 'data/exports')
    os.makedirs(export_dir, exist_ok=True)
    csv_path = os.path.join(export_dir, f"relational_edges_{run_id}.csv")
    
    try:
        with open(csv_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["source_id", "source_label", "relationship", "target_id", "target_label", "confidence"])
            for edge in edges:
                src_lbl = cluster_label_map.get(edge["source"], edge["source"])
                tgt_lbl = cluster_label_map.get(edge["target"], edge["target"])
                writer.writerow([
                    edge["source"],
                    src_lbl,
                    edge["relation"],
                    edge["target"],
                    tgt_lbl,
                    edge["confidence"]
                ])
        logger.info(f"Saved relational adjacency table CSV to: {csv_path}")
    except Exception as e:
        logger.error(f"Failed to export CSV adjacency table: {str(e)}")

    # 5. NetworkX + Matplotlib Graph Visualization
    png_path = os.path.join(export_dir, f"knowledge_graph_visual_{run_id}.png")
    
    try:
        plt.figure(figsize=(12, 10))
        G = nx.DiGraph()
        
        # Add nodes with weights
        for n in nodes:
            G.add_node(
                n["cluster_id"], 
                label=n["cluster_label"], 
                size=n.get("member_count", 5)
            )
            
        # Add edges
        for edge in edges:
            G.add_edge(
                edge["source"], 
                edge["target"], 
                relation=edge["relation"],
                weight=edge["confidence"]
            )
            
        # Layout algorithm
        pos = nx.spring_layout(G, k=1.5, seed=42)
        
        # Node sizing based on member count
        node_sizes = [500 + G.nodes[node]["size"] * 120 for node in G.nodes()]
        
        # Draw nodes
        nx.draw_networkx_nodes(
            G, 
            pos, 
            node_color="skyblue", 
            node_size=node_sizes,
            edgecolors="navy",
            linewidths=1.5,
            alpha=0.9
        )
        
        # Draw node labels using nice typography
        labels = {node: G.nodes[node]["label"] for node in G.nodes()}
        nx.draw_networkx_labels(
            G, 
            pos, 
            labels=labels, 
            font_size=10, 
            font_weight="bold"
        )
        
        # Separate high/low confidence edges
        high_conf_edges = []
        low_conf_edges = []
        
        for u, v, d in G.edges(data=True):
            if d.get("weight", 1.0) >= 0.5:
                high_conf_edges.append((u, v))
            else:
                low_conf_edges.append((u, v))
                
        # Draw high confidence edges
        nx.draw_networkx_edges(
            G, 
            pos, 
            edgelist=high_conf_edges, 
            edge_color="darkblue",
            width=2.0, 
            arrowsize=20,
            alpha=0.8
        )
        
        # Draw low confidence edges (dashed)
        nx.draw_networkx_edges(
            G, 
            pos, 
            edgelist=low_conf_edges, 
            edge_color="gray",
            width=1.5, 
            style="dashed",
            arrowsize=15,
            alpha=0.6
        )
        
        # Draw edge labels
        edge_labels = {(u, v): d["relation"] for u, v, d in G.edges(data=True)}
        nx.draw_networkx_edge_labels(
            G, 
            pos, 
            edge_labels=edge_labels, 
            font_size=8,
            font_color="darkred"
        )
        
        plt.title(f"Axial Coding Category Knowledge Graph Map ({run_id})", fontsize=14, weight="bold")
        plt.axis("off")
        plt.tight_layout()
        plt.savefig(png_path, dpi=300, bbox_inches="tight")
        plt.close()
        
        logger.info(f"Saved visual knowledge graph PNG to: {png_path}")
        
    except Exception as e:
        logger.error(f"Failed to generate network visualization image: {str(e)}")
        plt.close()
        
    # 6. Print Cypher suggestion query for Neo4j Browser inspection
    print("\n" + "="*80)
    print("Cypher query to visualize this Graph directly in Neo4j Browser:")
    print("="*80)
    print(f"MATCH (n:Cluster {{run_id: '{run_id}'}})-[r]->(m:Cluster {{run_id: '{run_id}'}})")
    print("RETURN n, r, m LIMIT 100;")
    print("="*80 + "\n")
    
    return True

if __name__ == "__main__":
    run_relational_inspection()
