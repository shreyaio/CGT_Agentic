"""
prompts/bertopic_coding_prompts.py — Prompt and parser for Stage 4: BERTopic Coding Agent.
"""

import json
import re
from typing import Dict, Any, Optional

BERTOPIC_CODING_PROMPT = """You are an expert qualitative researcher doing computational grounded theory (CGT) coding on academic literature.
You are tasked with labeling a cluster of text passages that have been grouped together by a topic modeling algorithm.

RESEARCH CONTEXT:
Original Research Query: "{query}"

CLUSTER CONTEXT:
- Top c-TF-IDF Representative Words: {top_words}
- KeyBERT Grounded Candidate Keyphrases: {keyphrases}

REPRESENTATIVE PASSAGES FROM THE CLUSTER:
{passages}

YOUR TASK:
1. Review the representative passages, representative words, and grounded candidate keyphrases carefully.
2. Select or refine the single best 2-6 word qualitative "code" that captures the core phenomenon in this cluster.
   - Prefer in-vivo phrases (exact wordings used in the passages) if they are highly descriptive.
   - You can refine or select one of the KeyBERT candidate keyphrases if it is excellent.
3. Identify a verbatim quote from one of the provided passages that directly supports this code. The quote MUST match exactly, character-for-character, punctuation-for-punctuation.
4. Provide a brief reasoning (one sentence) for this code assignment.
5. Provide a confidence score (0.0 to 1.0) indicating how well this code represents the passages.
6. Generate a Grounded Theory Cluster Memo with the following fields:
   - cluster_label: 2-5 words descriptive label of the cluster
   - purpose: what is the purpose of this cluster / what is it describing?
   - key_themes: list of major themes found in the cluster (2-4 themes)
   - representative_code: the selected code itself
   - methodology_note: notes on research designs or methods described (if any)
   - boundary_note: notes on what is OUTSIDE the scope of this cluster
   - coherence_note: how cohesive/homogeneous are the passages in this cluster?
   - phase_in_gt: the phase of grounded theory this relates to (open coding, axial coding, selective coding)

RESPONSE FORMAT:
You MUST respond with a single, valid JSON object matching the schema below. Do not wrap the JSON in markdown code blocks or add any other text outside the JSON.

{{
  "code": "selected 2-6 word qualitative code",
  "verbatim_quote": "exact verbatim quote from one of the representative passages",
  "reasoning": "Brief one sentence explaining why this code fits.",
  "confidence": 0.95,
  "in_vivo": true,
  "memo": {{
    "cluster_label": "descriptive label",
    "purpose": "brief explanation",
    "key_themes": ["theme 1", "theme 2"],
    "representative_code": "selected code",
    "methodology_note": "method details if any",
    "boundary_note": "what is excluded",
    "coherence_note": "cluster coherence assessment",
    "phase_in_gt": "axial coding"
  }}
}}
"""

def parse_bertopic_coding_response(text: str) -> Optional[Dict[str, Any]]:
    """
    Cleans and parses the JSON response from the LLM for BERTopic coding.
    """
    text = text.strip()
    
    # Try finding JSON within markdown code block
    json_match = re.search(r'```json\s*(.*?)\s*```', text, re.DOTALL)
    if json_match:
        json_str = json_match.group(1).strip()
    else:
        # Fallback to searching first { to last }
        start_idx = text.find('{')
        end_idx = text.rfind('}')
        if start_idx != -1 and end_idx != -1:
            json_str = text[start_idx:end_idx+1]
        else:
            json_str = text
            
    try:
        data = json.loads(json_str)
        required_keys = ["code", "verbatim_quote", "reasoning", "confidence", "in_vivo", "memo"]
        for key in required_keys:
            if key not in data:
                return None
        return data
    except Exception:
        return None
