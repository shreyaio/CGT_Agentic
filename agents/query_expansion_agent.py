"""
query_expansion_agent.py — Stage 1: Intelligent Query Expansion for CGT Pipeline v2.
"""

import time
from typing import Dict, Any

from config import settings
from db.supabase_client import get_client
from utils.logging_utils import get_logger
from graph.state import PipelineState
from models.llm import GroqLLM
from prompts.query_expansion_prompts import QUERY_EXPANSION_PROMPT, parse_query_expansion
from utils.observability import stage_complete
from utils.isr_exporter import log_llm_call

logger = get_logger("query_expansion_agent")

def query_expansion_agent(state: PipelineState) -> PipelineState:
    """Stage 1: Expand the research query using one structured LLM call."""
    logger.info("========================================")
    logger.info("STARTING QUERY EXPANSION AGENT (STAGE 1)")
    logger.info("========================================")
    
    state["current_stage"] = "query_expansion"
    run_id = state.get("run_id", "test_run")
    query = state.get("query", "")
    
    # 1. If QUERY_EXPANSION_ENABLED is False, bypass
    enabled = getattr(settings, "QUERY_EXPANSION_ENABLED", True)
    if not enabled:
        logger.info("Query expansion is disabled in settings. Bypassing stage.")
        state["query_expansion"] = None
        state["expanded_query"] = query
        state["retrieval_topics"] = [{"topic": query, "confidence": 1.0}]
        return state
        
    # Initialize LLM
    try:
        llm = GroqLLM()
    except Exception as e:
        logger.error(f"Failed to initialize GroqLLM: {e}")
        state["query_expansion"] = None
        state["expanded_query"] = query
        state["retrieval_topics"] = [{"topic": query, "confidence": 1.0}]
        # Initialize errors if missing
        if "errors" not in state:
            state["errors"] = []
        state["errors"].append(f"QueryExpansionAgent failed initialization: {e}")
        return state

    # Render prompts
    system_prompt = QUERY_EXPANSION_PROMPT.messages[0].prompt.template
    user_prompt = QUERY_EXPANSION_PROMPT.messages[1].prompt.format(query=query)
    
    # 2. Call LLM
    start_time = time.time()
    res_text = None
    try:
        res_text = llm.call_with_retry(prompt=user_prompt, system_prompt=system_prompt)
    except Exception as e:
        logger.warning(f"Groq LLM call failed for query expansion: {e}")
        
    latency_ms = int((time.time() - start_time) * 1000)
    
    parsed_spec = None
    if res_text:
        parsed_spec = parse_query_expansion(res_text)
        
    # 3. Handle success / fallback
    if parsed_spec:
        logger.info(f"Query expansion parsed successfully! Generated {len(parsed_spec['retrieval_topics'])} semantic retrieval topics.")
        state["query_expansion"] = parsed_spec
        state["retrieval_topics"] = parsed_spec["retrieval_topics"]
        state["expanded_query"] = query
        
        # 4. Write to query_expansions table
        client = get_client()
        import json
        try:
            client.table("query_expansions").insert({
                "run_id": run_id,
                "original_query": query,
                "include_terms": parsed_spec["include_terms"],
                "exclude_terms": parsed_spec["exclude_terms"],
                "adjacent_domains": parsed_spec["adjacent_domains"],
                "not_relevant_domains": parsed_spec["not_relevant_domains"],
                "constructed_query": json.dumps(parsed_spec["retrieval_topics"]),
                "llm_model": llm.primary_model
            }).execute()
            logger.info("Saved query expansion record to Supabase.")
        except Exception as e:
            logger.warning(f"Could not save query expansion record to Supabase: {e}")
    else:
        logger.warning("Query expansion parsing failed or LLM returned empty response. Falling back to raw query.")
        state["query_expansion"] = None
        state["expanded_query"] = query
        state["retrieval_topics"] = [{"topic": query, "confidence": 1.0}]

        
    # 5. Call log_llm_call for ISR log
    if res_text:
        in_tokens = len(user_prompt + system_prompt) // 4
        out_tokens = len(res_text) // 4
        log_llm_call(
            run_id=run_id,
            stage="query_expansion",
            purpose="bibliographic search query expansion",
            model=llm.primary_model,
            input_tokens=in_tokens,
            output_tokens=out_tokens,
            latency_ms=latency_ms,
            reasoning_role="bibliographic_specialist"
        )
        
    # 6. Set state variables & observability metrics
    total_calls = state.get("total_llm_calls", 0) + (1 if res_text else 0)
    state["total_llm_calls"] = total_calls
    
    elapsed_s = time.time() - start_time
    metrics = {
        "original_query": query,
        "expanded_query": state["expanded_query"],
        "include_terms_count": len(parsed_spec["include_terms"]) if parsed_spec else 0,
        "exclude_terms_count": len(parsed_spec["exclude_terms"]) if parsed_spec else 0,
        "llm_calls_made": 1 if res_text else 0,
        "latency_s": f"{elapsed_s:.2f}s"
    }
    
    # 7. Call stage_complete
    stage_complete("Stage 1 — Query Expansion", metrics, run_id, elapsed_s)
    
    return state
