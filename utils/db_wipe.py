"""
db_wipe.py — Clears all pipeline data for a given run_id before a fresh run.
Table schemas are preserved; only row data is deleted.
"""

from db.supabase_client import get_client
from db.neo4j_client import Neo4jClient
from utils.logging_utils import get_logger

logger = get_logger(__name__)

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

def wipe_run(run_id: str):
    """Delete all rows associated with run_id from all pipeline tables and Neo4j."""
    client = get_client()
    for table in PIPELINE_TABLES:
        try:
            col_name = "id" if table == "runs" else "run_id"
            client.table(table).delete().eq(col_name, run_id).execute()
            logger.info(f"Wiped {table} for run_id={run_id}")
        except Exception as e:
            logger.warning(f"Could not wipe {table}: {e}")

    # Wipe Neo4j nodes and relationships for this run if reachable
    try:
        neo4j_client = Neo4jClient()
        if neo4j_client.connect():
            query = "MATCH (c:Cluster {run_id: $run_id}) DETACH DELETE c"
            neo4j_client.run_query(query, {"run_id": run_id}, run_id=run_id)
            logger.info(f"Wiped Neo4j nodes and edges for run_id={run_id}")
            neo4j_client.close()
        else:
            logger.info("Neo4j offline/not configured; skipping single-run graph wipe.")
    except Exception as e:
        logger.warning(f"Could not wipe Neo4j for run_id={run_id}: {e}")


