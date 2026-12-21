"""
LangGraph StateGraph wiring, nodes, transition edges, and checkpoint saver configs.
Supports the final integrated Phase 10 V2 topology.
"""

import os
import json
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver

from graph.state import PipelineState
from agents.query_expansion_agent import query_expansion_agent
from agents.ingest_agent import ingest_agent
from agents.salience_filter_agent import salience_filter_agent
from agents.sensing_agent import sensing_agent
from agents.bertopic_coding_agent import bertopic_coding_agent
from agents.groundedness_agent_v2 import groundedness_agent_v2
from agents.clustering_agent import clustering_agent
from agents.relational_agent import relational_agent
from evaluation.evaluation_agent import evaluation_agent
from config import settings
from utils.logging_utils import get_logger

logger = get_logger("graph.pipeline")

def error_handler(state: PipelineState) -> PipelineState:
    """
    Error handler node invoked when critical intermediate pipeline inputs are missing or empty.
    Writes the exact PipelineState snapshot to a JSON file and raises a RuntimeError.
    """
    run_id = state.get("run_id", "unknown_run")
    logger.error(f"Fatal error encountered in pipeline run '{run_id}'. Writing snapshot...")
    
    export_dir = getattr(settings, 'EXPORT_DIR', 'data/exports')
    os.makedirs(export_dir, exist_ok=True)
    snapshot_path = os.path.join(export_dir, f"error_state_{run_id}.json")
    
    try:
        serializable_state = {}
        for k, v in state.items():
            try:
                json.dumps({k: v})
                serializable_state[k] = v
            except TypeError:
                serializable_state[k] = str(v)
                
        with open(snapshot_path, "w", encoding="utf-8") as f:
            json.dump(serializable_state, f, indent=2, ensure_ascii=False)
        logger.error(f"Error state snapshot successfully written to: {snapshot_path}")
    except Exception as e:
        logger.error(f"Failed to write error state snapshot: {str(e)}")
        
    raise RuntimeError(
        f"Pipeline run '{run_id}' aborted. Critical qualitative results are empty."
    )

def route_ingest(state: PipelineState) -> str:
    """
    Router edge after ingestion human review.
    If the human requested a rerun with a new query, loops back to query_expansion.
    Otherwise continues to salience_filter.
    """
    decisions = state.get("hi1_decisions")
    if decisions and decisions.get("action") == "rerun":
        logger.info("Routing back to query_expansion for corpus rerun...")
        return "rerun"
    return "continue"

def check_groundedness(state: PipelineState) -> str:
    """
    Router edge after groundedness verification.
    If no codes survived groundedness filtering, routes to error_handler.
    """
    verified = state.get("verified_codes", [])
    if not verified:
        logger.error("No qualitative codes survived groundedness verification! Routing to error_handler.")
        return "error"
    return "continue"

def check_clustering(state: PipelineState) -> str:
    """
    Router edge after HDBSCAN clustering.
    If no category/cluster was generated, routes to error_handler.
    """
    clusters = state.get("clusters", [])
    if not clusters:
        logger.error("HDBSCAN and memo synthesis yielded 0 categories! Routing to error_handler.")
        return "error"
    return "continue"

def _cluster_count_router(state: PipelineState) -> str:
    """Route to recovery if BERTopic yielded too few clusters and no retry has been attempted."""
    bertopic_clusters = state.get("bertopic_clusters", [])
    n_clusters = len([c for c in bertopic_clusters if not c.get("is_noise", False)])
    min_clusters = getattr(settings, "MIN_CLUSTER_COUNT", 3)
    if n_clusters < min_clusters and not state.get("salience_retry_attempted", False):
        return "salience_retry"
    if n_clusters < min_clusters:
        # Second pass also failed — flag and continue
        state["low_cluster_warning"] = True
    return "groundedness_v2"

def _salience_retry_node(state: PipelineState) -> PipelineState:
    """
    Relaxes the salience cutoff by shifting the threshold from mean+0.2*std to mean-0.1*std,
    then re-runs salience filtering and sensing. One attempt only.
    """
    import config.settings as s
    s.SALIENCE_TOP_FRACTION = s.SALIENCE_TOP_FRACTION + 0.15  # expand retained fraction
    state["salience_retry_attempted"] = True
    logger.info("Low cluster count detected — relaxing salience threshold and retrying.")
    state = salience_filter_agent(state)
    state = sensing_agent(state)
    return state

def isr_export_node(state: PipelineState) -> PipelineState:
    """
    Stage 9: ISR Appendix Exporter node.
    """
    run_id = state.get("run_id", "test_run")
    query = state.get("query", "qualitative analysis")
    
    from utils.isr_exporter import export_isr_appendix
    export_isr_appendix(run_id, query, state)
    
    state["isr_export_complete"] = True
    
    if state.get("low_cluster_warning"):
        from utils.observability import warn_low_clusters
        bertopic_clusters = state.get("bertopic_clusters", [])
        n_clusters = len([c for c in bertopic_clusters if not c.get("is_noise", False)])
        warn_low_clusters(n_clusters, run_id)
        
    return state

def create_pipeline():
    """
    Constructs, wires, and compiles the LangGraph StateGraph pipeline.
    """
    logger.info("Initializing and building LangGraph pipeline workflow graph...")
    
    workflow = StateGraph(PipelineState)
    
    # 1. Register all nodes
    workflow.add_node("query_expansion_node", query_expansion_agent)
    workflow.add_node("ingest", ingest_agent)
    workflow.add_node("salience_filter", salience_filter_agent)
    workflow.add_node("sensing", sensing_agent)
    workflow.add_node("bertopic_coding", bertopic_coding_agent)
    workflow.add_node("groundedness_v2", groundedness_agent_v2)
    workflow.add_node("clustering", clustering_agent)
    workflow.add_node("relational", relational_agent)
    workflow.add_node("evaluation", evaluation_agent)
    workflow.add_node("isr_export", isr_export_node)
    workflow.add_node("error_handler", error_handler)
    
    workflow.add_node("salience_retry", _salience_retry_node)
    
    # 2. Add sequential transitions
    workflow.add_edge(START, "query_expansion_node")
    workflow.add_edge("query_expansion_node", "ingest")
    
    # 3. Add conditional routing edges
    workflow.add_conditional_edges(
        "ingest",
        route_ingest,
        {
            "rerun": "query_expansion_node",
            "continue": "salience_filter"
        }
    )
    
    workflow.add_edge("salience_filter", "sensing")
    workflow.add_edge("sensing", "bertopic_coding")
    
    workflow.add_conditional_edges(
        "bertopic_coding",
        _cluster_count_router,
        {
            "salience_retry": "salience_retry",
            "groundedness_v2": "groundedness_v2"
        }
    )
    workflow.add_edge("salience_retry", "bertopic_coding")
    
    workflow.add_conditional_edges(
        "groundedness_v2",
        check_groundedness,
        {
            "continue": "clustering",
            "error": "error_handler"
        }
    )
    
    workflow.add_conditional_edges(
        "clustering",
        check_clustering,
        {
            "continue": "relational",
            "error": "error_handler"
        }
    )
    
    # 4. Final step loops to completion
    workflow.add_edge("relational", "evaluation")
    workflow.add_edge("evaluation", "isr_export")
    workflow.add_edge("isr_export", END)
    workflow.add_edge("error_handler", END)
    
    # 5. Compile with standard LangGraph memory checkpointer
    memory = MemorySaver()
    app = workflow.compile(checkpointer=memory)
    
    logger.info("LangGraph pipeline compiled successfully.")
    return app
