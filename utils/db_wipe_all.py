"""
db_wipe_all.py — Utility script to completely wipe ALL pipeline data from the database.
Deletes every row in all pipeline tables and resets the Neo4j database completely.
"""

import sys
import os

# Allow running from project root or utils directory
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from db.supabase_client import get_client
from db.neo4j_client import Neo4jClient
from utils.logging_utils import get_logger

logger = get_logger("db_wipe_all")

PIPELINE_TABLES = [
    "isr_genai_log",
    "salience_scores",
    "query_expansions",
    "human_review_queue",
    "groundedness_log",
    "codes",
    "clusters",
    "chunks",
    "papers",
    "runs",
]

def wipe_all():
    client = get_client()
    print("=" * 80)
    print("WARNING: This will completely delete ALL runs, papers, chunks, embeddings, and pipeline data from your Supabase database!")
    print("AND it will completely delete ALL nodes and relationships in your Neo4j graph!")
    print("=" * 80)
    confirm = input("Are you sure you want to proceed? (yes/no): ").strip().lower()
    if confirm != "yes":
        print("Operation cancelled. No databases were modified.")
        return
        
    # 1. Wipe Supabase
    print("\nStarting complete Supabase database wipe...")
    for table in PIPELINE_TABLES:
        try:
            # PostgREST by default requires a filter to prevent accidental deletes of all rows.
            # We bypass this safely by filtering where the identifier is NOT EQUAL to a dummy value.
            col_name = "id" if table == "runs" else "run_id"
            resp = client.table(table).delete().neq(col_name, "_dummy_non_existent_id_").execute()
            row_count = len(resp.data) if resp.data else 0
            print(f"  - Successfully wiped {row_count} rows from '{table}'")
        except Exception as e:
            print(f"  - [WARNING] Could not wipe table '{table}': {e}")
            
    # 2. Wipe Neo4j
    print("\nStarting complete Neo4j database wipe...")
    try:
        neo4j_client = Neo4jClient()
        if neo4j_client.connect():
            # MATCH (n) DETACH DELETE n clears the entire Neo4j graph
            query = "MATCH (n) DETACH DELETE n"
            neo4j_client.run_query(query, {}, run_id="wipe_all")
            print("  - Successfully wiped all Neo4j nodes and edges!")
            neo4j_client.close()
        else:
            print("  - [INFO] Neo4j is offline/unreachable. Skipping Neo4j wipe.")
    except Exception as e:
        print(f"  - [WARNING] Could not wipe Neo4j database: {e}")

    print("\nDatabase wipe complete! All databases are now clean.")

if __name__ == "__main__":
    wipe_all()
