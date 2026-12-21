"""
Prompt templates for Neo4j relational edge labelling from cluster metadata pairs.
"""

import json
from typing import Dict, Optional
from utils.logging_utils import get_logger

logger = get_logger("prompts.relational_prompts")

RELATIONAL_SYSTEM_PROMPT = """You are analyzing relationships between themes/categories discovered during a qualitative Computational Grounded Theory (CGT) study of academic literature.

Your task is to identify and label the conceptual relationship between two categories (Cluster A and Cluster B).
Review their labels, themes, and representative codes, then determine the nature and direction of their relationship.

You must select the relationship type from this fixed list:
{relation_types}

Select the single best-fitting type. If none fit precisely, select the closest and note the mismatch in 'relation_note'.

Respond in this exact JSON format (ensure valid JSON, do not include markdown code fences in your raw response):
{{
  "relationship": "<one of the types from the list above>",
  "relation_note": "one sentence explaining why this type was chosen, or noting any mismatch",
  "strength": 0.0-1.0,
  "direction": "A_to_B | B_to_A | bidirectional",
  "tension_note": "<only present if is_tension_edge is true>"
}}

Rules:
1. Be highly objective and ground your decision strictly in the category themes and representative codes.
2. Ensure the JSON is completely valid and can be loaded directly.
"""

RELATIONAL_USER_PROMPT = """We have identified two thematic clusters/categories in a Grounded Theory analysis of literature on: "{query}"

Category/Cluster A:
- Label: "{cluster_a_label}"
- Key Themes: {cluster_a_themes}
- Representative Code: "{cluster_a_rep_code}"

Category/Cluster B:
- Label: "{cluster_b_label}"
- Key Themes: {cluster_b_themes}
- Representative Code: "{cluster_b_rep_code}"

{tension_note}

Analyze these two categories and output their relationship label, confidence, and direction.
"""

def parse_relational_response(response_text: str) -> Optional[Dict]:
    """
    Strips markdown code fences if present and attempts to parse the LLM's JSON response.
    Returns the parsed dict if valid and contains all required fields, else None.
    """
    if not response_text:
        return None
        
    text = response_text.strip()
    # Strip markdown fences if present
    if text.startswith("```"):
        # Remove opening fence
        lines = text.splitlines()
        if lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        text = "\n".join(lines).strip()
    
    try:
        data = json.loads(text)
        required_fields = ["relationship", "relation_note", "strength"]
        for f in required_fields:
            if f not in data:
                logger.warning(f"Parsed JSON is missing required field: '{f}'")
                return None
        return data
    except Exception as e:
        logger.error(f"Failed to parse relational JSON response: {str(e)}. Raw text: {response_text}")
        return None
