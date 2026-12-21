"""
query_expansion_prompts.py — Query expansion template and parse utilities.
"""

import json
import re
from typing import Optional, Dict
from langchain_core.prompts import ChatPromptTemplate

QUERY_EXPANSION_SYSTEM = (
    "You are an expert bibliographic search specialist for academic literature. "
    "Your task is to analyze a raw research query and expand it into a highly precise, structured JSON search specification "
    "designed to maximize search recall on OpenAlex while minimizing corpus contamination. "
    "You must output exactly a JSON object matching the requested schema. Do not output any preamble or conversation."
)

QUERY_EXPANSION_USER = (
    "Raw Research Query: {query}\n\n"

    "You are generating HIGH-PRECISION semantic retrieval topics for academic literature discovery.\n"
    "The retrieval topics MUST remain extremely close to the original research query.\n"
    "Your task is to stay inside the CORE METHODOLOGICAL and THEORETICAL space of the query.\n\n"
    "Preserve the original conceptual meaning and terminology as much as possible.\n\n"

    "IMPORTANT:\n"
    "- Identify the core methodological, theoretical, computational, and analytical components present in the query.\n"
    "- Decompose the query into its underlying methods, tools, frameworks, analytical procedures, and theoretical processes.\n"
    "- Return retrieval terms based on these methodological/tool-level components.\n"
    "- Prefer methods, algorithms, coding procedures, analytical techniques, and computational frameworks.\n"
    "- Avoid application domains unless explicitly mentioned in the query.\n"
    "- Avoid semantic drift aggressively.\n"
    "- Avoid broad AI/ML/NLP expansion unless tightly connected to the query.\n\n"

    "Return a valid JSON object with the following keys:\n\n"

    "1. include_terms\n"
    "- 4-8 highly precise academic terms directly related to the query.\n"
    "- Terms must closely preserve the original research intent.\n\n"

    "2. exclude_terms\n"
    "- Domain-specific concepts indicating semantically unrelated literature.\n"
    "- Exclude fields that may share terminology but differ conceptually.\n\n"

    "3. adjacent_domains\n"
    "- Closely neighboring methodological or analytical areas only.\n"
    "- Keep these highly constrained and semantically relevant.\n\n"

    "4. not_relevant_domains\n"
    "- Fields that may create corpus contamination due to overlapping terminology.\n\n"

    "5. retrieval_topics\n"
    "- Generate 3-5 concise academic retrieval topics.\n"
    "- The FIRST retrieval topic MUST be the original query itself, preserved verbatim.\n"
    "- Topics must remain semantically VERY CLOSE to the original query.\n"
    "- Prefer terminology preservation over creative expansion.\n"
    "- Avoid broad AI/general NLP/general ML topics unless explicitly present in the query.\n\n"

    "Each retrieval topic must contain:\n"
    "- topic: concise semantic retrieval phrase\n"
    "- confidence: float between 0 and 1\n\n"

    "Confidence scoring rules:\n"
    "- 0.90-1.00 = nearly identical to original query intent\n"
    "- 0.75-0.89 = strongly aligned methodological variation\n"
    "- below 0.75 only if still clearly relevant\n\n"

    "IMPORTANT CONSTRAINTS:\n"
    "- retrieval topics must stay tightly coupled to the original query\n"
    "- minimize semantic drift\n"
    "- maximize topical precision\n"
    "- do NOT generate Boolean expressions\n"
    "- do NOT generate OpenAlex syntax\n"
    "- do NOT explain reasoning\n"
    "- output raw JSON only\n\n"
)

QUERY_EXPANSION_PROMPT = ChatPromptTemplate.from_messages([
    ("system", QUERY_EXPANSION_SYSTEM),
    ("user", QUERY_EXPANSION_USER)
])

def parse_query_expansion(response_text: str) -> Optional[Dict]:
    """
    Parses the LLM response, strips markdown fences, parses JSON, and validates keys.
    Returns None on failure.
    """
    if not response_text:
        return None
        
    cleaned = response_text.strip()
    if cleaned.startswith("```"):
        match = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", cleaned)
        if match:
            cleaned = match.group(1).strip()
            
    try:
        data = json.loads(cleaned)
        required_keys = ["include_terms", "exclude_terms", "adjacent_domains", "not_relevant_domains", "retrieval_topics"]
        for key in required_keys:
            if key not in data:
                return None
        return data
    except Exception:
        return None

