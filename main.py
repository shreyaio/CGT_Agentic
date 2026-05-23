"""
Main entry point CLI for the CGT Multi-Agent Grounded Theory Pipeline.
Supports the final integrated Phase 10 V2 features.
"""

import os
import sys
import argparse
import time
import re
from datetime import datetime
from typing import Tuple

# Load env variables and setup logging
from dotenv import load_dotenv
load_dotenv()

from utils.logging_utils import get_logger
from config import settings
from db.supabase_client import get_client
from graph.pipeline import create_pipeline
from utils.db_wipe import wipe_run
from utils.observability import pipeline_header
from rich.console import Console

logger = get_logger("main")
console = Console()

def prompt_query() -> Tuple[str, str]:
    """Prompts the user interactively for a query and tag if not provided."""
    console.print("\n[bold blue]CGT Multi-Agent Pipeline v2[/bold blue]")
    query = console.input("[bold]Enter your research query:[/bold]\n> ").strip()
    if not query:
        query = console.input("> ").strip()
    if not query:
        console.print("No query entered. Exiting.")
        sys.exit(0)
        
    tag = console.input("[bold]Enter a short run tag (alphanumeric + underscores):[/bold]\n> ").strip()
    while not tag or not re.match(r'^[a-zA-Z0-9_]{1,30}$', tag):
        console.print("[red]Invalid tag. Must be alphanumeric + underscores, 1-30 chars.[/red]")
        tag = console.input("> ").strip()
        
    return query, tag

def main():
    parser = argparse.ArgumentParser(
        description="CGT Multi-Agent Qualitative Coding Pipeline CLI."
    )
    parser.add_argument(
        "--query", 
        type=str, 
        default=None, 
        help="Research query for academic paper retrieval."
    )
    parser.add_argument(
        "--tag", 
        type=str, 
        default=None, 
        help="Short alphanumeric label/tag for this run."
    )
    parser.add_argument(
        "--max-papers", 
        type=int, 
        default=40, 
        help="Maximum papers to download during ingestion."
    )
    parser.add_argument(
        "--auto-accept", 
        action="store_true", 
        help="Skip manual human intervention points."
    )
    parser.add_argument(
        "--resume", 
        type=str, 
        default=None, 
        help="Run ID to resume a previous execution checkpoint."
    )
    parser.add_argument(
        "--skip-baselines", 
        action="store_true", 
        help="Skip running evaluation baselines."
    )
    
    args = parser.parse_args()

    # Reconfigure standard streams to UTF-8 to prevent Windows CMD/PowerShell character map encoding crashes
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    if hasattr(sys.stderr, 'reconfigure'):
        sys.stderr.reconfigure(encoding='utf-8')

    # Propagate auto-accept flag to environment variables for global agent consumption
    if args.auto_accept:
        os.environ["CGT_AUTO_ACCEPT"] = "true"

    logger.info("========================================")
    logger.info("STARTING CGT PIPELINE CLI EXECUTION")
    logger.info("========================================")
    
    # Override settings max papers
    settings.MAX_PAPERS = args.max_papers
    
    supabase = get_client()
    app = create_pipeline()
    
    start_time = time.time()
    
    if args.resume:
        run_id = args.resume
        logger.info(f"Attempting to resume pipeline execution for run_id: '{run_id}'...")
        
        # Verify run exists in DB
        try:
            run_resp = supabase.table("runs").select("*").eq("id", run_id).execute()
            if not run_resp.data:
                raise ValueError(f"Run ID '{run_id}' not found in Supabase 'runs' table.")
            query = run_resp.data[0].get("query", "resumed query")
            tag = run_resp.data[0].get("query_tag", "resumed_tag")
        except Exception as e:
            logger.error(f"Failed to query database for resume validation: {str(e)}")
            sys.exit(1)
            
        config = {"configurable": {"thread_id": run_id}}
        state_snapshot = app.get_state(config)
        
        if not state_snapshot.next:
            logger.warning(f"Run '{run_id}' is already in a completed state.")
            sys.exit(0)
            
        logger.info(f"Resuming run from node: {state_snapshot.next}")
        
        # Print pipeline starting header
        pipeline_header(run_id, query, ["Query Expansion","Ingest","Salience","Sensing","BERTopic","Groundedness","Clusters","KG","Eval","Export"])
        
        try:
            # Update status in Supabase
            supabase.table("runs").update({"status": "running"}).eq("id", run_id).execute()
            # Invoke the pipeline with None (tells LangGraph to continue from checkpoint)
            output_state = app.invoke(None, config)
        except Exception as e:
            logger.error(f"Pipeline execution resumed with error: {str(e)}")
            try:
                supabase.table("runs").update({"status": "error"}).eq("id", run_id).execute()
            except:
                pass
            sys.exit(1)
    else:
        # Determine query and tag
        query = args.query
        tag = args.tag
        if not query or not tag:
            query, tag = prompt_query()
            
        # Generate new unique run ID
        run_id = f"{tag}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        logger.info(f"Initializing new pipeline execution. Generated run_id: '{run_id}'")
        
        # Incremental database clearing
        wipe_run(run_id)
        logger.info(f"DB wiped for run_id={run_id}")
        
        # Initialize output directory and subdirectories
        OUTPUTS_DIR = "outputs"
        run_output_dir = os.path.join(OUTPUTS_DIR, run_id)
        os.makedirs(run_output_dir, exist_ok=True)
        for subdir in ["corpus","coding","clustering","groundedness","knowledge_graph","evaluation","isr_appendix","logs"]:
            os.makedirs(os.path.join(run_output_dir, subdir), exist_ok=True)
        logger.info(f"Created directories under {run_output_dir}")
        
        # Print pipeline starting header
        pipeline_header(run_id, query, ["Query Expansion","Ingest","Salience","Sensing","BERTopic","Groundedness","Clusters","KG","Eval","Export"])
        
        settings_snapshot = {
            "MAX_PAPERS": args.max_papers,
            "LLM_MODEL": getattr(settings, "LLM_MODEL", "llama-3.3-70b-versatile"),
            "KG_EDGE_CROSS_SIMILARITY_THRESHOLD": getattr(settings, "KG_EDGE_CROSS_SIMILARITY_THRESHOLD", 0.35),
            "KG_SHARED_PAPER_EDGE_MIN": getattr(settings, "KG_SHARED_PAPER_EDGE_MIN", 2)
        }
        
        # Insert initial runs record
        try:
            supabase.table("runs").insert({
                "id": run_id,
                "query": query,
                "query_tag": tag,
                "paper_count": 0,
                "chunk_count": 0,
                "code_count": 0,
                "verified_code_count": 0,
                "cluster_count": 0,
                "noise_code_count": 0,
                "settings": settings_snapshot,
                "status": "running",
                "created_at": datetime.now().isoformat()
            }).execute()
        except Exception as e:
            logger.error(f"Failed to record run metadata in Supabase: {str(e)}")
            sys.exit(1)

        # Initial graph inputs
        initial_state = {
            "query": query,
            "query_tag": tag,
            "papers": [],
            "paper_ids": [],
            "chunks_embedded": False,
            "chunk_count": 0,
            "codes": [],
            "coding_complete": False,
            "verified_codes": [],
            "rejected_codes": [],
            "groundedness_complete": False,
            "clusters": [],
            "noise_codes": [],
            "clustering_complete": False,
            "kg_nodes": [],
            "kg_edges": [],
            "relational_complete": False,
            "human_review_queue": [],
            "current_stage": "start",
            "errors": [],
            "run_id": run_id,
            "total_elapsed_seconds": 0.0,
            "skip_baselines": args.skip_baselines
        }
        
        config = {"configurable": {"thread_id": run_id}}
        
        try:
            # Trigger LangGraph execution
            output_state = app.invoke(initial_state, config)
        except Exception as e:
            logger.error(f"Pipeline execution failed: {str(e)}")
            try:
                supabase.table("runs").update({
                    "status": "error",
                    "completed_at": datetime.now().isoformat()
                }).eq("id", run_id).execute()
            except:
                pass
            sys.exit(1)

    elapsed_time = round(time.time() - start_time, 2)
    
    # Update status to complete and write summary fields
    try:
        supabase.table("runs").update({
            "paper_count": len(output_state.get("papers", [])),
            "chunk_count": output_state.get("chunk_count", 0),
            "code_count": len(output_state.get("codes", [])),
            "verified_code_count": len(output_state.get("verified_codes", [])),
            "cluster_count": len(output_state.get("clusters", [])),
            "noise_code_count": len(output_state.get("noise_codes", [])),
            "status": "complete",
            "completed_at": datetime.now().isoformat()
        }).eq("id", run_id).execute()
    except Exception as e:
        logger.error(f"Failed to finalize runs table updates: {str(e)}")

    # Print CLI summary statistics
    print("\n" + "="*80)
    print("CGT MULTI-AGENT PIPELINE COMPLETED SUCCESSFULLY")
    print("="*80)
    print(f"Run ID:                    {run_id}")
    print(f"Total Papers Ingested:     {len(output_state.get('papers', []))}")
    print(f"Total Text Chunks:         {output_state.get('chunk_count', 0)}")
    print(f"Thematic Codes Generated:  {len(output_state.get('codes', []))}")
    print(f"Grounded Codes Verified:   {len(output_state.get('verified_codes', []))}")
    print(f"Synthesized Categories:    {len(output_state.get('clusters', []))}")
    print(f"KG Concept Edges Mapped:   {len(output_state.get('kg_edges', []))}")
    print(f"Total Execution Time:      {elapsed_time} seconds")
    print("="*80 + "\n")

if __name__ == "__main__":
    main()
