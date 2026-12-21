"""
Quick replay script for the relational agent on cgt_run_11 now that Neo4j is online.
"""

from db.supabase_client import get_client
from agents.relational_agent import relational_agent
from graph.state import PipelineState
from utils.logging_utils import get_logger

logger = get_logger(__name__)

# The exact run_id from your directory name
run_id = "cgt_run_11_20260619_122053"
query = "Computational Grounded Theory and its Methods"

print(f"\n{'='*60}")
print(f"Replaying Relational Agent for: {run_id}")
print(f"{'='*60}\n")

# 1. Connect to Supabase
supabase = get_client()
logger.info(f"Connected to Supabase")

# 2. Fetch clusters from Supabase
print("Fetching clusters from Supabase...")
try:
    clusters_resp = supabase.table("clusters").select("*").eq("run_id", run_id).execute()
    clusters = clusters_resp.data or []
    print(f"✓ Found {len(clusters)} clusters\n")
    
    for cluster in clusters:
        print(f"  - {cluster.get('cluster_label')} (ID: {cluster.get('id')})")
        
except Exception as e:
    logger.error(f"Failed to fetch clusters: {str(e)}")
    exit(1)

if not clusters:
    print("❌ No clusters found. Nothing to replay.")
    exit(1)

# 3. Build minimal PipelineState
print(f"\nCreating PipelineState for relational agent...")
state = PipelineState(
    run_id=run_id,
    query=query,
    query_tag="cgt_run_11",
    clusters=clusters,
    current_stage="relational",
    errors=[],
    # Required fields
    papers=[],
    paper_ids=[],
    chunks_embedded=True,
    chunk_count=0,
    codes=[],
    coding_complete=True,
    verified_codes=[],
    rejected_codes=[],
    groundedness_complete=True,
    noise_codes=[],
    clustering_complete=True,
    kg_nodes=[],
    kg_edges=[],
    relational_complete=False,
    human_review_queue=[],
    total_elapsed_seconds=0.0,
    query_expansion=None,
    expanded_query=query,
    retrieval_topics=[],
    salience_filtered_passage_ids=[],
    bertopic_clusters=[],
    groundedness_scores=[],
    tension_cluster_ids=[],
    hi1_decisions={},
    hi2_decisions={},
    total_llm_calls=0,
    low_cluster_warning=False,
    salience_retry_attempted=False
)

# 4. Execute relational agent
print("\nExecuting relational agent...\n")
try:
    updated_state = relational_agent(state)
    kg_nodes = updated_state.get("kg_nodes", [])
    kg_edges = updated_state.get("kg_edges", [])
    
    print(f"\n{'='*60}")
    print(f"✓ SUCCESS!")
    print(f"{'='*60}")
    print(f"Nodes created: {len(kg_nodes)}")
    print(f"Edges created: {len(kg_edges)}")
    print(f"\nNow check Neo4j with:")
    print(f'  MATCH (c:Cluster {{run_id: "{run_id}"}}) RETURN c')
    print(f"{'='*60}\n")
    
except Exception as e:
    logger.error(f"Relational agent failed: {str(e)}")
    import traceback
    traceback.print_exc()
    exit(1)
