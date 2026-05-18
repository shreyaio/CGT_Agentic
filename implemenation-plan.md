# CGT Multi-Agent Pipeline — Implementation Plan
## Phase 1 MVP: Structured Build Guide for Agent-Assisted Development

**Author:** Shreya Shah, SPIT — May 2026
**References:** `architecture-workflow-plan.md` (SSOT for all architectural decisions)
**Purpose:** Step-by-step implementation guide, phase-by-phase, with audit gates between phases
**Audience:** Developer agent + human researcher working together in a Python venv

---

## How to Read This Document

This document is a build guide. It is divided into phases. Each phase has sections. Each section tells you exactly which file to work in, what to implement, what the critical code points are, and what the expected observable output is. It does not reproduce entire implementations — it gives precise instructions and the non-obvious decisions so that implementation is unambiguous.

**The rule:** No phase begins until the previous phase's audit passes. The audit is not optional. It is what ensures the system is connected correctly before more complexity is added. A passing audit means the phase works end-to-end. A failing audit means something is broken and must be fixed before proceeding.

**On venv:** The human will manage the Python virtual environment and install all packages manually. At the start of each phase, the packages required for that phase are listed. The agent does not run `pip install` — the human does. The agent implements files.

**On free services:** Every external service used in this plan has a free tier that is sufficient for 30–40 papers. The human must set up accounts for: Supabase (free), Neo4j AuraDB (free), Groq API (free), HuggingFace (free). Account setup steps are listed in Phase 0. No credit card is required for any of these in Phase 1 scope.

---

## Phase 0 — Base Setup

**What this phase does:** Creates the complete empty directory and file skeleton for the entire project. Configures environment variables. Sets up external service connections. Verifies all connections before any implementation begins.

**Significance:** Every subsequent phase assumes this skeleton exists and all connections are live. Phase 0 is the foundation. If a connection fails silently here and is not caught, it will cause cryptic failures five phases later. The audit at the end of Phase 0 explicitly pings every external service.

**Human actions required in Phase 0 (do these before the agent starts):**

1. **Supabase:** Create a free project at supabase.com. Note your project URL and `anon` key and `service_role` key. Enable the pgvector extension: go to Database → Extensions → search "vector" → enable.
2. **Neo4j AuraDB:** Create a free instance at neo4j.com/cloud/aura-free. Note the connection URI (bolt://), username, and password. The free instance takes 2–5 minutes to provision.
3. **Groq API:** Create an account at console.groq.com. Generate an API key.
4. **HuggingFace:** Create an account at huggingface.co. Generate a read-access token (needed for SPECTER2 inference API). Note: SPECTER2 can also be run locally if HuggingFace API is too slow — this is configured in settings.
5. **Create and activate venv:** `python -m venv .venv && source .venv/bin/activate`

---

### Phase 0 — Section 0.1: Directory Skeleton

**File:** Run from project root. The agent creates all directories and empty `__init__.py` and placeholder files.

**Instruction:** Create the following complete directory and file structure. Every `.py` file at this stage contains only a module docstring and any necessary imports scaffold. No logic yet.

```
cgt_pipeline/
├── agents/
│   ├── __init__.py
│   ├── ingest_agent.py
│   ├── sensing_agent.py
│   ├── coding_agent.py
│   ├── groundedness_agent.py
│   ├── clustering_agent.py
│   └── relational_agent.py
├── graph/
│   ├── __init__.py
│   ├── pipeline.py
│   └── state.py
├── prompts/
│   ├── __init__.py
│   ├── coding_prompts.py
│   ├── groundedness_prompts.py
│   ├── clustering_prompts.py
│   └── relational_prompts.py
├── db/
│   ├── __init__.py
│   ├── supabase_client.py
│   ├── neo4j_client.py
│   └── schema.sql
├── models/
│   ├── __init__.py
│   ├── embeddings.py
│   └── llm.py
├── retrieval/
│   ├── __init__.py
│   └── rag.py
├── human_loop/
│   ├── __init__.py
│   └── review_cli.py
├── data/
│   ├── fulltext/
│   └── exports/
├── config/
│   └── settings.py
├── utils/
│   ├── __init__.py
│   ├── chunking.py
│   ├── pdf_parser.py
│   ├── logging_utils.py
│   └── fallback.py
├── evaluation/
│   ├── __init__.py
│   ├── baseline_tfidf.py
│   ├── baseline_embeddings.py
│   ├── baseline_single_agent.py
│   └── metrics.py
├── tests/
│   ├── test_ingest.py
│   ├── test_sensing.py
│   ├── test_coding.py
│   ├── test_groundedness.py
│   ├── test_clustering.py
│   └── test_relational.py
├── notebooks/
│   └── phase1_analysis.ipynb
├── main.py
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

`.gitignore` must include: `.env`, `data/fulltext/`, `data/exports/`, `__pycache__/`, `.venv/`, `*.pyc`

`.env.example` must list every key that will be needed:
```
SUPABASE_URL=
SUPABASE_ANON_KEY=
SUPABASE_SERVICE_ROLE_KEY=
NEO4J_URI=
NEO4J_USER=
NEO4J_PASSWORD=
GROQ_API_KEY=
HUGGINGFACE_TOKEN=
```

---

### Phase 0 — Section 0.2: Settings File

**File:** `config/settings.py`

**Instruction:** Implement the complete settings file as defined in the architecture plan Section 12. This is the only file that contains tuneable constants. Every threshold, batch size, and model name lives here. Other files import from this — they never define their own magic numbers.

**Critical point:** Add a `SPECTER2_USE_LOCAL` boolean setting (default `False`). If set to `True`, the embeddings model will be loaded locally using `sentence-transformers` rather than calling the HuggingFace API. Document this in a comment: some researchers will prefer local for reproducibility; API is fine for development. Also add `LOG_LEVEL = "INFO"` and `EXPORT_DIR = "data/exports"` and `FULLTEXT_DIR = "data/fulltext"`.

---

### Phase 0 — Section 0.3: Logging Utility

**File:** `utils/logging_utils.py`

**Instruction:** Implement a `get_logger(name: str)` function that returns a Python `logging.Logger` configured with:
- A consistent format: `[TIMESTAMP] [LEVEL] [AGENT_NAME] message`
- File handler writing to `data/exports/pipeline_{date}.log`
- Stream handler for console
- Log level pulled from `config/settings.py LOG_LEVEL`

Every agent imports `get_logger(__name__)` at the top. This is the only logging mechanism. No `print()` statements in agent files — use the logger.

---

### Phase 0 — Section 0.4: Environment Loader and Connection Clients

**File:** `db/supabase_client.py`

**Instruction:** Implement a module-level singleton Supabase client. Load `SUPABASE_URL` and `SUPABASE_SERVICE_ROLE_KEY` from environment. Use `supabase-py` library. Expose a `get_client()` function that returns the shared client instance. Use `service_role` key (not `anon`) because the pipeline writes to the DB.

**Critical point:** Wrap the client initialisation in a try-except. If the environment variables are missing or the connection fails, raise a clear `EnvironmentError` with a message telling the user exactly which variable is missing. Do not let this fail silently with a generic `AttributeError` later.

**File:** `db/neo4j_client.py`

**Instruction:** Implement a `Neo4jClient` class with `connect()`, `close()`, `run_query(query, params)` methods. Load connection details from environment. Use the official `neo4j` Python driver. Include a `ping()` method that runs `RETURN 1` and returns True/False — used by the audit.

**Fallback:** If Neo4j is unreachable, `connect()` should not raise immediately. It should log a warning and set a `self.available = False` flag. Any subsequent `run_query()` call checks this flag and, if False, writes the query + params to `data/exports/neo4j_queue_{run_id}.json` for manual execution later. This prevents the entire pipeline from failing on a Neo4j connectivity issue.

---

### Phase 0 — Section 0.5: Supabase Schema

**File:** `db/schema.sql`

**Instruction:** Implement the complete schema as defined in the architecture plan Section 8. This file is run once by the human, not by the pipeline. Add a comment at the top: `-- Run this once in Supabase SQL Editor to set up the schema. Do not run twice without dropping tables first.`

**Human action:** After the agent writes `schema.sql`, the human copies its contents into the Supabase SQL Editor (Dashboard → SQL Editor → New Query) and runs it. Verify all tables appear in the Table Editor.

---

### Phase 0 — Section 0.6: requirements.txt

**File:** `requirements.txt`

**Instruction:** Write the full requirements file. Pin major versions but allow patch updates (use `>=x.y, <x+1.0` format). Required packages:

```
# Core framework
langchain>=0.2.0,<0.3.0
langgraph>=0.1.0,<0.2.0
langchain-groq>=0.1.0,<0.2.0

# Database
supabase>=2.0.0,<3.0.0
neo4j>=5.0.0,<6.0.0

# Embeddings and ML
sentence-transformers>=2.6.0,<3.0.0
torch>=2.0.0,<3.0.0
transformers>=4.40.0,<5.0.0
huggingface_hub>=0.20.0,<1.0.0

# Clustering
hdbscan>=0.8.33
umap-learn>=0.5.6,<0.6.0
scikit-learn>=1.4.0,<2.0.0

# PDF processing
pymupdf>=1.24.0,<2.0.0

# Data
pandas>=2.0.0,<3.0.0
numpy>=1.26.0,<2.0.0

# HTTP
httpx>=0.27.0,<1.0.0
tenacity>=8.2.0,<9.0.0

# Visualisation
matplotlib>=3.8.0,<4.0.0
seaborn>=0.13.0,<1.0.0
plotly>=5.20.0,<6.0.0
networkx>=3.2.0,<4.0.0

# Utilities
python-dotenv>=1.0.0,<2.0.0
pydantic>=2.0.0,<3.0.0
tqdm>=4.66.0,<5.0.0
```

**Human action:** With venv active, run `pip install -r requirements.txt`. This will take a few minutes for torch + transformers.

---

### Phase 0 — Audit: Connection Verification Script

**File:** `tests/audit_phase0.py`

**Instruction:** Implement a standalone audit script that:
1. Loads `.env`
2. Attempts Supabase connection — runs `SELECT 1` — prints PASS/FAIL
3. Attempts Neo4j connection — calls `ping()` — prints PASS/FAIL
4. Attempts Groq API — makes a minimal test call (`max_tokens=5`, prompt "Say OK") — prints PASS/FAIL
5. Attempts HuggingFace token validation — checks token is set and non-empty — prints PASS/FAIL
6. Checks all tables exist in Supabase (`papers`, `chunks`, `codes`, `groundedness_log`, `clusters`, `human_review_queue`, `runs`) — prints PASS/FAIL per table
7. Checks pgvector extension is active — prints PASS/FAIL
8. Prints a final summary: `Phase 0 Audit: X/7 checks passed`
9. Writes audit result to `data/exports/audit_phase0.json`

**Gate:** If fewer than 6/7 checks pass, Phase 1 does not begin. The human fixes the failing connections. Groq is the only non-blocking failure (the system can run in a degraded mode without it during testing, but all 7 should pass before real work begins).

---

## Phase 1 — Data Ingest and Corpus Assembly

**What this phase does:** Implements IngestAgent — fetches papers from OpenAlex, conditionally retrieves full-text from DOAJ, downloads PDFs, and writes all metadata to Supabase. Implements the first human intervention point.

**Significance:** This is the corpus. The quality of everything downstream depends on the quality of what is fetched here. Getting the metadata schema right and the abstract reconstruction correct is critical. Errors here (missing abstracts, wrong DOIs, failed PDF downloads) propagate silently into embedding quality. The test script and audit for this phase exist specifically to surface those errors visibly.

**Packages needed this phase:** `httpx`, `tenacity`, `python-dotenv`, `supabase` (all in requirements.txt from Phase 0)

---

### Phase 1 — Section 1.1: OpenAlex Fetching

**File:** `agents/ingest_agent.py`

**Instruction:** Implement the `fetch_openalex(query: str, max_results: int, query_tag: str) -> List[Dict]` function.

Call `https://api.openalex.org/works` with parameters:
- `search={query}`
- `filter=publication_year:>2017,language:en`
- `sort=cited_by_count:desc`
- `per-page=40`
- `select=id,doi,title,display_name,abstract_inverted_index,publication_year,cited_by_count,authorships,primary_location,open_access,concepts,keywords,referenced_works_count,language`

**Critical code point — abstract reconstruction:** OpenAlex returns abstracts as `{"word": [position1, position2, ...]}`. Reconstruct to plain text:
```python
def reconstruct_abstract(inverted_index: dict) -> str:
    if not inverted_index:
        return ""
    positions = {}
    for word, pos_list in inverted_index.items():
        for pos in pos_list:
            positions[pos] = word
    return " ".join(positions[i] for i in sorted(positions.keys()))
```
This is not obvious and must be done correctly. Test it explicitly.

**Selection logic when over limit:** If results exceed `max_results`, apply composite rank score: `0.6 * (citation_count / max_citation_count) + 0.4 * ((year - 2018) / (2026 - 2018))`. Take top N. Log the cutoff score.

**Fallback:** Wrap the entire API call in `tenacity.retry` with `stop_after_attempt(3)` and `wait_exponential(min=2, max=30)`. On final failure: raise a clear error. Do not return partial results silently — better to fail loudly than to silently proceed with 0 papers.

---

### Phase 1 — Section 1.2: DOAJ Full-Text Retrieval

**File:** `agents/ingest_agent.py`

**Instruction:** Implement `fetch_doaj_fulltext(doi: str) -> Optional[str]` that calls `https://doaj.org/api/search/articles/doi:{doi}` and returns the full-text PDF URL if found, else None.

Implement `download_pdf(url: str, doi: str) -> Optional[str]` that downloads the PDF to `data/fulltext/{sanitised_doi}.pdf` and returns the local path. Sanitise DOI for filesystem: replace `/` and `:` with `_`.

**Critical points:**
- Set a download timeout of 30 seconds — DOAJ PDFs can be slow
- Check the response content-type is `application/pdf` before saving — sometimes the URL resolves to an HTML page instead
- If the file already exists (same DOI from a previous run), skip download and return existing path — do not re-download
- On any failure: return None, log the failure reason, do not raise

---

### Phase 1 — Section 1.3: Supabase Write

**File:** `agents/ingest_agent.py`

**Instruction:** Implement `save_papers_to_db(papers: List[Dict]) -> List[str]` that upserts each paper to the `papers` table and returns the list of Supabase UUIDs.

Use upsert with `on_conflict="openalex_id"` — if the paper already exists from a previous run, update its `query_tag` and `run_id` but do not duplicate it.

Return the list of inserted/updated UUIDs in the same order as the input list.

---

### Phase 1 — Section 1.4: Human Intervention Point 1

**File:** `agents/ingest_agent.py`, `human_loop/review_cli.py`

**Instruction:** After all papers are saved to DB, the `ingest_agent` node must pause and call `human_review_cli.show_corpus_summary(papers)`.

`show_corpus_summary` prints a formatted table (use Python's `tabulate` or simple f-string formatting):
```
#   Title (truncated 60 chars)       Year  Citations  Fulltext    Journal
1   Computational grounded theory... 2022  145        downloaded  MISQ
2   LLM-assisted qualitative...      2023  67         abstract    ISR
...
```
Then prompts: `"Accept corpus and proceed? [y] / Enter paper numbers to exclude (comma-separated): "`

If the user enters paper numbers to exclude, those papers are marked `excluded: true` in Supabase and removed from the state. The pipeline proceeds with the remaining papers. This interaction must be skippable with `--auto-accept` flag on `main.py` for automated testing runs.

---

### Phase 1 — Audit: `tests/audit_phase1.py`

**Instruction:** Implement audit script that:
1. Runs a test ingest for query `"grounded theory qualitative coding"` with `max_results=5` (small, fast)
2. Verifies at least 3 papers returned from OpenAlex — PASS/FAIL
3. Verifies abstract reconstruction produced non-empty strings for all papers — PASS/FAIL
4. Verifies papers written to Supabase `papers` table — PASS/FAIL
5. Verifies at least 1 paper has `is_in_doaj` checked (may be False — just verify the field is populated) — PASS/FAIL
6. Verifies `run_id` is set on all inserted records — PASS/FAIL
7. Calls `tests/test_ingest.py` logic inline and saves output table and year histogram to `data/exports/`
8. Prints `Phase 1 Audit: X/5 checks passed`
9. Writes to `data/exports/audit_phase1.json`

**Gate:** All 5 must pass. The most common failure is abstract reconstruction returning empty strings — check the OpenAlex response format for the specific query.

---

## Phase 2 — Sensing: Chunking and SPECTER2 Embeddings

**What this phase does:** Implements SensingAgent — reads paper text (PDF or abstract), chunks it, embeds all chunks with SPECTER2, and writes embeddings to Supabase pgvector.

**Significance:** The embeddings produced here are the foundation for all clustering downstream. SPECTER2 is the accuracy differentiator over Baselines 1 and 2. Getting the chunking right (size, overlap, source priority) directly impacts cluster quality. This phase also implements the fallback to the generic model, which must be logged clearly for research reporting.

**Packages needed this phase:** `pymupdf`, `sentence-transformers`, `transformers`, `torch`, `langchain` (chunking utilities)

---

### Phase 2 — Section 2.1: PDF Text Extraction

**File:** `utils/pdf_parser.py`

**Instruction:** Implement `extract_text_from_pdf(pdf_path: str) -> str` using `pymupdf` (imported as `fitz`).

Extract text from all pages. Apply light cleaning:
- Remove lines that are purely numeric (page numbers)
- Remove lines shorter than 20 characters that appear at the top or bottom of a page (headers/footers heuristic)
- Detect the references section: find the last occurrence of a line matching `r'^references$'` (case-insensitive) and truncate there. References are not useful for coding.

Return cleaned full text as a single string. If extraction fails for any reason, return empty string and log the failure — do not raise.

---

### Phase 2 — Section 2.2: Chunking

**File:** `utils/chunking.py`

**Instruction:** Implement `chunk_text(text: str, paper_id: str, source: str) -> List[Dict]` using `langchain.text_splitter.RecursiveCharacterTextSplitter`.

Settings from `config/settings.py`: `CHUNK_SIZE_TOKENS=400`, `CHUNK_OVERLAP_TOKENS=80`. Use `length_function=len` (character-based approximation is fine; true token counting requires the tokenizer and is unnecessary overhead here).

Return a list of dicts:
```python
{
  "passage_id": f"{paper_id}_{chunk_index:04d}",
  "paper_id": paper_id,
  "chunk_index": chunk_index,
  "text": chunk_text,
  "chunk_source": source,  # "fulltext" or "abstract"
  "page_number": None  # populated for fulltext if needed in Phase 2 extension
}
```

For full-text papers: apply diversity sampling to select at most `MAX_CHUNKS_PER_PAPER` chunks before embedding. Diversity sampling: embed all chunks with a fast local model (MiniLM is fine just for selection), compute pairwise cosine similarity matrix, greedily select the next chunk that has the lowest maximum similarity to any already-selected chunk. This is a maximal marginal relevance selection.

For abstract-only papers: include all chunks (abstracts rarely exceed 3–4 chunks at 400 tokens).

---

### Phase 2 — Section 2.3: SPECTER2 Embedding

**File:** `models/embeddings.py`

**Instruction:** Implement an `EmbeddingModel` class with:
- `__init__()`: loads SPECTER2 from HuggingFace. If `SPECTER2_USE_LOCAL=True` in settings, loads locally via `sentence_transformers.SentenceTransformer("allenai/specter2")`. If False, uses the HuggingFace Inference API via `huggingface_hub.InferenceClient`.
- `embed_texts(texts: List[str]) -> List[List[float]]`: embeds a list of texts, returns list of 768-dim float vectors
- `embed_batch(chunks: List[Dict], batch_size: int) -> List[Dict]`: takes chunk dicts, adds `embedding` and `embedding_model` fields, returns enriched dicts

**Critical fallback:** In `embed_batch`, catch `huggingface_hub.errors.HfHubHTTPError` and rate-limit errors. On failure: wait 60 seconds and retry once. If second attempt fails: switch to `sentence-transformers/all-MiniLM-L6-v2` locally for that batch. Set `embedding_model = "fallback_minilm"` on affected chunks. Log clearly which chunks used the fallback — this matters for research reporting.

**Important:** SPECTER2 has a 512-token input limit. Chunks longer than this are truncated by the model. This is acceptable — the 400-token chunk size was chosen precisely to fit within this limit with margin.

---

### Phase 2 — Section 2.4: SensingAgent Node

**File:** `agents/sensing_agent.py`

**Instruction:** Implement the `sensing_agent(state: PipelineState) -> PipelineState` function that:
1. Iterates over `state["papers"]`
2. For each paper: determines text source (PDF if downloaded, else abstract)
3. Extracts and chunks text
4. Batch-embeds all chunks using `EmbeddingModel`
5. Writes chunks + embeddings to Supabase `chunks` table in batches of 50
6. Updates `state["chunks_embedded"] = True`, `state["chunk_count"] = total`

Supabase pgvector stores vectors as Python lists. The `embedding` column is type `vector(768)`. Pass embeddings as lists to the Supabase client — it handles serialisation.

---

### Phase 2 — Audit: `tests/audit_phase2.py`

**Instruction:**
1. Verifies `chunks` table has records for the Phase 1 test run — PASS/FAIL
2. Verifies no chunk has a null `embedding` — PASS/FAIL
3. Verifies embedding dimension is 768 for SPECTER2 chunks and 384 for fallback chunks — PASS/FAIL
4. Verifies chunk count is reasonable: at least `paper_count * 2` chunks (every paper should have at least 2 chunks) — PASS/FAIL
5. Runs the 2D UMAP visualisation from `tests/test_sensing.py` and saves to exports — PASS/FAIL (passes if image is generated without error)
6. Checks that `embedding_model` column shows no unexpected values (only `specter2` or `fallback_minilm`) — PASS/FAIL

**Visual check (human):** The human must look at the UMAP plot saved to `data/exports/`. Papers on similar topics should roughly cluster together. If the plot shows a single uniform blob with no structure, SPECTER2 is not working correctly — check if the fallback model was used for most chunks.

**Gate:** All 6 must pass + human visual confirmation.

---

## Phase 3 — Coding: Chain-of-Thought Open Coding

**What this phase does:** Implements CodingAgent — selects passages for coding, runs structured CoT prompts via Groq, applies self-consistency for medium-confidence codes, populates the human review queue for low-confidence codes.

**Significance:** This is where qualitative codes are generated. The prompt design here is the most important determinant of code quality. The verbatim-quote-first chain-of-thought structure is what separates this from a naive LLM coding call. The self-consistency mechanism is what catches ambiguous passages. The structured output format is what enables downstream groundedness verification.

**Packages needed this phase:** `langchain-groq`, `tenacity` (already installed)

---

### Phase 3 — Section 3.1: Prompt Templates

**File:** `prompts/coding_prompts.py`

**Instruction:** Implement the coding prompt as a LangChain `PromptTemplate` (or `ChatPromptTemplate`). The full prompt structure is defined in architecture plan Section 5.3. Implement it exactly as specified.

Also implement a `SELF_CONSISTENCY_SYSTEM_NOTE` string that is appended to the system prompt for self-consistency runs: `"This is attempt {attempt_num} of 3. Generate your best independent assessment without anchoring to previous attempts."`

The output must be parseable JSON. Implement `parse_coding_response(response_text: str) -> Optional[Dict]` that:
- Strips markdown code fences if present (`json` blocks)
- Attempts `json.loads()`
- If parsing fails: logs the raw response and returns None (this triggers a retry or skip in the agent)
- Validates required fields are present: `verbatim_quote`, `code`, `reasoning`, `confidence`

---

### Phase 3 — Section 3.2: LLM Client

**File:** `models/llm.py`

**Instruction:** Implement a `GroqLLM` class wrapping `langchain_groq.ChatGroq`:
- `__init__()`: initialises with `model_name` from settings, `temperature` from settings, `max_tokens` from settings
- `call(prompt: str, system_prompt: str, temperature_override: float = None) -> Optional[str]`: makes a single call, returns text response or None on failure
- `call_with_retry(...)`: wraps `call` with `tenacity` retry: 3 attempts, exponential backoff 10/30/60 seconds
- On model unavailability (HTTP 503): automatically tries each model in `LLM_FALLBACK_MODELS` list before giving up
- Rate limit handling: on HTTP 429, extract `retry-after` header if present and wait exactly that duration, else wait 65 seconds

**Critical point:** Every LLM call must log: model used, input token count estimate, output token count estimate, latency in ms. This data goes to the logger, not to DB. It is useful for understanding Groq rate limit budget consumption across a full run.

---

### Phase 3 — Section 3.3: CodingAgent Node

**File:** `agents/coding_agent.py`

**Instruction:** Implement `coding_agent(state: PipelineState) -> PipelineState`.

Processing logic:
1. Query Supabase for all chunks associated with the current run's paper IDs
2. Separate into `abstract_chunks` (always code all) and `fulltext_chunks` (already diversity-sampled in Phase 2)
3. For each chunk, call the coding prompt via `GroqLLM`
4. Parse response. On parse failure: log and skip the chunk (do not add to review queue — parse failures are implementation issues, not content issues)
5. Classify by confidence:
   - `>= HIGH_THRESHOLD (0.7)`: accept immediately, add to `codes` list
   - `>= REJECT_THRESHOLD (0.4) and < HIGH_THRESHOLD`: run self-consistency (2 more calls, total 3)
   - `< REJECT_THRESHOLD`: flag for human review, add to queue with note "low confidence coding"
6. Self-consistency resolution: majority vote on normalised code strings. If all 3 differ: keep highest-confidence, flag for human review with all 3 candidates in queue context
7. Write each accepted code to Supabase `codes` table with `groundedness_status = "pending"`
8. Process in batches of `CODING_BATCH_SIZE` with `CODING_BATCH_DELAY_SECONDS` sleep between batches

Update state: `state["codes"]`, `state["coding_complete"] = True`

---

### Phase 3 — Audit: `tests/audit_phase3.py`

**Instruction:**
1. Verifies `codes` table has records — PASS/FAIL
2. Verifies all codes have non-empty `verbatim_quote` — PASS/FAIL
3. Verifies all codes have non-empty `code` field (2-6 words) — check word count — PASS/FAIL
4. Verifies confidence score distribution: mean > 0.5, no codes with confidence exactly 0 or 1 (extremes suggest prompt or parsing issue) — PASS/FAIL
5. Verifies `human_review_queue` was populated with low-confidence items — PASS/FAIL (passes even if 0 items — low confidence is not guaranteed)
6. Runs `tests/test_coding.py` logic: prints sample of 10 codes with their quotes, saves confidence histogram to exports — PASS/FAIL if output generated

**Human check:** Review the sample of 10 codes. Do the codes look like in-vivo labels derived from the passage, or do they look like generic topic labels? Generic labels suggest the prompt is not grounding correctly.

**Gate:** 5/6 must pass. Confidence distribution check (4) is the most important.

---

## Phase 4 — Groundedness Verification

**What this phase does:** Implements GroundednessAgent — verifies every code's verbatim quote exists in its source passage, and runs an LLM entailment check to confirm the code is supported by the passage.

**Significance:** This is the primary accuracy differentiator over all three baselines. Baseline 3 (single-agent) skips this entirely. The pass rate metric produced here directly demonstrates the value of this agent in the research paper. A verified code is one where the chain of evidence (passage → quote → code → reasoning) is fully intact.

---

### Phase 4 — Section 4.1: Quote Verification

**File:** `agents/groundedness_agent.py`

**Instruction:** Implement `verify_quote(verbatim_quote: str, passage_text: str) -> Tuple[bool, float]` using `difflib.SequenceMatcher`.

Normalise both strings before comparison: lowercase, collapse whitespace, strip leading/trailing whitespace. Compute `SequenceMatcher(None, normalised_quote, normalised_passage).ratio()`. If ratio >= `GROUNDEDNESS_QUOTE_FUZZY_THRESHOLD (0.85)`: return `(True, ratio)`. Else: return `(False, ratio)`.

The fuzzy match is necessary because the LLM sometimes introduces minor changes (quote marks, punctuation) that make exact string matching fail on a legitimate quote.

---

### Phase 4 — Section 4.2: Entailment Check

**File:** `agents/groundedness_agent.py`, `prompts/groundedness_prompts.py`

**Instruction:** Implement the entailment prompt as defined in architecture plan Section 5.4. The prompt asks whether the code is entailed by the passage. Output must be JSON: `{"entails": bool, "confidence": float, "explanation": string}`.

Implement `check_entailment(passage_text: str, code: str, reasoning: str) -> Dict` that calls `GroqLLM` with this prompt and parses the response. On parse failure: return `{"entails": False, "confidence": 0.0, "explanation": "parse_failure"}` — treat parse failures as non-entailment. Log parse failures separately.

---

### Phase 4 — Section 4.3: GroundednessAgent Node

**File:** `agents/groundedness_agent.py`

**Instruction:** Implement `groundedness_agent(state: PipelineState) -> PipelineState`.

For each code in `state["codes"]`:
1. Retrieve the chunk text from Supabase by `passage_id`
2. Run `verify_quote()`. If False: immediately mark rejected with `rejection_reason = "quote_not_in_passage"`. Skip to step 4.
3. Run `check_entailment()`. If `entails=False` or confidence < threshold: mark rejected
4. Write to `groundedness_log` table
5. Update `codes` table: set `groundedness_status = "verified"` or `"rejected"`
6. Append to `state["verified_codes"]` or `state["rejected_codes"]`

After processing all codes: compute pass rate. If pass rate < `GROUNDEDNESS_PASS_RATE_WARNING (0.60)`: log a WARNING to the logger and add to `state["errors"]` with message "Groundedness pass rate below threshold — review prompt design". Do not stop the pipeline — surface the warning.

---

### Phase 4 — Audit: `tests/audit_phase4.py`

**Instruction:**
1. Verifies `groundedness_log` has entries for all codes — PASS/FAIL
2. Verifies no code has `groundedness_status = "pending"` after agent run — PASS/FAIL
3. Computes pass rate, verifies >= 60% — PASS/FAIL
4. Verifies rejected codes have `rejection_reason` populated — PASS/FAIL
5. Prints and saves: verified vs rejected count, pass rate, rejection reason breakdown, entailment confidence histogram — PASS/FAIL if output generated
6. Spot-check: prints 3 verified codes and 3 rejected codes side by side (code, quote, passage excerpt, reason) for human inspection

**Gate:** 4/5 must pass. The spot-check (6) is visual only — human should confirm rejected codes look genuinely ungrounded and verified codes look genuinely supported.

---

## Phase 5 — Clustering and Memo Generation

**What this phase does:** Implements ClusteringAgent — reduces verified code embeddings with UMAP, clusters with HDBSCAN, handles the oversized-cluster problem with GMM, generates structured memos per cluster, and writes clusters to Supabase.

**Significance:** This is the core of the CGT open coding → category formation process. The clusters produced here are what the research paper reports as the system's qualitative categories. The memos are the reasoning traces. The coherence scores are a key comparison metric against baselines.

**Packages needed this phase:** `umap-learn`, `hdbscan`, `scikit-learn` (all in requirements.txt)

---

### Phase 5 — Section 5.1: Embedding Retrieval for Codes

**File:** `agents/clustering_agent.py`

**Instruction:** Implement `get_code_embeddings(verified_codes: List[Dict]) -> Tuple[List[Dict], np.ndarray]`.

For each verified code, retrieve its source chunk's SPECTER2 embedding from Supabase by `passage_id`. Return the code dicts (enriched with embedding) and a numpy array of shape `(n_codes, 768)`.

Codes that have no corresponding chunk embedding (possible if a chunk was dropped during sensing due to errors) are excluded and logged. This should be rare but must be handled.

---

### Phase 5 — Section 5.2: UMAP + HDBSCAN

**File:** `agents/clustering_agent.py`

**Instruction:** Implement `run_clustering(embeddings: np.ndarray) -> Tuple[np.ndarray, np.ndarray, np.ndarray]` returning `(labels_hdbscan, embeddings_2d, embeddings_reduced)`.

Two UMAP passes as specified in architecture plan Section 5.5:
- 2D UMAP for visualisation only (`n_components=2`)
- High-dim UMAP for clustering input (`n_components=20` if n_codes >= 50 else `n_components=10`)

HDBSCAN settings: derive `min_cluster_size` from `max(FLOOR, int(n_codes * FRACTION))`. Use settings constants.

**Critical point — the oversized cluster handler:** After initial HDBSCAN, check if any label appears in more than `MAX_CLUSTER_SIZE_FRACTION * n_codes` codes. If yes:
1. Extract embeddings for that cluster only
2. Re-run UMAP (n_components=5 on this subset) + HDBSCAN with `min_cluster_size=2`
3. If still one cluster: run GMM with `n_components=3`, take argmax of `predict_proba` for hard assignment
4. Relabel these codes: original label becomes `{label}_0`, sub-clusters become `{label}_1`, `{label}_2`, etc.
5. Set a `parent_cluster` reference

This function returns updated labels incorporating any splits.

---

### Phase 5 — Section 5.3: Coherence Computation

**File:** `agents/clustering_agent.py`

**Instruction:** Implement `compute_cluster_coherence(embeddings: np.ndarray, labels: np.ndarray) -> Dict[int, float]`.

For each unique non-noise label: extract embeddings for that cluster, compute mean pairwise cosine similarity using `sklearn.metrics.pairwise.cosine_similarity`. Return dict mapping cluster_label → coherence_score.

Noise label (-1) gets coherence score 0.0 — not meaningful to compute.

---

### Phase 5 — Section 5.4: Cluster Memo Generation

**File:** `agents/clustering_agent.py`, `prompts/clustering_prompts.py`

**Instruction:** Implement `generate_cluster_memo(cluster_codes: List[Dict]) -> Dict`.

The memo prompt is defined in architecture plan Section 5.5. Implement it as a `PromptTemplate`. The input includes: all codes in the cluster with their verbatim quotes, the research query context.

The output is a JSON object with exactly these keys: `cluster_label`, `purpose`, `key_themes`, `representative_code`, `methodology_note`, `boundary_note`, `coherence_note`, `phase_in_gt`.

On parse failure: return a minimal memo `{"cluster_label": f"cluster_{cluster_index}", "purpose": "memo_generation_failed", ...}` — do not stop the pipeline on a memo failure.

Memos that generate for clusters with coherence < `CLUSTER_COHERENCE_WARNING_THRESHOLD`: add the cluster to `human_review_queue` with reason "low coherence cluster — review recommended".

---

### Phase 5 — Section 5.5: ClusteringAgent Node

**File:** `agents/clustering_agent.py`

**Instruction:** Implement `clustering_agent(state: PipelineState) -> PipelineState` orchestrating all the above. Write clusters to Supabase `clusters` table. Update `codes` table: set `cluster_id` on each verified code. Populate `state["clusters"]` and `state["noise_codes"]`.

---

### Phase 5 — Audit: `tests/audit_phase5.py`

**Instruction:**
1. Verifies `clusters` table has records — PASS/FAIL
2. Verifies noise rate <= `NOISE_RATE_WARNING` — PASS/FAIL (warning only, not hard fail — high noise may be a real research finding)
3. Verifies mean cluster coherence >= 0.35 — PASS/FAIL
4. Verifies no cluster label appears on more than 35% of codes after split handling — PASS/FAIL
5. Verifies all cluster memos have the required keys — PASS/FAIL
6. Generates and saves to `data/exports/`:
   - 2D UMAP scatter plot coloured by cluster
   - Coherence score bar chart
   - Cluster summary table (label, count, coherence, top codes)
   - Dendrogram of cluster centroids

**Gate:** 4/5 must pass (noise rate check is advisory). Visual outputs are human-inspected — the UMAP plot must show visually distinct cluster regions, not a uniform distribution.

---

## Phase 6 — Relational Agent and Knowledge Graph

**What this phase does:** Implements RelationalAgent — creates Neo4j nodes from clusters, identifies candidate edge pairs, labels edges via LLM, writes the knowledge graph.

**Significance:** The KG is the CGT "axial coding" output — it shows not just what categories exist but how they relate. This is a research contribution that none of the three baselines produce. The KG visualisation is a key figure for the paper.

**Packages needed this phase:** `neo4j` (already installed)

---

### Phase 6 — Section 6.1: Neo4j Node Creation

**File:** `agents/relational_agent.py`

**Instruction:** Implement `create_cluster_nodes(clusters: List[Dict], run_id: str)` that writes each cluster as a Neo4j node. Use the Cypher `MERGE` statement (not `CREATE`) so re-running doesn't duplicate. Node label: `Cluster`. Properties: all fields from the cluster dict that are scalar (no arrays in the merge key — use `cluster_id` as the merge key, then `SET` other properties).

All nodes for a run are namespaced with `run_id` as a property, enabling multiple runs to coexist.

---

### Phase 6 — Section 6.2: Edge Candidacy and LLM Labelling

**File:** `agents/relational_agent.py`, `prompts/relational_prompts.py`

**Instruction:** Implement `find_edge_candidates(clusters: List[Dict], embeddings: np.ndarray, labels: np.ndarray) -> List[Tuple[int, int]]`.

Two criteria as defined in architecture plan Section 5.6: cross-cluster cosine similarity above threshold, OR shared paper count >= minimum. Compute both and take the union. Cap the total number of candidate pairs at 50 (to control Groq costs) — if more than 50 pairs qualify, take the 50 with highest cross-cluster similarity.

Implement `label_edge(cluster_a: Dict, cluster_b: Dict, query: str) -> Dict` that calls the LLM with the relational labelling prompt (defined in architecture plan Section 5.6). Parse response JSON: `{"relation": str, "confidence": float, "direction": str}`.

---

### Phase 6 — Section 6.3: RelationalAgent Node

**File:** `agents/relational_agent.py`

**Instruction:** Implement `relational_agent(state: PipelineState) -> PipelineState`. Create all nodes, find edge candidates, label edges, write edges to Neo4j via Cypher `MERGE`. Populate `state["kg_nodes"]` and `state["kg_edges"]`.

If Neo4j is unavailable (`neo4j_client.available == False`): write the full graph spec to `data/exports/neo4j_graph_{run_id}.json` so it can be imported manually later. Log clearly: "Neo4j unavailable — graph written to export file."

---

### Phase 6 — Audit: `tests/audit_phase6.py`

**Instruction:**
1. Verifies Neo4j has nodes with matching `run_id` — PASS/FAIL (or export file exists if Neo4j unavailable)
2. Verifies edge count > 0 — PASS/FAIL
3. Verifies all edges have `relation` and `confidence` fields — PASS/FAIL
4. Verifies no self-loops (source == target) — PASS/FAIL
5. Generates and saves KG visualisation using `networkx` + `matplotlib`
6. Prints adjacency table to console and exports as CSV

**Gate:** 3/4 must pass.

---

## Phase 7 — Evaluation Baselines and Metrics

**What this phase does:** Implements the three comparison baselines and the shared metrics module. Runs all four methods on the same corpus and produces the comparison results table.

**Significance:** This is what the research paper's quantitative results section is based on. Without this phase, there is no comparison and no research claim. This phase uses no LLM calls for Baselines 1 and 2 — it is purely statistical.

**Packages needed this phase:** All clustering packages (already installed), `sklearn`

---

### Phase 7 — Section 7.1: Shared Metrics

**File:** `evaluation/metrics.py`

**Instruction:** Implement the following functions, each taking a list of `(embedding, cluster_label)` pairs as input:
- `cluster_coherence(embeddings, labels) -> float`: mean intra-cluster cosine similarity (identical to Phase 5's computation — reuse the function)
- `inter_cluster_distance(embeddings, labels) -> float`: mean pairwise cosine distance between cluster centroids
- `cluster_count_stability(embeddings, n_seeds=10) -> float`: run HDBSCAN 10 times with different random seeds, return std of cluster counts — lower is more stable
- `traceability_rate(codes: List[Dict]) -> float`: fraction of codes with a non-null, non-empty `verbatim_quote` — only meaningful for agent-based methods

Also implement `spot_check_sampler(codes: List[Dict], n=30) -> List[Dict]`: returns a random sample of n codes with their passages for human rating.

---

### Phase 7 — Section 7.2: Baseline Implementations

**Files:** `evaluation/baseline_tfidf.py`, `evaluation/baseline_embeddings.py`, `evaluation/baseline_single_agent.py`

**Instruction for baseline_tfidf.py:**
Use `sklearn.feature_extraction.text.TfidfVectorizer` on abstract + title texts. Use `sklearn.cluster.KMeans` with k selected by elbow method (try k=3 to k=12, pick by inertia elbow). Output cluster assignments. `traceability_rate = 0.0` for this baseline.

**Instruction for baseline_embeddings.py:**
Use `sentence-transformers/all-MiniLM-L6-v2` to embed abstract + title texts (not passage-inherited embeddings — this baseline embeds the document level, which is a common approach). Same UMAP + HDBSCAN settings as the main pipeline. `traceability_rate = 0.0`.

**Instruction for baseline_single_agent.py:**
Call Groq with a simplified coding prompt (no verbatim quote requirement, no self-consistency, just `{"code": str, "confidence": float}`). Then cluster using SPECTER2 passage-inherited embeddings + HDBSCAN (identical to main pipeline clustering). This isolates the contribution of groundedness verification specifically. `traceability_rate` = fraction of codes where the response happened to include a quote-like phrase (compute heuristically).

---

### Phase 7 — Audit: `tests/audit_phase7.py`

**Instruction:**
1. Verifies all three baselines run to completion on the test corpus — PASS/FAIL each
2. Verifies the main pipeline and all baselines produce at least 2 clusters — PASS/FAIL
3. Generates and saves comparison table as `data/exports/baseline_comparison_{run_id}.csv`:
   | Method | Clusters | Coherence | Inter-cluster dist | Stability | Traceability |
4. Generates comparison bar chart (one bar group per metric, 4 bars per group)
5. Saves spot-check sample for human rating to `data/exports/spot_check_{run_id}.csv`

**Human action required:** The human must rate the spot-check sample. Open `spot_check_{run_id}.csv`, read each (code, passage) pair, rate validity 1-5. Save as `spot_check_{run_id}_rated.csv`. The final accuracy metric is computed from this file.

**Gate:** All baselines must run. The comparison table must be generated. Human rating is not a gate (it takes time) but must be completed before the research paper results section can be written.

---

## Phase 8 — Pipeline Wiring and main.py

**What this phase does:** Wires all agents into the LangGraph StateGraph. Implements `main.py`. Tests the full end-to-end pipeline.

**Significance:** This is integration. Individual agents have been tested in isolation. This phase verifies they connect correctly — state flows between them, checkpointing works, human intervention points work, and the pipeline completes without errors on a real query.

---

### Phase 8 — Section 8.1: State Definition

**File:** `graph/state.py`

**Instruction:** Implement the complete `PipelineState` TypedDict exactly as defined in architecture plan Section 4. Add a `total_elapsed_seconds` field for run timing.

---

### Phase 8 — Section 8.2: Pipeline Graph

**File:** `graph/pipeline.py`

**Instruction:** Implement the LangGraph `StateGraph` with:
- Nodes: `ingest_agent`, `sensing_agent`, `coding_agent`, `groundedness_agent`, `clustering_agent`, `relational_agent`
- Edges: sequential as defined in architecture plan Section 6
- Conditional edge after `groundedness_agent`: if `len(verified_codes) == 0` → route to an `error_handler` node (logs fatal error, writes state snapshot, raises); else → continue to `clustering_agent`
- Conditional edge after `clustering_agent`: if `len(clusters) == 0` → route to `error_handler`; else → continue
- Checkpointer: `langgraph.checkpoint.memory.MemorySaver`

The `error_handler` node writes the current state to `data/exports/error_state_{run_id}.json` and raises a `RuntimeError` with a clear message.

---

### Phase 8 — Section 8.3: main.py

**File:** `main.py`

**Instruction:** Implement `main.py` as a CLI entry point using `argparse`:
- `--query` (required): research query string
- `--tag` (required): short alphanumeric label for this run
- `--max-papers` (optional, default 40)
- `--auto-accept` (flag): skip human corpus confirmation
- `--resume` (optional): `run_id` string to resume an interrupted run
- `--skip-baselines` (flag): skip evaluation baselines (for fast development runs)

On start: generate `run_id = f"{tag}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"`. Insert into `runs` table. Invoke pipeline. On completion: update `runs` table with status and timestamps. Print summary: papers, chunks, codes, verified codes, clusters, KG edges, elapsed time.

---

### Phase 8 — Final Audit: `tests/audit_phase8.py`

**Instruction:** Full end-to-end audit on a small query (`max_papers=5`):
1. Runs `python main.py --query "grounded theory coding" --tag "audit_test" --max-papers 5 --auto-accept --skip-baselines`
2. Verifies `runs` table shows `status = "complete"` for the audit run — PASS/FAIL
3. Verifies all intermediate tables have records linked to the audit `run_id` — PASS/FAIL per table (papers, chunks, codes, groundedness_log, clusters)
4. Verifies Neo4j has nodes for the audit run — PASS/FAIL
5. Verifies all 6 test script outputs were generated in `data/exports/` — PASS/FAIL
6. Runs pipeline again with same run_id using `--resume` — verifies it completes without errors (idempotency check) — PASS/FAIL
7. Verifies no `ERROR` level log entries in `pipeline_{date}.log` for the audit run — PASS/FAIL (warnings are acceptable)

Prints: `Phase 8 Audit (End-to-End): X/7 checks passed`

**Gate:** 6/7 must pass. If the resume test (6) fails, that is a critical issue — checkpointing must work for a research pipeline that may run for hours.

---

## Appendix A — Human Actions Summary

All actions the human must perform manually (not delegatable to the agent):

| Phase | Action |
|---|---|
| Phase 0 | Create Supabase project, enable pgvector |
| Phase 0 | Create Neo4j AuraDB free instance |
| Phase 0 | Create Groq API key |
| Phase 0 | Create HuggingFace token |
| Phase 0 | Copy `.env.example` to `.env`, fill in all keys |
| Phase 0 | Run `schema.sql` in Supabase SQL Editor |
| Phase 0 | Install requirements: `pip install -r requirements.txt` |
| Phase 0 | Run `audit_phase0.py`, confirm 6/7 pass |
| Phase 2 | Inspect UMAP plot — confirm visual cluster structure |
| Phase 3 | Review 10-code sample — confirm in-vivo grounding |
| Phase 4 | Inspect spot-check of verified vs rejected codes |
| Phase 5 | Inspect UMAP cluster plot — confirm visual separation |
| Phase 7 | Rate spot-check sample (1-5 per code-passage pair) |
| Phase 7 | Complete `spot_check_{run_id}_rated.csv` |

---

## Appendix B — Environment Variables Reference

```
SUPABASE_URL              Project URL from Supabase dashboard
SUPABASE_ANON_KEY         Anon key (read-only operations)
SUPABASE_SERVICE_ROLE_KEY Service role key (all write operations)
NEO4J_URI                 bolt:// URI from AuraDB dashboard
NEO4J_USER                Usually "neo4j"
NEO4J_PASSWORD            Set during AuraDB instance creation
GROQ_API_KEY              From console.groq.com
HUGGINGFACE_TOKEN         Read token from huggingface.co/settings/tokens
```

---

## Appendix C — Phase Completion Checklist

| Phase | Description | Audit Script | Gate |
|---|---|---|---|
| Phase 0 | Base setup, connections, schema | `audit_phase0.py` | 6/7 checks |
| Phase 1 | Ingest: OpenAlex + DOAJ + Supabase | `audit_phase1.py` | 5/5 checks |
| Phase 2 | Sensing: chunking + SPECTER2 embeddings | `audit_phase2.py` | 6/6 + visual |
| Phase 3 | Coding: CoT open coding via Groq | `audit_phase3.py` | 5/6 checks |
| Phase 4 | Groundedness verification | `audit_phase4.py` | 4/5 checks |
| Phase 5 | Clustering: UMAP + HDBSCAN + memos | `audit_phase5.py` | 4/5 + visual |
| Phase 6 | Relational: Neo4j KG construction | `audit_phase6.py` | 3/4 checks |
| Phase 7 | Evaluation baselines + metrics | `audit_phase7.py` | all baselines run |
| Phase 8 | Pipeline wiring + end-to-end | `audit_phase8.py` | 6/7 checks |

---

*This document is the complete implementation guide for Phase 1 MVP. The SSOT for all architectural decisions, threshold values, and design rationale is `architecture-workflow-plan.md`. When this document and the architecture plan conflict, the architecture plan governs.*