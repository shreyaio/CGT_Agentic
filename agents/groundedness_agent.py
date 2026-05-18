"""
GroundednessAgent: Verifies every code's verbatim quote exists in its source passage,
and runs an LLM entailment check to confirm the code is supported by the passage.
"""

import re
from typing import Dict, Tuple, List, Optional
from difflib import SequenceMatcher

from config import settings
from db.supabase_client import get_client
from utils.logging_utils import get_logger
from graph.state import PipelineState
from models.llm import GroqLLM
from prompts.groundedness_prompts import (
    GROUNDEDNESS_SYSTEM_PROMPT,
    GROUNDEDNESS_USER_PROMPT,
    parse_groundedness_response
)

logger = get_logger("groundedness_agent")

def normalize_text(text: str) -> str:
    """
    Helper to normalize text by converting to lowercase, collapsing whitespace,
    and stripping leading/trailing whitespace.
    """
    if not text:
        return ""
    text = text.lower().strip()
    # Collapse whitespaces
    return " ".join(text.split())

def verify_quote(verbatim_quote: str, passage_text: str) -> Tuple[bool, float]:
    """
    Verifies that the verbatim quote in the code record actually appears (or near-appears)
    in the passage text using a fuzzy match metric (SequenceMatcher ratio).
    """
    if not verbatim_quote or not passage_text:
        return False, 0.0

    norm_quote = normalize_text(verbatim_quote)
    norm_passage = normalize_text(passage_text)

    # Fast direct substring check
    if norm_quote in norm_passage:
        return True, 1.0

    # Otherwise, perform fuzzy mapping search
    # Find the best matching substring block in the passage
    # Since SequenceMatcher(None, a, b).ratio() is global, we search for best window overlap
    # We can approximate window search, or calculate standard SequenceMatcher ratio.
    # The spec specifies:
    # Compute SequenceMatcher(None, normalised_quote, normalised_passage).ratio() or similar.
    # To handle local alignment, let's find the best matching slice of passage:
    quote_len = len(norm_quote)
    if quote_len == 0:
        return False, 0.0

    best_ratio = 0.0
    # Search in a rolling window of passage centered around size of quote
    words_passage = norm_passage.split()
    words_quote = norm_quote.split()
    win_size = len(words_quote)
    
    # Slide a window of size +/- 5 words around quote length
    for i in range(len(words_passage) - win_size + 1):
        window_text = " ".join(words_passage[i:i + win_size])
        ratio = SequenceMatcher(None, norm_quote, window_text).ratio()
        if ratio > best_ratio:
            best_ratio = ratio
        if best_ratio >= 1.0:
            break

    threshold = getattr(settings, "GROUNDEDNESS_QUOTE_FUZZY_THRESHOLD", 0.85)
    return best_ratio >= threshold, best_ratio

def check_entailment(
    llm: GroqLLM,
    passage_text: str,
    code: str,
    reasoning: str
) -> Dict:
    """
    Runs an LLM entailment check with an NLI-style prompt to verify
    if the code is logically supported by the passage.
    """
    user_prompt = GROUNDEDNESS_USER_PROMPT.format(
        passage_text=passage_text,
        code=code,
        reasoning=reasoning
    )
    system_prompt = GROUNDEDNESS_SYSTEM_PROMPT

    try:
        res_text = llm.call_with_retry(prompt=user_prompt, system_prompt=system_prompt)
        logger.info(f"Raw LLM Entailment Response: {res_text}")
        parsed = parse_groundedness_response(res_text)
        if parsed:
            return parsed
        else:
            logger.warning(f"Failed to parse LLM response as valid groundedness JSON: {res_text}")
    except Exception as e:
        logger.error(f"Entailment check LLM call failed: {str(e)}")

    # Fallback in case of parse or invocation failure
    return {
        "entails": False,
        "confidence": 0.0,
        "explanation": "parse_failure"
    }

def groundedness_agent(state: PipelineState) -> PipelineState:
    """
    GroundednessAgent execution node.
    Loads generated codes, verifies quotes and logical entailment,
    logs results to groundedness_log, and updates codes statuses.
    """
    logger.info("========================================")
    logger.info("STARTING GROUNDEDNESS AGENT MODULE (PHASE 4)")
    logger.info("========================================")

    state["current_stage"] = "groundedness"
    run_id = state.get("run_id", "test_run")
    supabase = get_client()

    # 1. Fetch codes to verify
    codes = state.get("codes", [])
    if not codes:
        logger.info(f"No codes in state. Retrieving codes from database for run_id: '{run_id}'...")
        try:
            codes_resp = supabase.table("codes").select("*").eq("run_id", run_id).execute()
            codes = codes_resp.data
        except Exception as e:
            error_msg = f"Failed to retrieve codes from Supabase: {str(e)}"
            logger.error(error_msg)
            state["errors"].append(error_msg)
            return state

    if not codes:
        logger.warning(f"No codes found in database for run_id: '{run_id}'. Skipping groundedness check.")
        state["errors"].append("GroundednessAgent skipped: no codes found.")
        return state

    logger.info(f"Starting verification of {len(codes)} qualitative codes...")

    # Initialize LLM for entailment checks
    try:
        llm = GroqLLM()
    except Exception as e:
        error_msg = f"Failed to initialize GroqLLM in GroundednessAgent: {str(e)}"
        logger.error(error_msg)
        state["errors"].append(error_msg)
        return state

    verified_codes = []
    rejected_codes = []

    quote_thresh = getattr(settings, "GROUNDEDNESS_QUOTE_FUZZY_THRESHOLD", 0.85)
    entail_thresh = getattr(settings, "GROUNDEDNESS_ENTAILMENT_THRESHOLD", 0.65)
    pass_warning_thresh = getattr(settings, "GROUNDEDNESS_PASS_RATE_WARNING", 0.60)

    # 2. Verify each code
    for idx, c in enumerate(codes):
        code_id = c.get("id")
        passage_id = c["passage_id"]
        verbatim_quote = c.get("verbatim_quote", "")
        code_label = c.get("code", "")
        reasoning = c.get("reasoning", "")

        logger.info(f"[{idx+1}/{len(codes)}] Verifying code '{code_label}' for passage '{passage_id}'...")

        # A. Fetch passage text from Supabase
        passage_text = ""
        try:
            chunk_resp = supabase.table("chunks").select("text").eq("passage_id", passage_id).execute()
            if chunk_resp.data:
                passage_text = chunk_resp.data[0]["text"]
        except Exception as e:
            logger.error(f"Failed to fetch chunk text for passage '{passage_id}': {str(e)}")
            state["errors"].append(f"Groundedness check failed on chunk fetch for '{passage_id}'")
            continue

        if not passage_text:
            logger.warning(f"Empty passage text retrieved for passage '{passage_id}'. Rejecting code.")
            rejection_reason = "passage_text_missing"
            c["groundedness_status"] = "rejected"
            rejected_codes.append(c)
            
            # Log and update DB
            try:
                if code_id:
                    supabase.table("groundedness_log").insert({
                        "code_id": code_id,
                        "quote_verified": False,
                        "entailment_result": False,
                        "entailment_confidence": 0.0,
                        "rejection_reason": rejection_reason,
                        "explanation": "Could not find passage text on database.",
                        "final_status": "rejected",
                        "run_id": run_id
                    }).execute()
                    supabase.table("codes").update({"groundedness_status": "rejected"}).eq("id", code_id).execute()
            except Exception as dbe:
                logger.error(f"Failed to write rejection logs to Supabase: {str(dbe)}")
            continue

        # B. Check Step 1: Quote Verification
        quote_ok, quote_ratio = verify_quote(verbatim_quote, passage_text)
        logger.info(f"Step 1 (Quote Verification): {quote_ok} (Overlap ratio: {quote_ratio:.3f})")

        if not quote_ok:
            rejection_reason = "quote_not_in_passage"
            c["groundedness_status"] = "rejected"
            rejected_codes.append(c)
            logger.warning(f"Code '{code_label}' failed quote verification. Quote: \"{verbatim_quote}\"")

            try:
                if code_id:
                    supabase.table("groundedness_log").insert({
                        "code_id": code_id,
                        "quote_verified": False,
                        "entailment_result": False,
                        "entailment_confidence": 0.0,
                        "rejection_reason": rejection_reason,
                        "explanation": f"Verbatim quote fuzzy overlap ({quote_ratio:.2f}) was below threshold ({quote_thresh:.2f}).",
                        "final_status": "rejected",
                        "run_id": run_id
                    }).execute()
                    supabase.table("codes").update({"groundedness_status": "rejected"}).eq("id", code_id).execute()
            except Exception as dbe:
                logger.error(f"Failed to write quote failure logs to Supabase: {str(dbe)}")
            continue

        # C. Check Step 2: Entailment Verification
        entail_res = check_entailment(llm, passage_text, code_label, reasoning)
        entails = entail_res.get("entails", False)
        entail_conf = entail_res.get("confidence", 0.0)
        explanation = entail_res.get("explanation", "")

        logger.info(f"Step 2 (Entailment Check): {entails} (Certainty: {entail_conf:.2f})")

        if entails and entail_conf >= entail_thresh:
            # Code is fully verified!
            c["groundedness_status"] = "verified"
            verified_codes.append(c)
            final_status = "verified"
            rejection_reason = None
            logger.info(f"[VERIFIED] Code '{code_label}' successfully verified.")
        else:
            # Rejection
            c["groundedness_status"] = "rejected"
            rejected_codes.append(c)
            final_status = "rejected"
            rejection_reason = "entailment_check_failed"
            logger.warning(f"[REJECTED] Code '{code_label}' failed entailment check. Reasoning: {explanation}")

        # D. Write to database logs
        try:
            if code_id:
                supabase.table("groundedness_log").insert({
                    "code_id": code_id,
                    "quote_verified": True,
                    "entailment_result": entails,
                    "entailment_confidence": entail_conf,
                    "rejection_reason": rejection_reason,
                    "explanation": explanation,
                    "final_status": final_status,
                    "run_id": run_id
                }).execute()
                
                supabase.table("codes").update({"groundedness_status": final_status}).eq("id", code_id).execute()
        except Exception as dbe:
            logger.error(f"Failed to save groundedness verification log to Supabase: {str(dbe)}")

    # 3. Compute Groundedness Pass Rate
    total_codes = len(codes)
    verified_count = len(verified_codes)
    pass_rate = verified_count / total_codes if total_codes > 0 else 0.0

    logger.info(f"Verification complete. Pass Rate: {pass_rate:.1%} ({verified_count}/{total_codes} codes verified).")

    # Flag pass rate warning if too low
    if pass_rate < pass_warning_thresh:
        warning_msg = f"Groundedness pass rate below threshold: {pass_rate:.1%} (Target: >= {pass_warning_thresh:.1%}). Review prompt design."
        logger.warning(warning_msg)
        state["errors"].append(warning_msg)

    state["verified_codes"] = verified_codes
    state["rejected_codes"] = rejected_codes
    state["groundedness_complete"] = True

    return state
