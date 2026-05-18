# CGT Multi-Agent Pipeline — Architecture & Workflow Plan
## Phase 1 (MVP): Computational Grounded Theory Research System

**Author:** Shreya Shah, SPIT — May 2026
**Document Type:** System Architecture & Workflow Plan — Single Source of Truth
**Scope:** Phase 1 MVP — Sufficient to demonstrate multi-agent CGT outperforms baseline methods
**Version:** 1.0

---

## 0. How to Read This Document

This document is the authoritative specification for building the Phase 1 MVP of the CGT multi-agent pipeline. It is written to be read by a developer agent or a human developer with no other context. Every architectural decision here has a reason tied to research accuracy, and that reason is stated. This document is deliberately not a rigid blueprint — it gives the system room to handle messiness in real academic text, outliers, and partial data. Rules are constraints on correctness, not bureaucratic rigidity.

When this document says **"required"**, it means the system will produce invalid research output without it. When it says **"recommended"**, it means it is best practice that should be followed unless there is a documented reason not to. When it says **"optional in Phase 1"**, it means it is designed to be added in Phase 2 without refactoring the Phase 1 codebase.

---

## 1. Purpose, Research Goal, and Phase 1 Scope

### 1.1 What This System Is

This is a research-grade Computational Grounded Theory (CGT) pipeline built to demonstrate that a structured multi-agent AI framework can perform qualitative analysis — specifically open coding and semantic clustering of academic literature — with measurably higher accuracy than existing methods. The three comparison baselines are:

1. Traditional CGT: TF-IDF vectorisation + K-means clustering with no agent layer
2. Embedding baseline: Standard SBERT embeddings + HDBSCAN with no grounding or reasoning
3. Simple agentic baseline: Single LLM call for coding with no groundedness verification

This system is Baseline 4. It is the one with the multi-agent structure, SPECTER2 domain embeddings, chain-of-thought coding, and explicit groundedness verification. Every design choice that makes this system more complex than Baseline 2 or 3 must directly contribute to a measurable accuracy improvement.

### 1.2 What Phase 1 Is Not

Phase 1 does not implement metacognitive monitoring, saturation detection loops, contradiction retrieval, recursive orchestration, advanced relational KG construction, or full validation agents. These are defined in the full system plan and will be Phase 2. The Phase 1 codebase is structured so that every one of those components can be added as a new LangGraph node without refactoring what already exists.

### 1.3 The Research Claim Phase 1 Must Support

Phase 1 must produce enough evidence to support this specific claim: *"A multi-agent pipeline using domain-specific embeddings, structured chain-of-thought coding, and explicit groundedness verification produces more semantically coherent and traceable qualitative codes and clusters than TF-IDF, embedding-only, or ungrounded LLM baselines applied to the same corpus."*

The evidence is: cluster coherence scores, inter-cluster distance, code-to-passage traceability rate, and a small human-annotated spot-check sample used to estimate code validity. These are computed in the evaluation module.

### 1.4 Corpus Size and Free Tier Constraints

The target corpus is **30 to 40 academic papers** per research query. This is not arbitrary — it is calibrated to:
- Supabase free tier: 500MB storage, 50MB database, pgvector supported
- Neo4j AuraDB free tier: 200k nodes, 400k relationships, 1 database instance
- Groq free tier: ~6,000 tokens/minute on Llama 3 models
- HuggingFace Inference API free tier: rate-limited but sufficient for SPECTER2 batch embedding
- DOAJ API: no rate limit documented but conservative batching applied

If a query returns more than 40 papers from OpenAlex, the IngestAgent selects the top 40 by citation count combined with recency (post-2018). The selection logic is explicit and logged so it is reproducible.

---

## 2. Technology Stack

Everything here is free-tier. No paid services. No exceptions in Phase 1.

| Component | Technology | Rationale |
|---|---|---|
| Orchestration | LangGraph (StateGraph) | Stateful, cyclable, checkpointable agent graph |
| LLM calls | Groq API — `llama-3.3-70b-versatile` | Free tier, fast inference, strong reasoning |
| Embeddings | SPECTER2 via HuggingFace `allenai/specter2` | Academic domain fine-tuning, citation-graph training |
| Vector store | Supabase pgvector | Free tier, integrated with main DB |
| Relational DB | Supabase (PostgreSQL) | Free tier, structured metadata storage |
| Knowledge Graph | Neo4j AuraDB free | Persistent graph, Cypher queries |
| Clustering | `hdbscan` + `umap-learn` Python packages | Noise-tolerant, no forced cluster assignment |
| Soft clustering | `scikit-learn` GaussianMixture | For oversized-cluster splitting only |
| PDF parsing | `pymupdf` (fitz) | Fast, reliable PDF text extraction |
| Chunking | LangChain `RecursiveCharacterTextSplitter` | Sentence-boundary-aware splitting |
| Framework | LangChain + LangGraph | Tool abstraction, prompt templates, state management |
| Visualisation | `matplotlib`, `seaborn`, `plotly`, `umap-learn` | Cluster plots, embedding projections |
| Human review | Simple CLI interface | Phase 1: command line is sufficient |
| Environment | Python 3.11+, `.env` for secrets | Standard |

**On the LLM choice:** `llama-3.3-70b-versatile` is the recommended free model on Groq as of mid-2026. If this model is unavailable, fall back to `llama-3.1-70b-versatile` or `mixtral-8x7b-32768`. The fallback chain is defined in `models/llm.py` and is tried automatically. The system does not hard-fail on a model being unavailable.

**On SPECTER2:** This is the critical accuracy differentiator. SPECTER2 is trained on the Semantic Scholar Open Research Corpus using citation relationships as a training signal. Two papers that are thematically related in an academic sense will have high cosine similarity in SPECTER2 space even if they use different terminology. General SBERT (`all-MiniLM-L6`) does not have this property for academic text. This single choice is what makes the clustering in this system more semantically meaningful than the embedding baseline.

---

## 3. Directory Structure

The structure is fixed. Files go where they are specified. No improvising on file placement.

```
cgt_pipeline/
│
├── agents/
│   ├── __init__.py
│   ├── ingest_agent.py          # OpenAlex + DOAJ fetching, PDF download
│   ├── sensing_agent.py         # Chunking, SPECTER2 embedding, vector store write
│   ├── coding_agent.py          # Chain-of-thought open coding, self-consistency
│   ├── groundedness_agent.py    # NLI faithfulness verification per code
│   ├── clustering_agent.py      # UMAP + HDBSCAN + GMM fallback, memo generation
│   └── relational_agent.py      # Simple Neo4j KG from clusters (Phase 1 scope)
│
├── graph/
│   ├── __init__.py
│   ├── pipeline.py              # LangGraph StateGraph, node wiring, edge conditions
│   └── state.py                 # Shared TypedDict state definition
│
├── prompts/
│   ├── __init__.py
│   ├── coding_prompts.py        # Open coding prompt templates
│   ├── groundedness_prompts.py  # Faithfulness verification prompts
│   ├── clustering_prompts.py    # Cluster memo prompts
│   └── relational_prompts.py   # KG edge label prompts
│
├── db/
│   ├── __init__.py
│   ├── supabase_client.py       # Shared Supabase client, connection management
│   ├── neo4j_client.py          # Neo4j AuraDB connection, query helpers
│   └── schema.sql               # Full DDL — run once to set up Supabase
│
├── models/
│   ├── __init__.py
│   ├── embeddings.py            # SPECTER2 loader, embed_texts(), embed_batch()
│   └── llm.py                   # Groq client wrapper, retry, rate-limit backoff
│
├── retrieval/
│   ├── __init__.py
│   └── rag.py                   # Top-k relevant chunk retrieval for grounding
│
├── human_loop/
│   ├── __init__.py
│   └── review_cli.py            # CLI to display and adjudicate human review queue
│
├── data/
│   ├── fulltext/                # Downloaded DOAJ PDFs (gitignored)
│   └── exports/                 # Cluster reports, KG exports, evaluation outputs
│
├── config/
│   └── settings.py              # All thresholds, batch sizes, model names — centralised
│
├── utils/
│   ├── __init__.py
│   ├── chunking.py              # Chunking config and helpers
│   ├── pdf_parser.py            # PDF text extraction wrapper
│   ├── logging_utils.py         # Structured per-agent logging
│   └── fallback.py              # Error handling, retry, graceful degradation
│
├── evaluation/
│   ├── __init__.py
│   ├── baseline_tfidf.py        # Baseline 1: TF-IDF + K-means
│   ├── baseline_embeddings.py   # Baseline 2: SBERT + HDBSCAN
│   ├── baseline_single_agent.py # Baseline 3: single LLM coding, no groundedness
│   └── metrics.py               # Shared metrics: coherence, κ analogue, traceability
│
├── tests/
│   ├── test_ingest.py           # Test + visualise IngestAgent output
│   ├── test_sensing.py          # Test + visualise embeddings, chunk distribution
│   ├── test_coding.py           # Test + visualise coding output, confidence dist.
│   ├── test_groundedness.py     # Test + visualise faithfulness score distribution
│   ├── test_clustering.py       # Test + visualise clusters (UMAP plot, dendrogram)
│   └── test_relational.py       # Test + visualise Neo4j KG structure
│
├── notebooks/
│   └── phase1_analysis.ipynb    # Exploratory analysis, end-to-end result inspection
│
├── main.py                      # Entry point: takes query, runs full pipeline
├── .env                         # API keys — never committed
├── .env.example                 # Template for .env
├── requirements.txt
└── README.md
```

### 3.1 The `tests/` Directory Is Not Optional

Every agent has a corresponding test script. These are not unit tests in the traditional sense — they are **inspection scripts** that a researcher can run after each agent completes to see what the agent actually produced. Each test script must:

- Print a human-readable summary of the agent's output
- Produce at least one visual (plot saved to `data/exports/`)
- Flag anomalies (empty outputs, low-confidence distributions, suspiciously large clusters)
- Be runnable independently against data already in Supabase — they do not re-run the pipeline

The purpose is to make the system interpretable at each stage. In CGT research, you cannot just trust the output — you need to see inside it.

---

## 4. LangGraph State

The shared state is the connective tissue of the pipeline. All agents read from and write to this state object. It is defined once in `graph/state.py` and imported everywhere.

```python
from typing import TypedDict, List, Dict, Optional, Any

class PipelineState(TypedDict):
    # Input
    query: str                        # Research query string
    query_tag: str                    # Short label for this run (used in DB)
    
    # Ingest stage
    papers: List[Dict]                # List of paper metadata dicts from OpenAlex/DOAJ
    paper_ids: List[str]              # Supabase paper IDs after insertion
    
    # Sensing stage
    chunks_embedded: bool             # Flag: embeddings stored in Supabase
    chunk_count: int                  # Total chunks processed
    
    # Coding stage
    codes: List[Dict]                 # List of code dicts: {passage_id, code, quote, reasoning, confidence}
    coding_complete: bool
    
    # Groundedness stage
    verified_codes: List[Dict]        # Codes that passed groundedness check
    rejected_codes: List[Dict]        # Codes that failed — logged, not discarded entirely
    groundedness_complete: bool
    
    # Clustering stage
    clusters: List[Dict]              # Cluster dicts: {cluster_id, label, members, coherence, memo}
    noise_codes: List[Dict]           # Codes HDBSCAN assigned to noise (-1)
    clustering_complete: bool
    
    # Relational stage
    kg_nodes: List[str]               # Cluster IDs written to Neo4j
    kg_edges: List[Dict]              # Edges written: {source, target, relation, confidence}
    relational_complete: bool
    
    # Human review queue
    human_review_queue: List[Dict]    # Items needing human attention
    
    # Pipeline control
    current_stage: str                # For logging and resume
    errors: List[str]                 # Non-fatal errors logged here
    run_id: str                       # Unique ID for this pipeline run
```

**Design note:** The state is deliberately permissive. Agents write to it; they do not fail if a field they expect is empty — they log the issue and handle gracefully. The `errors` list accumulates non-fatal issues without stopping the pipeline. Fatal errors (e.g. Supabase unreachable) raise exceptions that LangGraph catches and logs.

---

## 5. Agent Specifications

### 5.1 IngestAgent

**File:** `agents/ingest_agent.py`
**Purpose:** Fetch academic papers for a given research query from OpenAlex and DOAJ, download full-text PDFs where available, and store all metadata in Supabase.
**Inputs:** `state["query"]`, `state["query_tag"]`
**Outputs:** `state["papers"]`, `state["paper_ids"]`

#### OpenAlex Fetching

OpenAlex is the primary source. The API endpoint is `https://api.openalex.org/works`. The following fields are requested for each paper:

- `id`, `doi`, `title`, `display_name`
- `abstract_inverted_index` (must be reconstructed to plain text — OpenAlex returns this as an inverted index dict)
- `publication_year`, `cited_by_count`
- `authorships` (author names, institutions)
- `primary_location` (journal, source name, open_access URL)
- `open_access` (is_oa, oa_url, is_in_doaj)
- `concepts` (topic labels with relevance scores — top 5)
- `keywords` (where available)
- `referenced_works` count
- `language`

The query is sent as a keyword search against the title and abstract fields. Filters applied: `publication_year:>2017`, `language:en`. Results sorted by `cited_by_count:desc`. Up to 40 papers retrieved per query.

**Abstract reconstruction:** OpenAlex returns abstracts as inverted index dicts (`{"word": [positions]}`). This must be reconstructed to a readable string. This reconstruction is a utility function in `utils/chunking.py` and is tested explicitly.

**Selection when over 40 results:** Apply a composite rank score: `0.6 * normalised_citation_count + 0.4 * normalised_recency_score`. Take top 40. Log the selection logic and cutoff score to the run metadata.

#### DOAJ Fetching

If `is_in_doaj` is True for a paper in the OpenAlex results, the IngestAgent calls the DOAJ API to retrieve the full-text URL. DOAJ API endpoint: `https://doaj.org/api/search/articles/{doi}`.

If a full-text PDF URL is found:
- Download the PDF to `data/fulltext/{doi_sanitised}.pdf`
- Log the local path in the paper record
- If download fails for any reason (HTTP error, timeout, malformed PDF): log `fulltext_status: "download_failed"`, continue with abstract only, do not hard-fail

If `is_in_doaj` is False or DOAJ returns no result: set `fulltext_status: "abstract_only"`. The system proceeds with abstract text. Roughly 40–60% of OpenAlex results will have DOAJ full text; the rest use abstracts. Both are valid inputs for this pipeline.

#### Supabase Write

Each paper is inserted into the `papers` table. If a paper with the same `openalex_id` already exists (from a previous run), it is skipped (upsert by `openalex_id`). The `query_tag` field links papers to the research query that retrieved them, enabling multi-query runs.

#### Human Intervention Point 1

After IngestAgent completes, the pipeline pauses and prints a summary table: paper titles, years, citation counts, fulltext availability. The researcher sees the corpus before any processing begins. They can:
- Accept and continue
- Flag specific paper IDs to exclude (entered as comma-separated IDs in CLI)
- Re-run with a different query

This is not optional. The researcher must confirm the corpus before coding begins. This is standard CGT practice.

#### Error Handling

- OpenAlex API unreachable: retry 3 times with exponential backoff, then raise fatal error
- Individual paper fetch fails: skip, log to `state["errors"]`, continue
- DOAJ download fails: log, continue with abstract
- Supabase write fails: retry once, log error, continue (paper may be missing from DB but still in state)

---

### 5.2 SensingAgent

**File:** `agents/sensing_agent.py`
**Purpose:** Process the ingested corpus into embedded chunks stored in Supabase pgvector. This is the foundation on which all downstream retrieval and coding depends.
**Inputs:** `state["papers"]`, `state["paper_ids"]`
**Outputs:** `state["chunks_embedded"]`, `state["chunk_count"]`

#### Text Source Priority

For each paper:
1. If `fulltext_status: "downloaded"` → extract text from PDF using `pymupdf`, clean it (remove headers, footers, reference section heuristically by detecting "References" heading near end)
2. Else → use reconstructed abstract + title + keywords concatenated as the text

Full-text papers get richer chunk coverage. Abstract-only papers contribute shorter, denser representations. Both are valid. The system does not treat these differently downstream — the chunk is the unit of analysis regardless of source.

#### Chunking Strategy

Chunking is done with `RecursiveCharacterTextSplitter`. Settings:
- `chunk_size`: 400 tokens (roughly 300 words) — sized to hold a coherent academic argument
- `chunk_overlap`: 80 tokens — preserves context across chunk boundaries
- Separators: `["\n\n", "\n", ". ", " ", ""]` — tries to split at paragraph, then sentence, then word

Each chunk is assigned a `passage_id` in format `{paper_id}_{chunk_index}`. This ID is the primary key for everything downstream — codes, groundedness records, KG references all trace back to a `passage_id`.

**Why 400 tokens:** Too small (< 150 tokens) and chunks lose argumentative context. Too large (> 600 tokens) and the embedding averages over too much, losing specificity. 400 is the empirically recommended size for SPECTER2 as reported in the allenai documentation.

#### SPECTER2 Embedding

All chunks are embedded using `allenai/specter2` from HuggingFace. The model is loaded once per run using `models/embeddings.py` and kept in memory. Batch size: 16 chunks per embedding call (tuned for the HuggingFace free inference rate limits).

Output: 768-dimensional float vector per chunk. Stored in Supabase `chunks` table alongside the text, paper_id, passage_id.

If HuggingFace Inference API is rate-limited: back off 60 seconds and retry. If unavailable for > 5 minutes: fall back to `sentence-transformers/all-MiniLM-L6-v2` for that batch and log the fallback. This is important to flag in research reporting — any chunks embedded with the fallback model are flagged in the DB (`embedding_model` column) so they can be identified in analysis.

#### What SensingAgent Does Not Do

It does not score salience, it does not flag outliers, it does not select which passages to code. That was deliberately removed from Phase 1 to reduce complexity. All chunks are passed to CodingAgent, which samples from them. Salience detection is Phase 2.

---

### 5.3 CodingAgent

**File:** `agents/coding_agent.py`
**Purpose:** Perform open coding on corpus passages using structured chain-of-thought prompting. Produce grounded, in-vivo codes that are close to the language of the source text.
**Inputs:** `state["chunk_count"]`, Supabase `chunks` table
**Outputs:** `state["codes"]`

#### What Open Coding Means Here

In Grounded Theory, open coding is the initial process of labelling raw data with short conceptual names. The coder reads a passage and assigns a word or short phrase that captures what the passage is about conceptually — not what the researcher thinks in theory, but what the data itself suggests. In-vivo coding means using the data's own language where possible.

The CodingAgent replicates this. It does not impose a predefined codebook. Codes emerge from the text.

#### Passage Selection Strategy

Not all chunks need to be coded. For 30–40 papers with full-text, there could be 500–1500 chunks. Coding all of them would be slow and redundant. The selection strategy:

1. Take all abstract-derived chunks (these are always coded — they are the author's own summary)
2. From full-text chunks: retrieve the top-k most semantically unique chunks per paper using a diversity sampling approach — embed all chunks for the paper, compute pairwise cosine similarity, select the subset with lowest mean pairwise similarity (maximally diverse). k = min(15, total_chunks_for_paper)

This gives roughly 15–25 coded passages per paper, 450–750 across the full corpus. This is manageable with Groq rate limits and sufficient for meaningful coding.

#### Prompt Design

All prompts are in `prompts/coding_prompts.py`. The coding prompt is a structured template:

```
SYSTEM:
You are performing open coding for a Computational Grounded Theory analysis of academic literature. Your task is to assign a short conceptual code to the passage below. Follow grounded theory principles: stay close to the language of the text, do not impose theoretical frameworks, keep codes short (2-6 words), and prefer in-vivo phrasing where the text itself suggests a natural label.

USER:
Paper title: {title}
Passage:
---
{passage_text}
---

Respond in this exact JSON format:
{{
  "verbatim_quote": "<exact quote of 10-25 words from the passage that best supports the code>",
  "code": "<your 2-6 word code>",
  "reasoning": "<one sentence explaining why this code fits this passage>",
  "confidence": <float between 0.0 and 1.0>,
  "in_vivo": <true if the code uses words from the text itself, false otherwise>
}}

Rules:
- verbatim_quote must be a direct copy of text from the passage, no paraphrasing
- code must be 2-6 words
- reasoning must reference the passage, not external knowledge
- if you cannot assign a meaningful code, set confidence below 0.4 and explain in reasoning
```

**Why this prompt structure:** The `verbatim_quote` field is the groundedness anchor. By forcing the model to produce it first, the reasoning and code are generated in the context of having just identified a specific textual anchor. This is the chain-of-thought mechanism — not a general reasoning chain, but a source-first chain that reduces hallucination by grounding the generation in the actual text.

#### Self-Consistency

For passages where the initial coding confidence is between 0.4 and 0.7, the CodingAgent runs 2 additional independent calls (k=3 total, temperature varied: 0.3, 0.5, 0.7). The final code is selected by majority vote on the code string after simple normalisation (lowercase, strip punctuation). If all three differ, the code with the highest individual confidence is kept and the passage is added to the human review queue with all three candidates shown.

For passages with initial confidence >= 0.7: accept on first call, no retry.
For passages with initial confidence < 0.4: flag as low-confidence, add to human review queue, do not retry (the passage may be genuinely ambiguous or uninformative).

#### Output Schema

Each code record written to Supabase `codes` table and to `state["codes"]`:

```json
{
  "passage_id": "paper_001_chunk_003",
  "paper_id": "paper_001",
  "verbatim_quote": "...",
  "code": "iterative theory refinement",
  "reasoning": "...",
  "confidence": 0.82,
  "in_vivo": true,
  "coding_run": 1,
  "self_consistency_applied": false,
  "flagged_for_review": false
}
```

#### Rate Limit Management

Groq free tier: ~6000 tokens/minute. Each coding call is roughly 400-600 tokens. That is ~10-15 calls/minute safely. For 600 passages at ~12 calls/minute: approximately 50 minutes for a full run. The system batches calls in groups of 10 with a 60-second sleep between batches. This is configurable in `config/settings.py` via `CODING_BATCH_SIZE` and `CODING_BATCH_DELAY_SECONDS`.

---

### 5.4 GroundednessAgent

**File:** `agents/groundedness_agent.py`
**Purpose:** Verify that every code produced by CodingAgent is genuinely supported by the passage it was drawn from. This is the single most important accuracy differentiator over the baseline methods.
**Inputs:** `state["codes"]`
**Outputs:** `state["verified_codes"]`, `state["rejected_codes"]`

#### Why This Agent Exists

LLMs can generate codes that sound plausible but are not traceable to the source passage. In Grounded Theory, this is a disqualifier: every code must be grounded in data. In the comparison baselines, there is no mechanism to check this. The GroundednessAgent is the mechanism. It is what makes the accuracy claim defensible.

A code that is "semantically related" to a passage but not actually supported by it is worse than no code at all — it introduces theoretical contamination. This agent removes those.

#### Verification Method

The GroundednessAgent uses a two-step verification:

**Step 1 — Quote verification:** Check that the `verbatim_quote` in the code record actually appears (or near-appears) in the `passage_text`. This is a simple string containment check with fuzzy matching (SequenceMatcher ratio > 0.85 to handle tokenisation differences). If the quote does not exist in the passage: immediate rejection, `rejection_reason: "quote_not_in_passage"`. This catches cases where the model fabricated a quote.

**Step 2 — Entailment check:** Call Groq with an NLI-style prompt:

```
Given this passage:
---
{passage_text}
---
And this code: "{code}"
And this reasoning: "{reasoning}"

Does the passage directly support this code? 
Answer YES only if the code is entailed by the passage text itself.
Answer NO if the code introduces ideas not present in the passage.
Respond with exactly: {"entails": true/false, "confidence": float, "explanation": "one sentence"}
```

If `entails: false` or confidence < 0.65: the code is moved to `rejected_codes`. It is logged in `groundedness_log` with the explanation. It is not silently discarded — rejected codes are available for analysis (they may reveal systematic patterns in where the CodingAgent fails, which is itself a research finding).

Codes that pass both steps are `verified_codes`. The expected pass rate in a well-functioning system is 75–90%. If the pass rate drops below 60%, this indicates a prompting problem and the pipeline logs a warning to `state["errors"]` and surfaces it to the researcher.

#### Output Written to Supabase

`groundedness_log` table entry per code:
```json
{
  "code_id": "...",
  "quote_verified": true,
  "entailment_result": true,
  "entailment_confidence": 0.88,
  "explanation": "...",
  "final_status": "verified"
}
```

The `codes` table is updated with `groundedness_status: "verified" | "rejected"`.

#### What GroundednessAgent Does Not Do

It does not re-generate codes for rejected passages. In Phase 1, a rejection is a rejection. Re-generation with stricter prompting is Phase 2 (the feedback loop). The rejected codes are stored for analysis. The system moves forward with verified codes only.

---

### 5.5 ClusteringAgent

**File:** `agents/clustering_agent.py`
**Purpose:** Group verified codes into semantically coherent categories using UMAP dimensionality reduction followed by HDBSCAN clustering. Generate a structured memo per cluster. Handle the oversized-cluster problem.
**Inputs:** `state["verified_codes"]`
**Outputs:** `state["clusters"]`, `state["noise_codes"]`

#### The Clustering Problem in CGT

Standard clustering on codes fails for two reasons specific to GT:

1. **The semantic poverty problem:** Short codes (2-6 words) have sparse feature representations in TF-IDF space. This is why TF-IDF + K-means (Baseline 1) performs poorly. SPECTER2 embeddings of the full passage give rich representations, and the code inherits the passage's embedding rather than being embedded standalone.

2. **The giant-cluster problem:** In practice, academic text on a focused topic will have many codes that are variations on the same central theme. HDBSCAN will correctly identify this as a dense region — but one cluster with 60% of all codes is not analytically useful. This needs to be handled explicitly.

#### Embedding Strategy for Codes

Codes are not embedded directly (2-6 words is too sparse for meaningful embedding). Instead, each code is represented by the embedding of its source passage. The code *inherits* the SPECTER2 embedding of the chunk it was drawn from. This is retrieved from Supabase pgvector by `passage_id`. This is what makes the clustering semantically meaningful — clusters form around discourse regions in the paper space, not around superficial word overlap in the codes themselves.

#### UMAP Reduction

Before HDBSCAN, reduce embeddings from 768 dimensions to 2D for visualisation and to ~20D for clustering input. Two separate UMAP runs:
- **2D UMAP** (`n_components=2`): used only for visualisation
- **20D UMAP** (`n_components=20`): used as input to HDBSCAN

Settings for 20D UMAP:
- `n_neighbors`: 10 (smaller neighbourhood for more local structure — appropriate for academic text where topic distinctions are fine-grained)
- `min_dist`: 0.1
- `metric`: 'cosine'
- `random_state`: 42 (reproducibility)

If the corpus is very small (< 50 verified codes): reduce to 10D instead of 20D to avoid overfitting the UMAP.

#### HDBSCAN Clustering

HDBSCAN settings:
- `min_cluster_size`: max(3, int(len(codes) * 0.04)) — at least 3 codes per cluster, at least 4% of total
- `min_samples`: 2
- `metric`: 'euclidean' (applied to the 20D UMAP output)
- `cluster_selection_method`: 'eom' (excess of mass — more conservative, produces fewer, denser clusters)

HDBSCAN assigns -1 to noise points. Noise codes (those not assigned to any cluster) are stored in `state["noise_codes"]`. They are not discarded — they are logged and available in the test inspection script. A high noise rate (> 30% of codes) suggests either the coding was too diverse or the corpus is too heterogeneous, and is flagged in `state["errors"]`.

#### The Oversized-Cluster Handling

After initial HDBSCAN, check if any cluster contains more than 35% of all verified codes. If yes:

1. Extract only the codes from that cluster
2. Re-run UMAP + HDBSCAN internally on just that subset with tighter settings (`min_cluster_size` reduced to 2)
3. If HDBSCAN still produces one cluster: apply GMM with `n_components=3`, `covariance_type='full'`. Take the top-probability assignment per code (not soft assignment in Phase 1 — hard assignment from argmax)
4. The resulting sub-clusters are labelled as child clusters of the original oversized cluster and added to the main cluster list

This is applied at most once per oversized cluster, not recursively. The Phase 1 system is not trying to perfectly resolve all clustering ambiguity — it is trying to prevent trivially uninformative results.

#### Cluster Memo Generation

For each cluster, the ClusteringAgent generates a structured memo via Groq. The memo is not a paragraph — it is a key-value JSON object. Prompt in `prompts/clustering_prompts.py`:

```
You are summarising a cluster of qualitative codes from a Computational Grounded Theory analysis of academic literature.

Cluster members (codes and their source passages):
{code_list_with_passages}

Generate a structured cluster memo in this exact JSON format:
{{
  "cluster_label": "<2-4 word label for this cluster>",
  "purpose": "<what conceptual territory does this cluster cover>",
  "key_themes": ["<theme 1>", "<theme 2>", "<theme 3>"],
  "representative_code": "<the single most representative code from the list above>",
  "methodology_note": "<what analytical method or process do these codes point to>",
  "boundary_note": "<what would NOT belong in this cluster — define the boundary>",
  "coherence_note": "<how well do these codes hang together, and what creates tension within the cluster>",
  "phase_in_gt": "<which GT phase does this cluster primarily relate to: open_coding, axial_coding, selective_coding, or mixed>"
}}
```

The `boundary_note` field is particularly important for research — it is what allows comparison between clusters and prevents semantic blurring.

Cluster coherence score is computed as the mean pairwise cosine similarity of all code embeddings (passage embeddings) in the cluster. This is stored in Supabase `clusters` table and reported in the test script.

**Human Intervention Point 2:** Clusters with coherence score < 0.45 or with fewer than 3 members are added to the human review queue with the full list of member codes shown. The researcher can: accept as-is, merge into another cluster, or flag as noise. The pipeline continues with or without this intervention — but the flag is preserved in the DB.

---

### 5.6 RelationalAgent (Phase 1 Scope)

**File:** `agents/relational_agent.py`
**Purpose:** Build a minimal but real knowledge graph in Neo4j where nodes are clusters and edges represent named relationships between them. This is the CGT axial coding analogue.
**Inputs:** `state["clusters"]`
**Outputs:** `state["kg_nodes"]`, `state["kg_edges"]`

#### Phase 1 Scope Constraint

Phase 1 RelationalAgent is intentionally simple. It does not run full relation extraction over passages. It does not do centrality analysis or core category identification. It builds a graph from cluster co-occurrence and semantic proximity, augmented by LLM-labelled edges. This is enough to produce a real KG that can be visualised and reported on. Advanced RE is Phase 2.

#### Graph Construction

**Nodes:** Each cluster becomes a node. Node properties: `cluster_id`, `cluster_label`, `coherence_score`, `member_count`, `representative_code`, `key_themes`.

**Edge candidacy:** Two clusters are candidate edge pairs if:
- Their mean cross-cluster cosine similarity (between all codes in cluster A and all codes in cluster B) is above a threshold (0.35 — permissive, to catch topically related but distinct clusters)
- OR they share at least 2 papers in common (papers whose chunks contributed codes to both clusters)

For each candidate pair, Groq is asked to label the relationship:

```
Cluster A: {cluster_A_label}
Key themes: {cluster_A_themes}
Representative code: {cluster_A_rep_code}

Cluster B: {cluster_B_label}
Key themes: {cluster_B_themes}
Representative code: {cluster_B_rep_code}

These two clusters were found in a Grounded Theory analysis of academic literature on: {query}

What is the most accurate relationship label for the edge from Cluster A to Cluster B?
Choose from: [enables, follows, contrasts_with, supports, is_prerequisite_for, is_component_of, extends, challenges, is_parallel_to]
Or if none fit, provide a 2-4 word custom label.

Respond: {{"relation": "<label>", "confidence": float, "direction": "A_to_B | B_to_A | bidirectional"}}
```

Edges with confidence < 0.5 are stored but marked `low_confidence: true` in Neo4j. They appear in the graph but are visually distinguished in the test output.

#### Neo4j Write

Uses the `neo4j` Python driver. Connection managed in `db/neo4j_client.py`. Each run is namespaced by `run_id` so multiple research runs coexist in the same AuraDB instance without collision.

---

## 6. LangGraph Pipeline Wiring

**File:** `graph/pipeline.py`

The pipeline is a LangGraph `StateGraph`. Nodes are the agents. Edges are conditional where needed, sequential otherwise.

```
START
  │
  ▼
IngestAgent
  │
  ├── [papers_confirmed == False] → END  (researcher rejected corpus)
  │
  ▼
SensingAgent
  │
  ▼
CodingAgent
  │
  ▼
GroundednessAgent
  │
  ├── [verified_code_rate < 0.5] → ERROR_NODE  (something is wrong)
  │
  ▼
ClusteringAgent
  │
  ├── [clustering_complete == True AND clusters not empty] → RelationalAgent
  ├── [clusters empty] → ERROR_NODE
  │
  ▼
RelationalAgent
  │
  ▼
END
```

**Checkpointing:** LangGraph `MemorySaver` is used as the checkpointer. State is saved after each node. If the pipeline crashes or is interrupted, it can be resumed from the last completed node using the `run_id`.

**No cycles in Phase 1.** The pipeline runs linearly once. Looping back is Phase 2 (saturation detection and refinement loops). This is a deliberate simplification — linear runs are reproducible and easy to compare against baselines.

---

## 7. Configuration — `config/settings.py`

All tuneable parameters in one place. Changing a threshold here changes it everywhere.

```python
# Corpus
MAX_PAPERS_PER_QUERY = 40
MIN_PAPERS_TO_PROCEED = 10
PAPER_SELECTION_CITATION_WEIGHT = 0.6
PAPER_SELECTION_RECENCY_WEIGHT = 0.4

# Chunking
CHUNK_SIZE_TOKENS = 400
CHUNK_OVERLAP_TOKENS = 80
MAX_CHUNKS_PER_PAPER = 15  # for full-text; all abstract chunks are included

# Embedding
EMBEDDING_MODEL = "allenai/specter2"
EMBEDDING_FALLBACK_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
EMBEDDING_BATCH_SIZE = 16
EMBEDDING_DIM = 768

# LLM
LLM_MODEL = "llama-3.3-70b-versatile"
LLM_FALLBACK_MODELS = ["llama-3.1-70b-versatile", "mixtral-8x7b-32768"]
LLM_TEMPERATURE_CODING = 0.3
LLM_TEMPERATURE_VARIATION = [0.3, 0.5, 0.7]  # for self-consistency
LLM_MAX_TOKENS = 512
CODING_BATCH_SIZE = 10
CODING_BATCH_DELAY_SECONDS = 65

# Coding thresholds
CODING_CONFIDENCE_HIGH = 0.7      # Accept on first call
CODING_CONFIDENCE_MEDIUM_LOW = 0.4 # Self-consistency zone
CODING_CONFIDENCE_REJECT = 0.4    # Below this: flag for human review

# Groundedness
GROUNDEDNESS_QUOTE_FUZZY_THRESHOLD = 0.85
GROUNDEDNESS_ENTAILMENT_THRESHOLD = 0.65
GROUNDEDNESS_PASS_RATE_WARNING = 0.60  # Warn if fewer than 60% pass

# Clustering
UMAP_N_NEIGHBORS = 10
UMAP_MIN_DIST = 0.1
UMAP_HIGH_DIM = 20
UMAP_LOW_DIM = 2
HDBSCAN_MIN_CLUSTER_SIZE_FRACTION = 0.04  # 4% of total codes
HDBSCAN_MIN_CLUSTER_SIZE_FLOOR = 3
HDBSCAN_MIN_SAMPLES = 2
CLUSTER_COHERENCE_WARNING_THRESHOLD = 0.45
MAX_CLUSTER_SIZE_FRACTION = 0.35  # Trigger split if cluster > 35% of codes
NOISE_RATE_WARNING = 0.30         # Warn if > 30% of codes are noise

# KG
KG_EDGE_CROSS_SIMILARITY_THRESHOLD = 0.35
KG_EDGE_CONFIDENCE_WARNING = 0.50
KG_SHARED_PAPER_EDGE_MIN = 2

# Human review
HUMAN_QUEUE_PAUSE_THRESHOLD = 10  # Pause pipeline if queue exceeds this
```

---

## 8. Supabase Schema

**File:** `db/schema.sql` — run once, never modified by the pipeline (only written to)

```sql
-- Enable pgvector
create extension if not exists vector;

-- Papers
create table papers (
  id uuid primary key default gen_random_uuid(),
  openalex_id text unique not null,
  title text,
  abstract text,
  year integer,
  citation_count integer,
  doi text,
  is_oa boolean,
  is_in_doaj boolean,
  fulltext_status text,  -- 'downloaded', 'download_failed', 'abstract_only'
  local_pdf_path text,
  authors jsonb,         -- [{name, institution}]
  concepts jsonb,        -- [{label, score}]
  keywords text[],
  journal text,
  query_tag text,
  run_id text,
  ingested_at timestamptz default now()
);

-- Chunks
create table chunks (
  id uuid primary key default gen_random_uuid(),
  paper_id uuid references papers(id),
  passage_id text unique not null,  -- {paper_id}_{chunk_index}
  chunk_index integer,
  text text not null,
  embedding vector(768),
  embedding_model text,             -- track fallback usage
  page_number integer,              -- null for abstract chunks
  chunk_source text,                -- 'fulltext' or 'abstract'
  run_id text,
  created_at timestamptz default now()
);
create index on chunks using ivfflat (embedding vector_cosine_ops) with (lists = 100);

-- Codes
create table codes (
  id uuid primary key default gen_random_uuid(),
  passage_id text references chunks(passage_id),
  paper_id uuid references papers(id),
  verbatim_quote text,
  code text not null,
  reasoning text,
  confidence float,
  in_vivo boolean,
  self_consistency_applied boolean default false,
  groundedness_status text,  -- 'pending', 'verified', 'rejected'
  flagged_for_review boolean default false,
  cluster_id uuid,           -- set after clustering
  run_id text,
  created_at timestamptz default now()
);

-- Groundedness log
create table groundedness_log (
  id uuid primary key default gen_random_uuid(),
  code_id uuid references codes(id),
  quote_verified boolean,
  entailment_result boolean,
  entailment_confidence float,
  rejection_reason text,
  explanation text,
  final_status text,
  run_id text,
  created_at timestamptz default now()
);

-- Clusters
create table clusters (
  id uuid primary key default gen_random_uuid(),
  cluster_index integer,  -- HDBSCAN label
  cluster_label text,
  coherence_score float,
  member_count integer,
  member_code_ids uuid[],
  representative_code text,
  key_themes text[],
  memo jsonb,             -- full structured memo
  parent_cluster_id uuid, -- set if this is a split sub-cluster
  is_noise boolean default false,
  flagged_for_review boolean default false,
  run_id text,
  created_at timestamptz default now()
);

-- Human review queue
create table human_review_queue (
  id uuid primary key default gen_random_uuid(),
  item_type text,   -- 'code', 'cluster', 'paper'
  item_id text,     -- UUID or passage_id
  reason text,
  context jsonb,    -- relevant data for the reviewer
  status text default 'pending',  -- 'pending', 'accepted', 'rejected', 'merged'
  reviewer_note text,
  run_id text,
  created_at timestamptz default now()
);

-- Run metadata
create table runs (
  id text primary key,
  query text,
  query_tag text,
  paper_count integer,
  chunk_count integer,
  code_count integer,
  verified_code_count integer,
  cluster_count integer,
  noise_code_count integer,
  settings jsonb,  -- snapshot of config/settings.py at run time
  status text,     -- 'running', 'complete', 'error', 'paused'
  created_at timestamptz default now(),
  completed_at timestamptz
);
```

---

## 9. Test Scripts — Inspection and Visualisation

Each test script in `tests/` is a standalone inspection tool. It reads from Supabase and produces output for a specific `run_id`.

### `tests/test_ingest.py`
- Print table: paper title, year, citations, fulltext status, journal
- Plot: histogram of publication years, bar chart of journals/sources
- Print: query, total papers, DOAJ fulltext count, abstract-only count
- Flag: papers with no abstract, papers with very short abstracts (< 50 words)
- Save: `data/exports/{run_id}_ingest_report.csv`

### `tests/test_sensing.py`
- Print: chunk count per paper, mean/std chunk length
- Plot: 2D UMAP projection of all chunk embeddings (colour-coded by paper)
- Plot: histogram of chunk lengths in tokens
- Flag: papers with very few chunks (< 3), chunks that are very short (< 50 words)
- This plot is the first visual check that SPECTER2 is producing meaningful separation — papers on similar topics should cluster together in the 2D projection

### `tests/test_coding.py`
- Print: total codes, confidence distribution (mean, std, histogram)
- Print: in-vivo rate (% of codes where `in_vivo == true`)
- Print: self-consistency rate (% of codes where it was applied)
- Print: human review queue items from coding stage
- Print sample: 10 random codes with their verbatim quotes and passages
- Flag: codes with confidence < 0.4, codes where verbatim quote is very short (< 5 words)
- Plot: histogram of confidence scores

### `tests/test_groundedness.py`
- Print: total verified vs rejected codes, pass rate
- Print: rejection reason breakdown (quote not found vs entailment failed)
- Print sample: 5 rejected codes with their explanations
- Plot: histogram of entailment confidence scores for verified and rejected codes separately
- Flag: if pass rate < 0.7 (warning: something may be wrong with prompts or LLM)

### `tests/test_clustering.py`

This is the most important test script. A researcher needs to be able to look at this output and understand what the system found.

- **2D UMAP scatter plot** of all code embeddings, colour-coded by cluster assignment. Noise points shown in grey. Saved to `data/exports/{run_id}_cluster_umap.png`
- **Cluster summary table:** for each cluster — label, member count, coherence score, top 3 codes, key themes from memo
- **Dendrogram** of cluster relationships (hierarchical agglomerative clustering on cluster centroids) — gives a visual sense of which clusters are most similar
- **Word frequency within each cluster** — print the 10 most common words across all codes in each cluster (stopwords removed)
- **Oversized cluster report:** if any cluster was split, show the original cluster and its sub-clusters side by side
- **Noise code listing:** print all noise codes with their passages — these are informative for understanding what the system couldn't categorise
- **Coherence score bar chart:** one bar per cluster, coloured red if below warning threshold
- Print: total clusters, noise rate, mean coherence, min coherence

### `tests/test_relational.py`
- Print: node count, edge count in Neo4j
- Print: adjacency table showing all cluster pairs with their edge labels and confidence
- **Graph visualisation** using `networkx` + `matplotlib`: nodes sized by cluster member count, edges labelled and coloured by confidence
- Highlight: low-confidence edges (< 0.5) shown as dashed
- Save: `data/exports/{run_id}_knowledge_graph.png`
- Print: Cypher query to inspect the graph directly in Neo4j Browser

---

## 10. Evaluation Module

The evaluation module exists specifically to produce the comparison results that answer the professor's requirement.

### Shared Evaluation Protocol

The same corpus (same papers, same chunks) is processed by all four methods. All methods produce a set of clusters. All clusters are evaluated on the same metrics.

**Metrics in `evaluation/metrics.py`:**

1. **Cluster coherence** (mean intra-cluster cosine similarity of SPECTER2 passage embeddings) — higher is better
2. **Inter-cluster distance** (mean pairwise cosine distance between cluster centroids) — higher is better (more distinct clusters)
3. **Code traceability rate** — % of codes that have a verified verbatim quote linking them to a source passage (only applicable to the multi-agent system and baseline 3; 0% for baselines 1 and 2 which don't produce quotes)
4. **Cluster count stability** — how much does the cluster count vary under different random seeds (10 runs) — lower variance is better
5. **Human spot-check accuracy** — for a random sample of 30 (code, passage) pairs per method, a human annotator rates whether the code is valid for the passage on a 1-5 scale. Mean rating per method. This is the gold-standard accuracy measure.

The human spot-check is the most important metric for the research paper. It is the only one that involves human judgment. Everything else is automated. The 30-sample spot check should take a researcher roughly 30–45 minutes to complete using the `human_loop/review_cli.py` tool.

### Baseline Implementations

**`evaluation/baseline_tfidf.py`:** TF-IDF on abstracts + titles → K-means with k selected by elbow method → output clusters with member texts

**`evaluation/baseline_embeddings.py`:** SBERT `all-MiniLM-L6-v2` embeddings of abstract + title text → same UMAP settings → same HDBSCAN settings as the multi-agent system → output clusters (no coding, no groundedness)

**`evaluation/baseline_single_agent.py`:** Single Groq call per passage asking for a code, no verbatim quote requirement, no self-consistency, no groundedness check → SPECTER2 + HDBSCAN clustering (same as multi-agent but without the verification layer)

The difference between Baseline 3 and the full system isolates the contribution of the GroundednessAgent specifically, which is an important finding on its own.

---

## 11. Fallback and Error Handling Philosophy

The system should never hard-crash on an individual item failure. The `utils/fallback.py` module defines the error handling strategy:

- **API rate limit (Groq or HuggingFace):** Exponential backoff: wait 10s, 30s, 60s, 120s. After 4 retries, skip the item and log to `state["errors"]`. Continue.
- **Groq model unavailable:** Try each model in `LLM_FALLBACK_MODELS` list in order. Log which model was used per call.
- **SPECTER2 unavailable:** Use fallback model, flag affected chunks in DB.
- **Supabase write failure:** Retry once after 5 seconds. If still fails, log the item to a local JSON file in `data/exports/failed_writes_{run_id}.json` for manual recovery.
- **Neo4j unreachable:** Log KG operations to local JSON queue. Attempt flush to Neo4j at pipeline end.
- **DOAJ download failure:** Continue with abstract. Do not retry PDF download more than once.
- **Zero codes from coding stage:** Fatal error — pipeline cannot continue. Raise exception, log full state, surface error to researcher.
- **Zero clusters from clustering stage:** Fatal error if `verified_codes` was non-empty. Log and surface. If `verified_codes` was also empty, it was a coding failure (already fatal).
- **Empty cluster (0 members):** HDBSCAN should never produce this, but if it does: discard the cluster, log it.

The general principle is: **item-level failure is tolerated and logged; stage-level failure is escalated**. A pipeline that processes 580 of 600 passages and logs 20 failures is acceptable. A pipeline that produces no codes is not.

---

## 12. `main.py` — Entry Point

```
Usage: python main.py --query "computational grounded theory" --tag "cgt_core" [--resume RUN_ID]
```

`main.py` does the following:
1. Loads environment from `.env`
2. Validates all required API keys are present
3. Generates a `run_id` (or loads existing if `--resume`)
4. Logs run start to Supabase `runs` table
5. Initialises LangGraph pipeline with `MemorySaver`
6. Invokes pipeline with initial state
7. Handles pipeline completion: updates `runs` table, prints summary
8. Points researcher to test scripts for inspection

It does not do anything else. It is a thin entry point. All logic is in agents.

---

## 13. Phase 2 Additions (Defined but Not Built)

These are explicitly documented here so Phase 2 does not require architectural changes — only additions:

- **SaturationAgent** as a new LangGraph node after ClusteringAgent with a back-edge to CodingAgent
- **ValidationAgent** for adversarial retrieval and negative case analysis
- **MetaAgent** / SupervisorAgent for metacognitive monitoring and process audit
- **AdvancedRelationalAgent** replacing Phase 1 RelationalAgent, with full NER + RE pipeline
- **Full SensingAgent** with saliency scoring and anomaly detection on the embedding distribution
- **ReflexionAgent** for verbal feedback loops and online prompt improvement
- **Longitudinal extension** for dynamic corpus growth

Each of these slots into the existing `graph/pipeline.py` as a new node. The state TypedDict will need new fields, which are added without removing existing ones. The schema will need new tables, which are added with `ALTER TABLE` or new table definitions. No refactoring of Phase 1 code is needed.

---

## 14. Research Reporting Outputs

After a full pipeline run, the following are available for the research paper:

1. **Cluster summary table** (from `test_clustering.py`) — suitable for inclusion in paper as a table
2. **2D UMAP cluster visualisation** — figure for paper
3. **Knowledge graph visualisation** — figure for paper
4. **Comparison metrics table** — all 4 baselines × all 5 metrics — main quantitative result
5. **Groundedness pass rate and distribution** — demonstrates the value of the verification layer
6. **Code traceability examples** — 5-10 (code, quote, passage) triples showing grounded analysis in action
7. **Human review queue items** — demonstrates the HOTL model in practice
8. **Cluster memos** (structured JSON) — demonstrate the reasoning trace / memo methodology

All of these are exported to `data/exports/{run_id}/` as CSV, PNG, or JSON files as appropriate.

---

## 15. Strict Scoping Rules for Phase 1

These are hard constraints. They exist to keep Phase 1 achievable and its results interpretable.

1. **No cycles.** The LangGraph pipeline is linear. There is no back-edge from any agent to any earlier agent in Phase 1.
2. **No metacognition.** No agent evaluates the quality of another agent's process. GroundednessAgent evaluates outputs, not processes.
3. **No saturation detection.** The pipeline runs once over the corpus. It does not iterate.
4. **No full relation extraction.** RelationalAgent uses LLM-labelled edges based on cluster semantics, not token-level RE over passages.
5. **No contradiction retrieval.** ValidationAgent with adversarial retrieval is Phase 2.
6. **No recursive orchestration.** The Supervisor in Phase 1 is just the LangGraph state machine. There is no LLM-based supervisor agent reasoning about pipeline state.
7. **Corpus is fixed at ingest.** The corpus is confirmed by the researcher at Human Intervention Point 1 and does not change after that.
8. **One query per run.** Multi-query corpus building is Phase 2.

Breaking these rules does not produce a better Phase 1 — it produces an untestable Phase 1. The value of Phase 1 is that it is well-defined, reproducible, and directly comparable to the baselines. Adding complexity before the baseline comparison is done undermines the research claim.

---

*This document is the single source of truth for Phase 1 implementation. All agent implementations, database writes, test outputs, and evaluation metrics defined here are required. Everything marked optional in Phase 1 is defined for Phase 2 and must not be implemented now — it must be stubbed or documented in `# TODO: Phase 2` comments so it is clear where the extensions go.*