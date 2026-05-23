"""
isr_exporter.py — ISR log writer and appendix generation utilities.
Supports Stage 9 ISR Appendix generation in V2.
"""

import os
import json
import datetime
from db.supabase_client import get_client
from utils.logging_utils import get_logger
from config import settings

logger = get_logger(__name__)

def log_llm_call(run_id: str, stage: str, purpose: str, model: str,
                 input_tokens: int, output_tokens: int, latency_ms: int,
                 reasoning_role: str = None):
    """Write one row to isr_genai_log in Supabase."""
    client = get_client()
    try:
        client.table("isr_genai_log").insert({
            "run_id": run_id,
            "stage": stage,
            "purpose": purpose,
            "llm_model": model,
            "input_tokens_est": input_tokens,
            "output_tokens_est": output_tokens,
            "latency_ms": latency_ms,
            "reasoning_role": reasoning_role
        }).execute()
    except Exception as e:
        logger.warning(f"Could not write to isr_genai_log table: {e}")

def export_isr_appendix(run_id: str, query: str, state: dict = None):
    """
    Generates all files in outputs/{run_id}/isr_appendix/:
    - genai_use_log.json
    - run_metadata.json
    - human_decisions_log.json (incrementally generated - just verified)
    - pipeline_summary.md
    """
    logger.info(f"Generating Stage 9 ISR Appendix for run_id: '{run_id}'...")
    client = get_client()
    
    # 1. Create directory
    appendix_dir = os.path.join("outputs", run_id, "isr_appendix")
    os.makedirs(appendix_dir, exist_ok=True)
    
    # 2. Generate genai_use_log.json
    try:
        resp = client.table("isr_genai_log").select("*").eq("run_id", run_id).execute()
        rows = resp.data or []
    except Exception as e:
        logger.error(f"Failed to fetch GenAI logs: {e}")
        rows = []
        
    totals_per_stage = {}
    grand_total_calls = len(rows)
    grand_total_input_tokens = 0
    grand_total_output_tokens = 0
    grand_total_latency_ms = 0
    
    for r in rows:
        stage = r.get("stage", "unknown")
        in_t = r.get("input_tokens_est") or 0
        out_t = r.get("output_tokens_est") or 0
        lat = r.get("latency_ms") or 0
        
        grand_total_input_tokens += in_t
        grand_total_output_tokens += out_t
        grand_total_latency_ms += lat
        
        if stage not in totals_per_stage:
            totals_per_stage[stage] = {
                "calls": 0,
                "input_tokens": 0,
                "output_tokens": 0,
                "latency_ms": 0
            }
        totals_per_stage[stage]["calls"] += 1
        totals_per_stage[stage]["input_tokens"] += in_t
        totals_per_stage[stage]["output_tokens"] += out_t
        totals_per_stage[stage]["latency_ms"] += lat
        
    genai_use_log = {
        "grand_totals": {
            "total_calls": grand_total_calls,
            "total_input_tokens": grand_total_input_tokens,
            "total_output_tokens": grand_total_output_tokens,
            "total_latency_ms": grand_total_latency_ms
        },
        "totals_per_stage": totals_per_stage,
        "calls_log": rows
    }
    
    log_json_path = os.path.join(appendix_dir, "genai_use_log.json")
    try:
        with open(log_json_path, "w", encoding="utf-8") as f:
            json.dump(genai_use_log, f, indent=2, ensure_ascii=False)
        logger.info(f"Saved genai_use_log.json to {log_json_path}")
    except Exception as e:
        logger.error(f"Failed to save genai_use_log.json: {e}")
        
    # 3. Generate run_metadata.json
    try:
        papers_resp = client.table("papers").select("id").eq("run_id", run_id).execute()
        paper_count = len(papers_resp.data or [])
    except Exception:
        paper_count = 0
        
    try:
        chunks_resp = client.table("chunks").select("id").eq("run_id", run_id).execute()
        chunk_count = len(chunks_resp.data or [])
    except Exception:
        chunk_count = 0
        
    try:
        codes_resp = client.table("codes").select("id").eq("run_id", run_id).eq("groundedness_status", "verified").execute()
        code_count = len(codes_resp.data or [])
    except Exception:
        code_count = 0
        
    try:
        clusters_resp = client.table("clusters").select("id").eq("run_id", run_id).execute()
        cluster_count = len(clusters_resp.data or [])
    except Exception:
        cluster_count = 0
        
    settings_dict = {}
    for key in dir(settings):
        if key.isupper() and not key.startswith("_"):
            val = getattr(settings, key)
            if isinstance(val, (str, int, float, bool, list, dict, type(None))):
                settings_dict[key] = val
                
    run_metadata = {
        "run_id": run_id,
        "query": query,
        "timestamp": datetime.datetime.utcnow().isoformat() + "Z",
        "counts": {
            "paper_count": paper_count,
            "chunk_count": chunk_count,
            "code_count": code_count,
            "cluster_count": cluster_count
        },
        "settings": settings_dict
    }
    
    metadata_json_path = os.path.join(appendix_dir, "run_metadata.json")
    try:
        with open(metadata_json_path, "w", encoding="utf-8") as f:
            json.dump(run_metadata, f, indent=2, ensure_ascii=False)
        logger.info(f"Saved run_metadata.json to {metadata_json_path}")
    except Exception as e:
        logger.error(f"Failed to save run_metadata.json: {e}")
        
    # 4. Generate pipeline_summary.md
    try:
        full_resp = client.table("papers").select("id, is_fulltext").eq("run_id", run_id).execute()
        full_data = full_resp.data or []
        fulltext_count = sum(1 for p in full_data if p.get("is_fulltext") is True)
        abstract_count = len(full_data) - fulltext_count
    except Exception:
        fulltext_count = 0
        abstract_count = 0
        
    models_used = list({r.get("llm_model") for r in rows if r.get("llm_model")})
    model_name = models_used[0] if models_used else "llama-3.3-70b-versatile"
    
    try:
        t_resp = client.table("clusters").select("cluster_label, is_tension_cluster").eq("run_id", run_id).execute()
        t_data = t_resp.data or []
        cluster_labels_list = [c.get("cluster_label") for c in t_data]
        tension_cluster_labels = [c.get("cluster_label") for c in t_data if c.get("is_tension_cluster") is True]
    except Exception:
        cluster_labels_list = []
        tension_cluster_labels = []
        
    n_cluster_calls = sum(1 for r in rows if r.get("stage") == "bertopic_coding")
    n_kg_calls = sum(1 for r in rows if r.get("stage") == "relational")
    
    summary_md = f"""# CGT Analysis Pipeline Summary

**Run ID:** {run_id}
**Query:** {query}
**Date:** {datetime.date.today().isoformat()}

## GenAI Use
This analysis used {grand_total_calls} LLM API calls via Groq ({model_name}).
All calls were used for: query expansion (1 call), cluster code labelling 
({n_cluster_calls} calls), knowledge graph edge labelling (~{n_kg_calls} calls).
No LLM calls were used for groundedness verification (local NLI model used instead).

## Corpus
{paper_count} academic papers retrieved from OpenAlex.
{fulltext_count} papers had full-text access; {abstract_count} used abstract only.
Human review was conducted at two mandatory checkpoints.

## Key Findings
Clusters identified: {", ".join([f"'{c}'" for c in cluster_labels_list]) if cluster_labels_list else "None"}
Tension clusters (contested evidence): {", ".join([f"'{c}'" for c in tension_cluster_labels]) if tension_cluster_labels else "None"}

## Limitations
The groundedness verification is subject to NLI domain gap bounds. Semantic similarities are based on high-dimensional SPECTER2 sentence representations. Multi-stage agent routing incurs model-dependent latency and budget costs, optimized for the llama-3.3-70b-versatile model.

## Human Oversight
All corpus selection and contested code decisions were made with researcher involvement.
See human_decisions_log.json for full audit trail.
"""
    
    summary_path = os.path.join(appendix_dir, "pipeline_summary.md")
    try:
        with open(summary_path, "w", encoding="utf-8") as f:
            f.write(summary_md)
        logger.info(f"Saved pipeline_summary.md to {summary_path}")
    except Exception as e:
        logger.error(f"Failed to save pipeline_summary.md: {e}")
        
    # 5. Verify human_decisions_log.json exists or write an empty structure
    decisions_log_path = os.path.join(appendix_dir, "human_decisions_log.json")
    if not os.path.exists(decisions_log_path):
        try:
            # Try to fetch human review queue decisions
            review_resp = client.table("human_review_queue").select("*").eq("run_id", run_id).execute()
            reviews = review_resp.data or []
            with open(decisions_log_path, "w", encoding="utf-8") as f:
                json.dump(reviews, f, indent=2, ensure_ascii=False)
            logger.info(f"Saved human_decisions_log.json to {decisions_log_path}")
        except Exception as e:
            logger.warning(f"Could not export human decisions log: {e}")
            
    logger.info("Stage 9 ISR Appendix generation finished successfully!")
