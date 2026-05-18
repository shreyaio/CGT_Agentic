"""
CodingAgent: Performs open coding using structured chain-of-thought and self-consistency voting.
"""

import re
import time
from typing import List, Dict, Optional, Tuple
from collections import Counter

from config import settings
from db.supabase_client import get_client
from utils.logging_utils import get_logger
from graph.state import PipelineState
from models.llm import GroqLLM
from prompts.coding_prompts import (
    CODING_PROMPT,
    SELF_CONSISTENCY_SYSTEM_NOTE,
    parse_coding_response,
    CODING_SYSTEM_PROMPT
)

logger = get_logger("coding_agent")

def normalize_code(code_str: str) -> str:
    """
    Normalizes a code string to facilitate accurate comparison for self-consistency voting.
    """
    code_str = code_str.lower().strip()
    # Strip all non-alphanumeric/non-space characters
    code_str = re.sub(r"[^\w\s]", "", code_str)
    # Collapse multiple whitespaces
    return " ".join(code_str.split())

def run_self_consistency(
    llm: GroqLLM,
    title: str,
    passage_text: str,
    initial_code_data: Dict
) -> Tuple[Dict, bool, bool, List[Dict]]:
    """
    Runs self-consistency voting for medium-confidence codes.
    Executes 2 additional independent LLM calls with varied temperatures,
    votes on normalized code strings, and returns the selected code and metadata.
    """
    logger.info("Running self-consistency voting (2 additional LLM calls)...")
    
    attempts_data = [initial_code_data]
    temperatures = [0.5, 0.7]  # Varied temperatures for attempts 2 and 3
    
    # Render user prompt
    user_prompt = CODING_PROMPT.messages[1].prompt.format(title=title, passage_text=passage_text)

    for i, temp in enumerate(temperatures):
        attempt_num = i + 2
        # Customize system prompt with attempt suffix to encourage independence
        sys_suffix = SELF_CONSISTENCY_SYSTEM_NOTE.format(attempt_num=attempt_num)
        system_prompt = CODING_SYSTEM_PROMPT + sys_suffix
        
        try:
            res_text = llm.call_with_retry(prompt=user_prompt, system_prompt=system_prompt, temperature_override=temp)
            parsed = parse_coding_response(res_text)
            if parsed:
                attempts_data.append(parsed)
                logger.info(f"Self-consistency attempt {attempt_num} succeeded: '{parsed['code']}' (Confidence: {parsed['confidence']})")
            else:
                logger.warning(f"Self-consistency attempt {attempt_num} returned unparseable response.")
        except Exception as e:
            logger.error(f"Error during self-consistency attempt {attempt_num}: {str(e)}")

    if len(attempts_data) == 1:
        # Both additional attempts failed, return initial attempt directly
        logger.warning("All self-consistency retries failed. Defaulting to initial attempt.")
        return initial_code_data, True, False, attempts_data

    # Count votes based on normalized code strings
    normalized_votes = [normalize_code(d["code"]) for d in attempts_data]
    vote_counts = Counter(normalized_votes)
    most_common_norm, max_votes = vote_counts.most_common(1)[0]

    logger.info(f"Self-consistency vote results: {dict(vote_counts)}")

    if max_votes >= 2:
        # We have a clear majority! Find the first attempt that matches the winning normalized code
        for d in attempts_data:
            if normalize_code(d["code"]) == most_common_norm:
                logger.info(f"Majority vote won: '{d['code']}' with {max_votes}/3 votes.")
                return d, True, False, attempts_data
    
    # Conflict! All attempts differ (e.g. 1 vote each)
    logger.warning("Self-consistency conflict: No code reached a majority. Selecting highest-confidence candidate and flagging for review.")
    
    # Find attempt with highest confidence
    highest_conf_attempt = max(attempts_data, key=lambda x: x["confidence"])
    return highest_conf_attempt, True, True, attempts_data

def coding_agent(state: PipelineState) -> PipelineState:
    """
    CodingAgent execution node.
    Loads chunks from Supabase, runs structured CoT coding via Groq,
    applies self-consistency voting, handles low-confidence items,
    and updates DB and PipelineState.
    """
    logger.info("========================================")
    logger.info("STARTING CODING AGENT MODULE (PHASE 3)")
    logger.info("========================================")

    state["current_stage"] = "coding"
    run_id = state.get("run_id", "test_run")
    supabase = get_client()

    # 1. Fetch chunks from Supabase for this run_id
    logger.info(f"Retrieving chunks from database for run_id: '{run_id}'...")
    try:
        chunks_resp = supabase.table("chunks").select("*").eq("run_id", run_id).execute()
        chunks = chunks_resp.data
    except Exception as e:
        error_msg = f"Failed to retrieve chunks from Supabase: {str(e)}"
        logger.error(error_msg)
        state["errors"].append(error_msg)
        return state

    if not chunks:
        logger.warning(f"No chunks found in Supabase for run_id: '{run_id}'. Skipping coding.")
        state["errors"].append("CodingAgent skipped: no chunks in database.")
        return state

    logger.info(f"Loaded {len(chunks)} chunks from database.")

    # 2. Build paper mapping for prompt metadata
    paper_map = {}
    if state.get("papers") and state.get("paper_ids"):
        paper_map = {state["paper_ids"][idx]: p.get("title", "Untitled") for idx, p in enumerate(state["papers"]) if idx < len(state["paper_ids"])}
    else:
        logger.info("Retrieving papers from database to establish title mappings...")
        try:
            papers_resp = supabase.table("papers").select("id, title").execute()
            paper_map = {p["id"]: p.get("title", "Untitled") for p in papers_resp.data}
        except Exception as e:
            logger.warning(f"Could not load paper titles: {str(e)}. Defaulting to Untitled.")

    # 3. Limit chunks in audit/test mode to prevent rate-limit delays and save tokens
    is_audit = "audit" in run_id or "test" in run_id
    if is_audit:
        limit_count = 5
        logger.info(f"Audit/Test run detected. Restricting processing to first {limit_count} chunks to bypass rate limits.")
        chunks = chunks[:limit_count]

    # Initialize GroqLLM
    try:
        llm = GroqLLM()
    except Exception as e:
        error_msg = f"Failed to initialize GroqLLM: {str(e)}"
        logger.error(error_msg)
        state["errors"].append(error_msg)
        return state

    # Load thresholds and configurations
    conf_high = getattr(settings, "CODING_CONFIDENCE_HIGH", 0.7)
    conf_reject = getattr(settings, "CODING_CONFIDENCE_REJECT", 0.4)
    batch_size = getattr(settings, "CODING_BATCH_SIZE", 10)
    batch_delay = getattr(settings, "CODING_BATCH_DELAY_SECONDS", 65)

    accepted_codes: List[Dict] = []
    
    # 4. Iterate over chunks and perform open coding
    for idx, c in enumerate(chunks):
        passage_id = c["passage_id"]
        paper_id = c["paper_id"]
        passage_text = c["text"]
        title = paper_map.get(str(paper_id)) or paper_map.get(paper_id) or "Untitled"

        logger.info(f"[{idx+1}/{len(chunks)}] Coding passage '{passage_id}'...")

        # Setup prompts
        user_prompt = CODING_PROMPT.messages[1].prompt.format(title=title, passage_text=passage_text)
        system_prompt = CODING_SYSTEM_PROMPT

        try:
            # Attempt A: Call LLM and parse response
            res_text = llm.call_with_retry(prompt=user_prompt, system_prompt=system_prompt)
            parsed_code = parse_coding_response(res_text)

            if not parsed_code:
                logger.error(f"Unparseable response for chunk '{passage_id}': {res_text[:100]}...")
                continue

            confidence = parsed_code["confidence"]
            code_label = parsed_code["code"]
            logger.info(f"Parsed Code: '{code_label}' (Confidence: {confidence})")

            # Initialize states
            self_consistency_applied = False
            flagged_for_review = False
            candidates = []

            # Check thresholds
            if confidence >= conf_high:
                logger.info("High confidence code. Accepting immediately.")
            elif confidence >= conf_reject:
                # Run self-consistency
                parsed_code, self_consistency_applied, flagged_for_review, candidates = run_self_consistency(
                    llm, title, passage_text, parsed_code
                )
            else:
                logger.warning(f"Low confidence code ({confidence} < {conf_reject}). Routing to human review queue.")
                # Route to human review queue
                try:
                    supabase.table("human_review_queue").insert({
                        "item_type": "code",
                        "item_id": passage_id,
                        "reason": "Low confidence coding",
                        "context": {
                            "chunk_text": passage_text,
                            "verbatim_quote": parsed_code["verbatim_quote"],
                            "code": parsed_code["code"],
                            "confidence": parsed_code["confidence"]
                        },
                        "status": "pending",
                        "run_id": run_id
                    }).execute()
                except Exception as e:
                    logger.error(f"Failed to insert low confidence item to review queue: {str(e)}")
                continue

            # Store in Supabase codes table
            logger.info(f"Writing accepted code '{parsed_code['code']}' to database...")
            code_record = {
                "passage_id": passage_id,
                "paper_id": paper_id,
                "verbatim_quote": parsed_code["verbatim_quote"],
                "code": parsed_code["code"],
                "reasoning": parsed_code["reasoning"],
                "confidence": parsed_code["confidence"],
                "in_vivo": parsed_code["in_vivo"],
                "self_consistency_applied": self_consistency_applied,
                "groundedness_status": "pending",
                "flagged_for_review": flagged_for_review,
                "run_id": run_id
            }

            db_resp = supabase.table("codes").insert(code_record).execute()
            
            # Enrich with Supabase database generated ID
            if db_resp.data:
                code_record["id"] = db_resp.data[0]["id"]
            
            accepted_codes.append(code_record)

            # If self-consistency resulted in a conflict, insert a record in human review queue
            if flagged_for_review:
                logger.info(f"Self-consistency conflict detected. Adding code to review queue...")
                try:
                    supabase.table("human_review_queue").insert({
                        "item_type": "code",
                        "item_id": code_record.get("id") or passage_id,
                        "reason": "Self-consistency conflict",
                        "context": {
                            "chunk_text": passage_text,
                            "verbatim_quote": parsed_code["verbatim_quote"],
                            "code": parsed_code["code"],
                            "confidence": parsed_code["confidence"],
                            "candidates": candidates
                        },
                        "status": "pending",
                        "run_id": run_id
                    }).execute()
                except Exception as e:
                    logger.error(f"Failed to insert self-consistency conflict item to review queue: {str(e)}")

        except Exception as e:
            logger.error(f"CodingAgent failed on passage '{passage_id}': {str(e)}")
            state["errors"].append(f"Passage '{passage_id}' failed: {str(e)}")

        # 5. Batch delay sleep to prevent Groq API rate limits
        # Skip delay if it is the last item or if it is an audit/test run
        if not is_audit and (idx + 1) % batch_size == 0 and (idx + 1) < len(chunks):
            logger.info(f"Batch completed. Sleeping for {batch_delay} seconds to avoid rate limits...")
            time.sleep(batch_delay)

    state["codes"] = accepted_codes
    state["coding_complete"] = True
    logger.info(f"Coding complete. Generated {len(accepted_codes)} codes.")

    return state
