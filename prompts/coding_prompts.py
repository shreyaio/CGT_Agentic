"""
Prompt templates for open coding (CoT structure and verbatim quote requirements).
"""

import json
import re
from typing import Dict, Optional
from langchain_core.prompts import ChatPromptTemplate

# System prompt for qualitative open coding
CODING_SYSTEM_PROMPT = (
    "You are performing open coding for a Computational Grounded Theory analysis of academic literature. "
    "Your task is to assign a short conceptual code to the passage below. "
    "Follow grounded theory principles:\n"
    "1. Stay close to the language of the text.\n"
    "2. Do not impose theoretical frameworks or pre-defined taxonomies.\n"
    "3. Keep the code short (2 to 6 words).\n"
    "4. Prefer in-vivo phrasing (using the text's own words) where the text itself suggests a natural label.\n\n"
    "Respond strictly in this JSON format:\n"
    "{\n"
    '  "verbatim_quote": "<exact quote of 10 to 25 words from the passage that best supports the code>",\n'
    '  "code": "<your 2-6 word code>",\n'
    '  "reasoning": "<one sentence explaining why this code fits this passage>",\n'
    '  "confidence": <float between 0.0 and 1.0>,\n'
    '  "in_vivo": <true if the code uses words from the text itself, false otherwise>\n'
    "}\n\n"
    "Rules:\n"
    "- verbatim_quote must be an EXACT, verbatim substring from the passage (case-sensitive, no paraphrasing, no edits, no punctuation changes).\n"
    "- code must be a short conceptual phrase (2-6 words).\n"
    "- reasoning must reference only facts from the passage.\n"
    "- if you cannot assign a meaningful code, set confidence below 0.4 and explain why in reasoning."
)

CODING_USER_PROMPT = (
    "Paper title: {title}\n"
    "Passage:\n"
    "---\n"
    "{passage_text}\n"
    "---\n"
)

# Chat prompt template for open coding
CODING_PROMPT = ChatPromptTemplate.from_messages([
    ("system", CODING_SYSTEM_PROMPT),
    ("user", CODING_USER_PROMPT)
])

# System note suffix appended for self-consistency runs
SELF_CONSISTENCY_SYSTEM_NOTE = (
    "\n\nThis is attempt {attempt_num} of 3. Generate your best independent assessment without anchoring to previous attempts."
)

def parse_coding_response(response_text: str) -> Optional[Dict]:
    """
    Parses the JSON response from the LLM, stripping markdown code fences if present.
    Validates that required fields are present and correctly typed.
    """
    if not response_text:
        return None

    # Strip markdown code blocks
    cleaned = response_text.strip()
    if cleaned.startswith("```"):
        # Remove beginning ```json or ```
        cleaned = re.sub(r"^```(?:json)?\n", "", cleaned)
        # Remove ending ```
        cleaned = re.sub(r"\n```$", "", cleaned)
        cleaned = cleaned.strip()

    try:
        data = json.loads(cleaned)
    except Exception:
        return None

    # Validate required fields
    required_fields = ["verbatim_quote", "code", "reasoning", "confidence", "in_vivo"]
    for field in required_fields:
        if field not in data:
            return None

    # Validate data types and format constraints
    if not isinstance(data["verbatim_quote"], str) or not data["verbatim_quote"].strip():
        return None
    if not isinstance(data["code"], str) or not data["code"].strip():
        return None
    if not isinstance(data["reasoning"], str) or not data["reasoning"].strip():
        return None
    try:
        data["confidence"] = float(data["confidence"])
    except (ValueError, TypeError):
        return None
    if not isinstance(data["in_vivo"], bool):
        data["in_vivo"] = bool(data["in_vivo"])

    return data
