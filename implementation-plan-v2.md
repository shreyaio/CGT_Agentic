# CGT Multi-Agent Pipeline — Implementation Plan v2
## Reflexive, Epistemically-Calibrated Computational Grounded Theory

**Author:** Shreya Shah, SPIT — May 2026
**References:** `architecture-workflow-plan-v2.md` (SSOT for all architectural decisions)
**Built On:** Phase 1 MVP (fully implemented — see `architecture-workflow-plan.md` + `implementation-plan.md`)
**Purpose:** Step-by-step implementation guide for v2, phase-by-phase, with audit gates
**Audience:** Developer agent + human researcher working in the existing Phase 1 Python venv

---

## Agent Rules

Before beginning any phase, the agent must internalize and follow these rules without exception:

1. **V1 is the foundation.** Phase 1 is fully implemented. Do not re-implement any MVP component unless this document explicitly says `MODIFY FROM MVP`. Read the MVP files before touching them.
2. **SSOT governs.** All architectural decisions are in `architecture-workflow-plan-v2.md`. When this document and the SSOT conflict, the SSOT governs. When this document and the MVP implementation plan conflict on structure, this document governs.
3. **No over-engineering.** Write concise, purposeful code. No class hierarchies for things that are functions. No abstractions that aren't used in at least two places. Target 80–150 lines per file; never exceed 250 without a documented reason.
4. **One responsibility per file.** Each agent file does one thing. Each utility file exposes one concern. If a file is doing two things, split it.
5. **Settings, not magic numbers.** All thresholds, model names, batch sizes, and paths come from `config/settings.py`. No hardcoded constants in agent or utility files.
6. **Log, don't print.** Agent files use `get_logger(__name__)`. No bare `print()` in agent code. Observability output (stage summaries) goes through `utils/observability.py`.
7. **Fail loudly at the item level, silently at the stage level.** Individual item failures (one chunk, one code, one paper) are logged and skipped. Stage-level failures raise exceptions.
8. **DB is wiped at run start.** At the beginning of every pipeline run, all rows in all pipeline tables are deleted for the current `run_id`. No accumulation of stale data across runs. Table schemas are never dropped.
9. **ISR logging is not optional.** Every LLM call writes to `isr_genai_log`. Missing entries are a research integrity issue.
10. **Audit gates are blocking.** No phase begins until the previous phase's audit passes. The audit script determines pass/fail; the human does not override it.

---

## How to Read This Document

Each phase states:
- **What it does** and why it matters
- **Which files are touched** (RETAIN / MODIFY / NEW)
- **Section-by-section implementation instructions** with critical code notes
- **Audit gate** with pass criteria

When a section says `RETAIN FROM MVP`, do not open that file. When it says `MODIFY FROM MVP`, open the file, read it, and apply only the specified delta. When it says `NEW IN V2`, implement from scratch.

---

## Base Setup — New Dependencies and Infrastructure

**What this does:** Adds v2-specific packages, new environment variables, new top-level `outputs/` directory, the v2 Supabase migration, and verifies everything is in place before phased work begins. This is the prerequisite for all subsequent phases.

**Human actions required before the agent starts:**

1. Add `UNPAYWALL_EMAIL=your@email.com` to `.env` (no account needed, just a valid email for the Unpaywall API).
2. Ensure venv is active.
3. After agent writes updated `requirements.txt`, run `pip install -r requirements.txt`.
4. After agent writes `schema_v2_migration.sql`, run it in the Supabase SQL Editor.
5. Run `python -m spacy download en_core_web_sm` (one-time, ~10MB).
6. Run `mkdir -p outputs` in project root if it does not exist.

---

### Base Setup — Section B.1: Updated requirements.txt

**File:** `requirements.txt` — MODIFY FROM MVP

Append the following packages to the existing `requirements.txt`. Do not remove any existing entry.

```
# V2 additions
faiss-cpu>=1.8.0,<2.0.0
bertopic>=0.16.0,<0.17.0
keybert>=0.8.0,<0.9.0
scipy>=1.13.0,<2.0.0
rich>=13.7.0,<14.0.0
spacy>=3.7.0,<4.0.0
tabulate>=0.9.0,<1.0.0
```

**Note:** `torch`, `transformers`, and `sentence-transformers` are already present from Phase 1. The DeBERTa NLI model (`cross-encoder/nli-deberta-v3-base`, ~180MB) is downloaded automatically on first use from HuggingFace and cached locally. No manual download step.

---

### Base Setup — Section B.2: Updated .env.example

**File:** `.env.example` — MODIFY FROM MVP

Add the following line:
```
UNPAYWALL_EMAIL=   # Your email. Required for Unpaywall full-text API. No account needed.
```

---

### Base Setup — Section B.3: Updated config/settings.py

**File:** `config/settings.py` — MODIFY FROM MVP

Append the following sections to the existing settings file. Do not remove or change any existing constant.

```python
# ─── V2: QUERY EXPANSION ─────────────────────────────────────────────
QUERY_EXPANSION_ENABLED = True
QUERY_EXPANSION_MAX_INCLUDE_TERMS = 8
QUERY_EXPANSION_MAX_EXCLUDE_TERMS = 10

# ─── V2: RELEVANCE PRE-FILTERING ─────────────────────────────────────
RELEVANCE_FILTER_ENABLED = True
RELEVANCE_THRESHOLD_SIGMA = 0.75  # papers below mean - sigma*std are flagged

# ─── V2: SALIENCE PRE-FILTERING ──────────────────────────────────────
SALIENCE_TOP_FRACTION = 0.35
SALIENCE_TFIDF_WEIGHT = 0.5
SALIENCE_KEYWORD_WEIGHT = 0.5
METHODOLOGICAL_INDICATORS = [
    "framework", "approach", "finding", "contribution", "model",
    "theory", "evidence", "analysis", "procedure", "validation",
    "method", "result", "implication", "construct", "mechanism",
    "phenomenon", "category", "theme", "pattern", "concept",
    "proposition", "hypothesis", "design", "observation", "insight"
]

# ─── V2: BERTOPIC + KEYBERT ──────────────────────────────────────────
BERTOPIC_NR_TOPICS = "auto"
BERTOPIC_TOP_N_WORDS = 10
BERTOPIC_OUTLIER_MIN_PROBABILITY = 0.20
KEYBERT_NGRAM_RANGE = (2, 4)
KEYBERT_TOP_N = 5
KEYBERT_NR_CANDIDATES = 20
BERTOPIC_RANDOM_SEED = 42

# ─── V2: GROUNDEDNESS (NLI-BASED) ────────────────────────────────────
NLI_MODEL = "cross-encoder/nli-deberta-v3-base"
NLI_MODEL_LOCAL_CACHE = True
GROUNDEDNESS_ALPHA = 0.25   # semantic support weight
GROUNDEDNESS_BETA = 0.55    # entailment weight
GROUNDEDNESS_GAMMA = 0.20   # contradiction penalty weight
GROUNDEDNESS_VERIFIED_PERCENTILE = 60
GROUNDEDNESS_REJECTED_PERCENTILE = 30
CONTRADICTION_RETRIEVAL_K = 5
CONTRADICTION_SIM_LOWER = 0.30
CONTRADICTION_SIM_UPPER = 0.50

# ─── V2: OUTPUTS + FULLTEXT ──────────────────────────────────────────
OUTPUTS_DIR = "outputs"
FULLTEXT_SOURCES = ["doaj", "unpaywall", "oa_url"]

# ─── V2: OBSERVABILITY ───────────────────────────────────────────────
LIVE_PROGRESS = True  # set False to disable rich live display in CI/batch runs
```

---

### Base Setup — Section B.4: Supabase Schema Migration

**File:** `db/schema_v2_migration.sql` — NEW IN V2

Write the ALTER TABLE and CREATE TABLE statements exactly as specified in SSOT Section 3. Wrap all statements in a transaction.

```sql
BEGIN;

-- papers table additions
ALTER TABLE papers
  ADD COLUMN IF NOT EXISTS specter2_relevance_score float,
  ADD COLUMN IF NOT EXISTS relevance_flagged boolean DEFAULT false,
  ADD COLUMN IF NOT EXISTS fulltext_source text,
  ADD COLUMN IF NOT EXISTS unpaywall_oa_url text,
  ADD COLUMN IF NOT EXISTS fulltext_retrieval_attempted boolean DEFAULT false;

-- codes table additions
ALTER TABLE codes
  ADD COLUMN IF NOT EXISTS semantic_support_score float,
  ADD COLUMN IF NOT EXISTS entailment_score float,
  ADD COLUMN IF NOT EXISTS contradiction_score float,
  ADD COLUMN IF NOT EXISTS groundedness_score float,
  ADD COLUMN IF NOT EXISTS epistemic_status text,
  ADD COLUMN IF NOT EXISTS candidate_codes jsonb,
  ADD COLUMN IF NOT EXISTS coding_method text;

-- clusters table additions
ALTER TABLE clusters
  ADD COLUMN IF NOT EXISTS epistemic_distribution jsonb,
  ADD COLUMN IF NOT EXISTS bertopic_top_words text[],
  ADD COLUMN IF NOT EXISTS is_tension_cluster boolean DEFAULT false;

-- new tables
CREATE TABLE IF NOT EXISTS query_expansions (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  run_id text NOT NULL,
  original_query text,
  include_terms text[],
  exclude_terms text[],
  adjacent_domains text[],
  not_relevant_domains text[],
  constructed_query text,
  llm_model text,
  created_at timestamptz DEFAULT now()
);

CREATE TABLE IF NOT EXISTS salience_scores (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  run_id text NOT NULL,
  passage_id text REFERENCES chunks(passage_id),
  tfidf_score float,
  keyword_density_score float,
  composite_salience float,
  included boolean,
  created_at timestamptz DEFAULT now()
);

CREATE TABLE IF NOT EXISTS isr_genai_log (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  run_id text NOT NULL,
  stage text,
  purpose text,
  llm_model text,
  input_tokens_est integer,
  output_tokens_est integer,
  latency_ms integer,
  created_at timestamptz DEFAULT now()
);

-- reasoning_role column (needed for ISR log clarity)
ALTER TABLE isr_genai_log
  ADD COLUMN IF NOT EXISTS reasoning_role text;

-- groundedness versioning (needed for reproducibility across runs)
ALTER TABLE codes
  ADD COLUMN IF NOT EXISTS groundedness_version text DEFAULT 'v2';

-- updated_at for audit trail
ALTER TABLE codes
  ADD COLUMN IF NOT EXISTS updated_at timestamptz DEFAULT now();

ALTER TABLE clusters
  ADD COLUMN IF NOT EXISTS updated_at timestamptz DEFAULT now();

-- epistemic status constraint (allows null for legacy Phase 1 codes)
ALTER TABLE codes
  ADD CONSTRAINT chk_epistemic_status
  CHECK (
    epistemic_status IS NULL OR epistemic_status IN (
      'grounded', 'contested', 'isolated', 'speculative', 'contradicted'
    )
  );

-- indexes
CREATE INDEX IF NOT EXISTS idx_codes_run_id ON codes(run_id);
CREATE INDEX IF NOT EXISTS idx_codes_epistemic_status ON codes(epistemic_status);
CREATE INDEX IF NOT EXISTS idx_salience_scores_run_id ON salience_scores(run_id);
CREATE INDEX IF NOT EXISTS idx_query_expansions_run_id ON query_expansions(run_id);
CREATE INDEX IF NOT EXISTS idx_isr_genai_log_run_id ON isr_genai_log(run_id);
CREATE INDEX IF NOT EXISTS idx_papers_relevance_flagged ON papers(relevance_flagged);

COMMIT;

```

**Human action:** Paste into Supabase SQL Editor → Run. Verify the new columns and tables appear before proceeding.

---

### Base Setup — Section B.5: New Directory Structure

**Instruction:** Create the following new files and directories. All new agent and utility files contain only a module docstring at this stage — implementations follow in subsequent phases.

```
agents/
├── query_expansion_agent.py    # NEW
├── salience_filter_agent.py    # NEW
├── bertopic_coding_agent.py    # NEW
└── groundedness_agent_v2.py   # NEW

utils/
├── nli_verifier.py             # NEW
├── faiss_retrieval.py          # NEW
├── observability.py            # NEW
├── isr_exporter.py             # NEW
└── fulltext_retriever.py       # NEW

prompts/
├── query_expansion_prompts.py  # NEW
└── bertopic_coding_prompts.py  # NEW

evaluation/
└── evaluation_agent.py         # NEW

tests/
├── test_salience.py            # NEW
├── test_groundedness_v2.py     # NEW
└── audit_v2.py                 # NEW

outputs/                        # NEW top-level directory (gitignored contents)
```

Add `outputs/` to `.gitignore`.

---

### Base Setup — Section B.6: DB Wipe Utility

**File:** `utils/db_wipe.py` — NEW IN V2

This utility is called at the start of every pipeline run. It deletes all rows in pipeline tables for the current `run_id`. Table schemas are never dropped. This ensures no stale data accumulates across runs.

```python
"""
db_wipe.py — Clears all pipeline data for a given run_id before a fresh run.
Table schemas are preserved; only row data is deleted.
"""

from db.supabase_client import get_client
from utils.logging_utils import get_logger

logger = get_logger(__name__)

PIPELINE_TABLES = [
    "isr_genai_log",
    "salience_scores",
    "query_expansions",
    "human_review_queue",
    "groundedness_log",
    "codes",
    "clusters",
    "chunks",
    "papers",
    "runs",
]

def wipe_run(run_id: str):
    """Delete all rows associated with run_id from all pipeline tables."""
    client = get_client()
    for table in PIPELINE_TABLES:
        try:
            client.table(table).delete().eq("run_id", run_id).execute()
            logger.info(f"Wiped {table} for run_id={run_id}")
        except Exception as e:
            logger.warning(f"Could not wipe {table}: {e}")
```

**Critical note:** `wipe_run` is called in `main.py` immediately after `run_id` is generated, before any pipeline stage runs. This ensures every run starts with a clean slate.

---

### Base Setup — Audit: `tests/audit_v2.py`

**Instruction:** Implement a standalone audit script that verifies the v2 environment before any phase begins.

Checks:
1. All new `requirements.txt` packages import correctly: `faiss`, `bertopic`, `keybert`, `scipy`, `rich`, `spacy` — PASS/FAIL each
2. `spaCy` model `en_core_web_sm` is loadable — PASS/FAIL
3. All new Supabase columns exist (query against `information_schema.columns`) — PASS/FAIL per table
4. All new Supabase tables exist (`query_expansions`, `salience_scores`, `isr_genai_log`) — PASS/FAIL per table
5. `UNPAYWALL_EMAIL` is set in environment and non-empty — PASS/FAIL
6. `outputs/` directory exists and is writable — PASS/FAIL
7. `db_wipe.py` runs without error on a dummy `run_id` — PASS/FAIL

Print: `V2 Base Setup Audit: X/7 checks passed`

**Gate:** All 7 must pass before Phase 1 of v2 begins.

---

## Phase 1 — Observability and ISR Logging Infrastructure

**What this phase does:** Implements `utils/observability.py` and the ISR logging helper used by all subsequent agents. Observability is built first because every subsequent phase depends on it for stage summary output and ISR log writes. Getting this right before agents are built avoids retrofitting.

**Files touched:** `utils/observability.py` (NEW), `utils/isr_exporter.py` (partial — ISR log writer only), `db/supabase_client.py` (add ISR log helper)

---

### Phase 1 — Section 1.1: Observability Module

**File:** `utils/observability.py` — NEW IN V2

Implement using `rich`. The module has two responsibilities: (1) print a stage-complete summary box to the terminal, (2) write the stage summary as a JSON line to the run log file.

Key function signature:
```python
def stage_complete(stage_name: str, metrics: dict, run_id: str, elapsed_s: float):
    """
    Prints a formatted stage summary using rich.Panel.
    Writes metrics as JSON to outputs/{run_id}/logs/pipeline_{run_id}.log
    """
```

The panel format mirrors the examples in SSOT Section 7 — use `rich.panel.Panel` with a `rich.table.Table` inside for key-value pairs. Use green checkmark `✓` for the stage name header.

Also implement:
```python
def pipeline_header(run_id: str, query: str, stages: list[str]):
    """Prints the pipeline start header with stage list."""
```

Keep the implementation under 80 lines. Rich handles all the heavy lifting.

---

### Phase 1 — Section 1.2: ISR Log Writer

**File:** `utils/isr_exporter.py` — partial implementation (log writer only; full export in Phase 7)

Implement a single function used by all agents to record LLM calls:

```python
def log_llm_call(run_id: str, stage: str, purpose: str, model: str,
                 input_tokens: int, output_tokens: int, latency_ms: int):
    """Write one row to isr_genai_log in Supabase."""
```

This function is called at the end of every `GroqLLM.call()` invocation. It is fire-and-forget — if the Supabase write fails, it logs a warning and continues. It never blocks the pipeline.

---

### Phase 1 — Audit

Checks:
1. Import `observability` — no errors — PASS/FAIL
2. Call `stage_complete("Test Stage", {"items": 5}, "test_run", 1.2)` — rich panel prints to terminal — PASS/FAIL
3. Log file created at `outputs/test_run/logs/pipeline_test_run.log` — PASS/FAIL
4. `log_llm_call` writes a row to `isr_genai_log` in Supabase — PASS/FAIL

**Gate:** All 4 must pass.

---

## Phase 2 — Query Expansion Agent (Stage 1)

**What this phase does:** Implements `QueryExpansionAgent` — makes a single structured LLM call to expand the research query into include/exclude/adjacent terms and constructs an enhanced OpenAlex search query. This is Stage 1 of the v2 pipeline.

**Files touched:** `agents/query_expansion_agent.py` (NEW), `prompts/query_expansion_prompts.py` (NEW), `graph/state.py` (MODIFY — add v2 fields), `graph/pipeline.py` (MODIFY — add Stage 1 node)

---

### Phase 2 — Section 2.1: State Extension

**File:** `graph/state.py` — MODIFY FROM MVP

Add the following fields to `PipelineState`. Do not remove or rename any existing field.

```python
# V2 additions to PipelineState TypedDict

# Stage 1 — Query Expansion
query_expansion: Optional[Dict]       # {include_terms, exclude_terms, adjacent_domains, constructed_query}
expanded_query: str                    # constructed OpenAlex query string

# Stage 3 — Salience
salience_filtered_passage_ids: List[str]   # passage_ids that passed salience filter

# Stage 4 — BERTopic
bertopic_clusters: List[Dict]          # raw BERTopic output before finalisation

# Stage 5 — Groundedness V2
groundedness_scores: List[Dict]        # {code_id, G, S, E, C, epistemic_status}
tension_cluster_ids: List[str]         # cluster_ids flagged as tension clusters

# V2 pipeline control
hi1_decisions: Dict                    # HI-1 human decisions
hi2_decisions: Dict                    # HI-2 human decisions
total_llm_calls: int                   # running count for ISR log
```

---

### Phase 2 — Section 2.2: Query Expansion Prompt

**File:** `prompts/query_expansion_prompts.py` — NEW IN V2

Implement a `ChatPromptTemplate` with:
- System: instructs the model to act as a bibliographic search specialist for academic literature
- User: presents the raw query and requests structured JSON output

Required output schema:
```json
{
  "include_terms": ["list of 4-8 specific academic terms that expand coverage"],
  "exclude_terms": ["list of domain-specific concepts that indicate off-topic papers, NOT generic stopwords"],
  "adjacent_domains": ["related fields that might yield relevant methodological insights"],
  "not_relevant_domains": ["fields that share terminology but are categorically different"],
  "constructed_openalex_query": "the full expanded Boolean query string for OpenAlex API"
}
```

**Critical prompt instruction to include:** `"exclude_terms must be named domain concepts (e.g., 'clinical trial', 'seismic activity', 'financial derivatives') not generic words. The goal is to filter papers from unrelated fields that share terminology with the query."`

Also implement `parse_query_expansion(response_text: str) -> Optional[Dict]` — strips markdown fences, parses JSON, validates required keys. Returns `None` on failure.

---

### Phase 2 — Section 2.3: QueryExpansionAgent Node

**File:** `agents/query_expansion_agent.py` — NEW IN V2

```python
def query_expansion_agent(state: PipelineState) -> PipelineState:
    """Stage 1: Expand the research query using one structured LLM call."""
```

Steps:
1. If `QUERY_EXPANSION_ENABLED` is False in settings: set `state["expanded_query"] = state["query"]` and return immediately.
2. Call `GroqLLM` with the query expansion prompt. Time the call.
3. Parse response. On failure: log warning, fall back to `expanded_query = query`, continue — never hard-fail on query expansion.
4. Write to `query_expansions` table.
5. Call `log_llm_call` for ISR log.
6. Set `state["query_expansion"]` and `state["expanded_query"]`.
7. Call `stage_complete("Stage 1 — Query Expansion", metrics, ...)`.
8. Increment `state["total_llm_calls"]`.

---

### Phase 2 — Audit

Checks:
1. Run `query_expansion_agent` with query `"grounded theory qualitative coding"` — returns non-empty `expanded_query` — PASS/FAIL
2. `query_expansions` table has one row for the test run — PASS/FAIL
3. `isr_genai_log` has one entry for this stage — PASS/FAIL
4. Observability panel printed to terminal — PASS/FAIL

**Gate:** 3/4 must pass. If LLM unavailable, the fallback (original query) is acceptable — log a warning.

---

## Phase 3 — Modified IngestAgent (Stage 2)

**What this phase does:** Extends the MVP `IngestAgent` with (a) Unpaywall + OA URL fallback for full-text retrieval and (b) SPECTER2 relevance scoring and pre-filtering of papers. The MVP DOAJ logic is retained exactly; these are additive changes.

**Files touched:** `agents/ingest_agent.py` (MODIFY), `utils/fulltext_retriever.py` (NEW), `human_loop/review_cli.py` (MODIFY — HI-1 upgrade)

---

### Phase 3 — Section 3.1: Extended Full-Text Retrieval

**File:** `utils/fulltext_retriever.py` — NEW IN V2

Implement `attempt_fulltext(paper: Dict, doi: str) -> Tuple[Optional[str], str]` returning `(local_pdf_path_or_None, source_label)`.

The function tries sources in the order specified by `FULLTEXT_SOURCES`:

1. **DOAJ:** Call the existing `fetch_doaj_fulltext` logic (move from `ingest_agent.py` into this module so it is reusable). Source label: `"doaj"`.
2. **Unpaywall:** `GET https://api.unpaywall.org/v2/{doi}?email={UNPAYWALL_EMAIL}`. Parse `best_oa_location.url_for_pdf`. Source label: `"unpaywall"`.
3. **OA URL:** Use `open_access.oa_url` from the OpenAlex paper record directly. Source label: `"oa_url"`.

On each source: if a PDF URL is found, call `download_pdf(url, doi)`. If download succeeds, return immediately. If download fails, try next source. If all fail: return `(None, "abstract_only")`.

Keep total lines under 80. Each source is a small try-except block.

---

### Phase 3 — Section 3.2: Relevance Scoring Sub-step

**File:** `agents/ingest_agent.py` — MODIFY FROM MVP

After all papers are fetched and before the HI-1 pause, add a relevance scoring sub-step. This goes at the end of the existing `fetch_and_save_papers` function, before returning.

```python
def score_relevance(papers: List[Dict], query: str, embedding_model) -> List[Dict]:
    """
    Embed each paper's title+abstract and the query.
    Score cosine similarity. Flag papers below adaptive threshold.
    Mutates papers in-place, adds 'specter2_relevance_score' and 'relevance_flagged'.
    """
    texts = [f"{p['title']} {p.get('abstract','')}" for p in papers]
    texts.append(query)
    embeddings = embedding_model.embed_texts(texts)
    query_emb = np.array(embeddings[-1])
    paper_embs = np.array(embeddings[:-1])
    scores = cosine_similarity([query_emb], paper_embs)[0]
    threshold = scores.mean() - RELEVANCE_THRESHOLD_SIGMA * scores.std()
    for i, paper in enumerate(papers):
        paper["specter2_relevance_score"] = float(scores[i])
        paper["relevance_flagged"] = bool(scores[i] < threshold)
    return papers
```

**Integration:** The embedding model instance is passed in from the pipeline state initialisation (load once, reuse). Update the Supabase upsert to include the two new columns (`specter2_relevance_score`, `relevance_flagged`).

**Also in this section:** Replace the DOAJ-only download call with `fulltext_retriever.attempt_fulltext(paper, doi)`. Update `fulltext_source` column accordingly.

---

### Phase 3 — Section 3.3: HI-1 Upgrade

**File:** `human_loop/review_cli.py` — MODIFY FROM MVP

Replace the MVP's plain-text corpus prompt with a `rich`-formatted display. Use `rich.table.Table` for the corpus table, `rich.panel.Panel` for the header, and `rich.console.Console` for output.

Show flagged papers prominently with a `⚠ FLAGGED` marker and their relevance score in red.

Options displayed:
- `[a]` Accept all and continue
- `[e]` Exclude specific papers (by number)
- `[r]` Re-run with different query (sets a flag in state to route back to Stage 1 — handled in pipeline routing)
- `[q]` Quit

Every decision must be written to:
1. `human_review_queue` table (status: `accepted` / `excluded`)
2. `outputs/{run_id}/isr_appendix/human_decisions_log.json` (append, create if not exists)

The `--auto-accept` flag skips this prompt and accepts all papers, but still writes a log entry noting automatic acceptance.

---

### Phase 3 — Audit

Checks:
1. Run IngestAgent with test query `"computational grounded theory"` — at least 3 papers returned — PASS/FAIL
2. All papers have `specter2_relevance_score` populated in Supabase — PASS/FAIL
3. At least one `fulltext_source` value is populated (any value including `"abstract_only"`) — PASS/FAIL
4. `fulltext_retriever.attempt_fulltext` can be called without import errors — PASS/FAIL
5. HI-1 displays correctly in terminal (run with `--auto-accept` for automation) — PASS/FAIL
6. `human_decisions_log.json` created in `outputs/{run_id}/isr_appendix/` — PASS/FAIL

**Gate:** 5/6 must pass.

---

## Phase 4 — Salience Filter Agent (Stage 3)

**What this phase does:** Implements `SalienceFilterAgent` — scores all chunks for analytical salience using TF-IDF and methodological keyword density, retains the top fraction, and writes scores to Supabase. This reduces the chunk set before BERTopic and SPECTER2 embedding, making both faster and more focused.

**Files touched:** `agents/salience_filter_agent.py` (NEW), `tests/test_salience.py` (NEW)

---

### Phase 4 — Section 4.1: SalienceFilterAgent Implementation

**File:** `agents/salience_filter_agent.py` — NEW IN V2

```python
def salience_filter_agent(state: PipelineState) -> PipelineState:
    """
    Stage 3: Score all chunks for salience using TF-IDF + keyword density.
    Filter to top fraction. Write scores to salience_scores table.
    """
```

Implementation steps:

1. Query Supabase `chunks` for all chunks belonging to the current run's `paper_ids`. Retrieve `passage_id` and `text`.
2. Fit a corpus-level `TfidfVectorizer` (sklearn) on all chunk texts. Extract noun phrases from each chunk using `spaCy` `en_core_web_sm`. For each chunk, compute mean TF-IDF weight of its extracted tokens.
3. Compute keyword density: count occurrences of `METHODOLOGICAL_INDICATORS` terms in each chunk text (case-insensitive), normalise by word count.
4. Composite: `S = SALIENCE_TFIDF_WEIGHT * tfidf_score + SALIENCE_KEYWORD_WEIGHT * keyword_density`.
5. Adaptive cutoff: `threshold = mean(S) + 0.2 * std(S)`. Mark `included = S >= threshold`.
6. Batch-upsert all salience records to `salience_scores` table.
7. Set `state["salience_filtered_passage_ids"]` to the list of `included` passage IDs.
8. Export scores to `outputs/{run_id}/coding/salience_scores.csv`.
9. Call `stage_complete`.

**Note on spaCy efficiency:** Load the spaCy model once at the top of the file using `nlp = spacy.load("en_core_web_sm", disable=["ner", "parser"])`. Disable unused components. Process chunks in batches using `nlp.pipe(texts, batch_size=50)`.

---

### Phase 4 — Section 4.2: Test Script

**File:** `tests/test_salience.py` — NEW IN V2

Standalone inspection script:
- Print: total chunks, included count, excluded count, adaptive threshold value
- Plot: histogram of salience scores with threshold line marked — save to `outputs/{run_id}/coding/salience_histogram.png`
- Print: top 5 highest-salience chunk excerpts (first 100 chars)
- Print: bottom 5 lowest-salience chunk excerpts

---

### Phase 4 — Audit

Checks:
1. `salience_scores` table populated for test run — PASS/FAIL
2. `included` count is between 20% and 60% of total chunks (sanity check on adaptive threshold) — PASS/FAIL
3. `state["salience_filtered_passage_ids"]` is non-empty list — PASS/FAIL
4. `salience_scores.csv` exists in outputs folder — PASS/FAIL
5. Test script runs and produces histogram — PASS/FAIL

**Gate:** 4/5 must pass.

---

## Phase 5 — Modified SensingAgent + NLI + FAISS Utilities (Stages 3b, 5 prep)

**What this phase does:** Modifies `SensingAgent` to embed only salience-filtered chunks. Implements `nli_verifier.py` and `faiss_retrieval.py` which are dependencies of Stage 5. Building these utilities before Stage 4 ensures Stage 5 has everything it needs when BERTopic coding completes.

**Files touched:** `agents/sensing_agent.py` (MODIFY), `utils/nli_verifier.py` (NEW), `utils/faiss_retrieval.py` (NEW)

---

### Phase 5 — Section 5.1: Modified SensingAgent

**File:** `agents/sensing_agent.py` — MODIFY FROM MVP

The MVP SensingAgent embedded all chunks. In v2, it reads `state["salience_filtered_passage_ids"]` and embeds only those chunks.

Delta from MVP:
```python
# Before embedding loop, add:
filtered_ids = set(state.get("salience_filtered_passage_ids", []))
chunks_to_embed = [c for c in all_chunks if c["passage_id"] in filtered_ids]
# Then proceed with existing embed_batch logic on chunks_to_embed
```

Everything else in `sensing_agent.py` — chunking, SPECTER2 loading, fallback logic, Supabase write — is unchanged.

Update the observability output to include `chunks_to_embed` count and `fallback_count`.

---

### Phase 5 — Section 5.2: NLI Verifier

**File:** `utils/nli_verifier.py` — NEW IN V2

Singleton pattern — model loaded once at module level.

```python
"""
nli_verifier.py — Local DeBERTa NLI inference. Zero API calls.
Model: cross-encoder/nli-deberta-v3-base (~180MB, downloaded on first use).
"""
from transformers import AutoTokenizer, AutoModelForSequenceClassification
import torch, numpy as np
from config.settings import NLI_MODEL

_tokenizer = None
_model = None

def _load():
    global _tokenizer, _model
    if _model is None:
        _tokenizer = AutoTokenizer.from_pretrained(NLI_MODEL)
        _model = AutoModelForSequenceClassification.from_pretrained(NLI_MODEL)
        _model.eval()

def score_entailment(premise: str, hypothesis: str) -> dict:
    """Returns {'entailment': float, 'neutral': float, 'contradiction': float}."""
    _load()
    inputs = _tokenizer(premise, hypothesis, return_tensors="pt",
                        truncation=True, max_length=512)
    with torch.no_grad():
        logits = _model(**inputs).logits
    probs = torch.softmax(logits, dim=-1).squeeze().tolist()
    # DeBERTa NLI label order: contradiction=0, neutral=1, entailment=2
    return {"contradiction": probs[0], "neutral": probs[1], "entailment": probs[2]}
```

**Note:** DeBERTa label order varies by model checkpoint. The `cross-encoder/nli-deberta-v3-base` checkpoint uses `{contradiction, neutral, entailment}` ordering. Verify this against the model card on first use and add an assertion in the audit.

---

### Phase 5 — Section 5.3: FAISS Retrieval

**File:** `utils/faiss_retrieval.py` — NEW IN V2

```python
"""
faiss_retrieval.py — FAISS index builder and retrieval for chunk embeddings.
Uses IndexFlatIP (inner product) on L2-normalised vectors = cosine similarity.
"""
import faiss, numpy as np
from typing import Tuple

def build_index(embeddings: np.ndarray) -> faiss.Index:
    """Build and return a FAISS flat inner-product index."""
    emb = embeddings.astype("float32")
    faiss.normalize_L2(emb)
    index = faiss.IndexFlatIP(emb.shape[1])
    index.add(emb)
    return index

def search_top_k(index: faiss.Index, query: np.ndarray, k: int) -> Tuple[np.ndarray, np.ndarray]:
    """Returns (similarities, indices) for top-k nearest neighbours."""
    q = query.astype("float32").reshape(1, -1)
    faiss.normalize_L2(q)
    sims, idxs = index.search(q, k)
    return sims[0], idxs[0]

def search_in_sim_range(index: faiss.Index, query: np.ndarray,
                        sim_lower: float, sim_upper: float, k: int) -> Tuple[np.ndarray, np.ndarray]:
    """Retrieve k nearest neighbours within a cosine similarity range."""
    sims, idxs = search_top_k(index, query, index.ntotal)
    mask = (sims >= sim_lower) & (sims <= sim_upper)
    filtered_sims = sims[mask][:k]
    filtered_idxs = idxs[mask][:k]
    return filtered_sims, filtered_idxs
```

---

### Phase 5 — Audit

Checks:
1. SensingAgent only embeds salience-filtered chunks — verify chunk count in `chunks` table matches `salience_filtered_passage_ids` count — PASS/FAIL
2. `nli_verifier.score_entailment("The cat sat.", "An animal was resting.")` returns dict with three keys summing to ~1.0 — PASS/FAIL
3. `faiss_retrieval.build_index` on a 10×768 random array — no errors, `index.ntotal == 10` — PASS/FAIL
4. `faiss_retrieval.search_top_k` returns 3 results for k=3 — PASS/FAIL

**Gate:** All 4 must pass. If NLI model download is slow, this phase's audit may take a few minutes on first run — that is expected.

---

## Phase 6 — BERTopic Coding Agent (Stage 4)

**What this phase does:** Implements `BERTopicCodingAgent` — the core of v2's LLM-efficient coding strategy. Uses pre-computed SPECTER2 embeddings + BERTopic for cluster-first topic modelling, KeyBERT for grounded candidate keyphrases, and one LLM call per cluster (not per passage) for code refinement and memo generation.

**Files touched:** `agents/bertopic_coding_agent.py` (NEW), `prompts/bertopic_coding_prompts.py` (NEW)

---

### Phase 6 — Section 6.1: BERTopic Coding Prompt

**File:** `prompts/bertopic_coding_prompts.py` — NEW IN V2

Implement a `ChatPromptTemplate` for cluster-level code labelling. The prompt receives:
- BERTopic c-TF-IDF top words for the cluster
- KeyBERT candidate keyphrases (these are text-grounded by construction)
- 3–5 representative chunk texts (closest to cluster centroid)
- The original research query for context

The prompt instructs the model to:
1. Select or refine the best 2–6 word code from the KeyBERT candidates (prefer in-vivo phrasing)
2. Generate a verbatim quote from one of the representative passages supporting the code
3. Produce the cluster memo (same JSON schema as MVP: `cluster_label`, `purpose`, `key_themes`, `representative_code`, `methodology_note`, `boundary_note`, `coherence_note`, `phase_in_gt`)

Output schema:
```json
{
  "code": "2-6 word code",
  "verbatim_quote": "exact quote from one of the provided passages",
  "reasoning": "one sentence",
  "confidence": 0.0–1.0,
  "in_vivo": true/false,
  "memo": { ...cluster memo fields... }
}
```

Also implement `parse_bertopic_coding_response(text: str) -> Optional[Dict]`.

---

### Phase 6 — Section 6.2: BERTopicCodingAgent Implementation

**File:** `agents/bertopic_coding_agent.py` — NEW IN V2

```python
def bertopic_coding_agent(state: PipelineState) -> PipelineState:
    """
    Stage 4: BERTopic + KeyBERT + one LLM call per cluster.
    Produces codes, candidate keyphrases, cluster memos.
    """
```

Implementation steps:

**4a — Retrieve embeddings:**
Query Supabase `chunks` for all rows with `passage_id` in `state["salience_filtered_passage_ids"]`. Retrieve `text` and `embedding`. Build a numpy array of shape `(n_chunks, 768)` and a parallel list of texts.

**4b — BERTopic:**
```python
from bertopic import BERTopic
from umap import UMAP
from hdbscan import HDBSCAN

umap_model = UMAP(n_neighbors=UMAP_N_NEIGHBORS, n_components=UMAP_HIGH_DIM,
                  min_dist=UMAP_MIN_DIST, metric='cosine', random_state=BERTOPIC_RANDOM_SEED)
hdbscan_model = HDBSCAN(min_cluster_size=max(HDBSCAN_MIN_CLUSTER_SIZE_FLOOR,
                         int(n_chunks * HDBSCAN_MIN_CLUSTER_SIZE_FRACTION)),
                         min_samples=HDBSCAN_MIN_SAMPLES, metric='euclidean',
                         cluster_selection_method='eom', prediction_data=True)
topic_model = BERTopic(umap_model=umap_model, hdbscan_model=hdbscan_model,
                       nr_topics=BERTOPIC_NR_TOPICS, top_n_words=BERTOPIC_TOP_N_WORDS,
                       calculate_probabilities=True, verbose=False)
topics, probs = topic_model.fit_transform(texts, embeddings=embeddings)
```

Apply outlier reduction: `topics = topic_model.reduce_outliers(texts, topics, threshold=BERTOPIC_OUTLIER_MIN_PROBABILITY)`.

**4c — KeyBERT per cluster:**
```python
from keybert import KeyBERT
kw_model = KeyBERT()
```
For each unique topic (excluding -1 noise): concatenate texts of all member chunks. Extract `KEYBERT_TOP_N` keyphrases with `keyphrase_ngram_range=KEYBERT_NGRAM_RANGE`, `use_maxsum=True`, `nr_candidates=KEYBERT_NR_CANDIDATES`.

**4d — LLM call per cluster:**
For each cluster, select 3–5 representative chunks (closest to cluster centroid in embedding space using cosine similarity). Call Groq with the BERTopic coding prompt. Parse response. On parse failure: generate a minimal fallback code from the top KeyBERT keyphrase. Log ISR call.

**4e — Oversized cluster handling:**
After BERTopic completes, apply the same oversized-cluster check as the MVP `clustering_agent.py`. If any cluster exceeds `MAX_CLUSTER_SIZE_FRACTION`, extract that cluster's embeddings and texts, re-run BERTopic internally (min_cluster_size=2), re-apply KeyBERT and LLM labelling to sub-clusters.

**4f — Write to DB:**
- Write each code to `codes` table with `coding_method='bertopic_keybert'`, `candidate_codes=<keybert_keyphrases_as_json>`.
- Write each cluster to `clusters` table with `bertopic_top_words=<top_words_list>`.
- Set `state["bertopic_clusters"]` and `state["codes"]`.
- Call `stage_complete` with metrics: n_topics, noise_chunks, LLM calls used.

---

### Phase 6 — Audit

Checks:
1. `codes` table populated with `coding_method='bertopic_keybert'` — PASS/FAIL
2. All codes have non-empty `verbatim_quote` — PASS/FAIL
3. All codes have `candidate_codes` (jsonb) populated — PASS/FAIL
4. `clusters` table populated with `bertopic_top_words` — PASS/FAIL
5. Total LLM calls = number of clusters (1 per cluster) — verify against `isr_genai_log` count for Stage 4 — PASS/FAIL
6. No cluster contains more than `MAX_CLUSTER_SIZE_FRACTION` of all codes — PASS/FAIL

**Gate:** 5/6 must pass.

---

## Phase 7 — Groundedness Agent V2 (Stage 5)

**What this phase does:** Implements `GroundednessAgentV2` using local DeBERTa NLI and FAISS retrieval — zero API calls. Produces three-level groundedness scores (S, E, C), a composite G score, adaptive classification thresholds, and epistemic status labels per code.

**Files touched:** `agents/groundedness_agent_v2.py` (NEW), `tests/test_groundedness_v2.py` (NEW), `human_loop/review_cli.py` (MODIFY — HI-2 prompt)

---

### Phase 7 — Section 7.1: GroundednessAgentV2

**File:** `agents/groundedness_agent_v2.py` — NEW IN V2

```python
def groundedness_agent_v2(state: PipelineState) -> PipelineState:
    """
    Stage 5: Three-level groundedness using local NLI. Zero API calls.
    Assigns S, E, C scores and composite G. Classifies epistemic status.
    """
```

Implementation steps:

**5a — Build FAISS index:**
Retrieve all `(passage_id, embedding, text)` from Supabase `chunks` for the current run. Build FAISS index over all embeddings. Keep a parallel list of `(passage_id, text)` for lookup.

**5b — For each code in `state["codes"]`:**

*Level 1 — Semantic Support (S):*
Use the code's source chunk embedding (retrieved from Supabase by `passage_id`) as query. Call `search_top_k(index, code_embedding, k=5)`. `S = mean(top5_similarities)`.

*Level 2 — Entailment (E):*
Retrieve the source chunk text. Call `score_entailment(premise=source_text, hypothesis=code)`. `E = result["entailment"]`.

*Level 3 — Contradiction (C):*
Call `search_in_sim_range(index, code_embedding, CONTRADICTION_SIM_LOWER, CONTRADICTION_SIM_UPPER, k=CONTRADICTION_RETRIEVAL_K)`. For each candidate passage, call `score_entailment(candidate_text, code)`. `C = max(contradiction scores across candidates)`. If no candidates in range: `C = 0.0`.

*Composite:*
`G = GROUNDEDNESS_ALPHA * S + GROUNDEDNESS_BETA * E - GROUNDEDNESS_GAMMA * C`

**5c — Adaptive thresholds (computed over all G scores before classifying):**
```python
import numpy as np
from scipy import stats
g_scores = [r["G"] for r in all_results]
verified_threshold = np.percentile(g_scores, GROUNDEDNESS_VERIFIED_PERCENTILE)
rejected_threshold = np.percentile(g_scores, GROUNDEDNESS_REJECTED_PERCENTILE)
```

**5d — Epistemic status assignment:**
```python
def assign_epistemic_status(S, E, C) -> str:
    if E >= 0.6 and C <= 0.3 and S >= 0.5:   return "grounded"
    if E >= 0.6 and C >= 0.5 and S >= 0.5:   return "contested"
    if E >= 0.6 and C <= 0.3 and S < 0.5:    return "isolated"
    if E < 0.4 and C <= 0.3:                  return "speculative"
    if E < 0.4 and C >= 0.5:                  return "contradicted"
    return "contested"  # default for borderline cases
```

**5e — Write results:**
Update `codes` table: set `semantic_support_score`, `entailment_score`, `contradiction_score`, `groundedness_score`, `epistemic_status`, `groundedness_status` per code.
Write to `groundedness_log`.
Compute `epistemic_distribution` per cluster and update `clusters` table.
Flag clusters with >40% `contested` + `contradicted` codes as `is_tension_cluster=True`.
Set `state["tension_cluster_ids"]`, `state["verified_codes"]`, `state["rejected_codes"]`.
Export to `outputs/{run_id}/groundedness/groundedness_log.csv` and `epistemic_summary.json`.
Call `stage_complete`.

---

### Phase 7 — Section 7.2: HI-2 Upgrade

**File:** `human_loop/review_cli.py` — MODIFY FROM MVP

Add `show_contested_review(contested_codes: List[Dict], run_id: str) -> Dict` function.

Triggered after Stage 5 if any codes have `epistemic_status == "contested"`. Display one contested code at a time using `rich.panel.Panel`. Show: code, cluster, G score, E score, C score, supporting passage, contesting passage.

Options per code: `[a]` accept as-is / `[u]` upgrade to verified (prompts for reason) / `[r]` reject / `[s]` skip.

Write every decision to `human_decisions_log.json` (append).

With `--auto-accept`: auto-accept all contested codes, write log entry noting automated acceptance.

---

### Phase 7 — Section 7.3: Test Script

**File:** `tests/test_groundedness_v2.py` — NEW IN V2

- Print: S/E/C/G score distributions (mean, std, range)
- Print: epistemic status breakdown (count and % per label)
- Print: 2 example codes per epistemic category (code, quote, scores)
- Plot: 4-panel histogram of S, E, C, G scores — save to `outputs/{run_id}/groundedness/score_distributions.png`
- Flag: tension clusters (list their labels)

---

### Phase 7 — Audit

Checks:
1. All codes in `codes` table have `groundedness_score` populated — PASS/FAIL
2. All codes have `epistemic_status` in the five valid labels — PASS/FAIL
3. `groundedness_log.csv` exists in outputs — PASS/FAIL
4. `epistemic_distribution` populated in `clusters` table — PASS/FAIL
5. NLI made zero calls to Groq API — verify `isr_genai_log` has no new Stage 5 entries — PASS/FAIL
6. Test script runs and produces score distributions plot — PASS/FAIL

**Gate:** 5/6 must pass.

---

## Phase 8 — Cluster Finalisation + Modified RelationalAgent (Stages 6, 7)

**What this phase does:** Modifies `ClusteringAgent` to perform only finalisation (coherence computation, summary export, visualisations) since BERTopic handled clustering in Stage 4. Modifies `RelationalAgent` to carry epistemic metadata and flag tension edges.

**Files touched:** `agents/clustering_agent.py` (MODIFY), `agents/relational_agent.py` (MODIFY), `prompts/relational_prompts.py` (MODIFY)

---

### Phase 8 — Section 8.1: Modified ClusteringAgent

**File:** `agents/clustering_agent.py` — MODIFY FROM MVP

In v2, this agent does **not** run UMAP + HDBSCAN (BERTopic did that). Remove those calls from the main pipeline execution path. The UMAP + HDBSCAN + GMM splitting code remains in the file — it is still used by the evaluation baselines. Add a conditional at the top:

```python
def clustering_agent(state: PipelineState) -> PipelineState:
    if state.get("bertopic_clusters"):  # v2 path
        return _finalise_clusters(state)
    else:  # legacy / baseline path
        return _run_full_clustering(state)
```

`_finalise_clusters` does:
1. Retrieve finalised codes (post-HI-2 decisions applied) from Supabase.
2. Compute coherence per cluster (mean pairwise cosine similarity of member embeddings).
3. Apply `is_tension_cluster` from `state["tension_cluster_ids"]`.
4. Generate and save: `cluster_report.csv`, `umap_clusters.png` (2D UMAP of all embedded chunks coloured by cluster), `coherence_scores.png`, `dendrogram.png` — all to `outputs/{run_id}/clustering/`.
5. Call `stage_complete`.

`_run_full_clustering` is the MVP implementation, unchanged.

---

### Phase 8 — Section 8.2: Modified RelationalAgent

**File:** `agents/relational_agent.py` — MODIFY FROM MVP

Deltas from MVP:

1. **Epistemic node properties:** When creating Neo4j cluster nodes, include `epistemic_distribution` and `is_tension_cluster` as node properties.
2. **Tension edge detection:** If both endpoint clusters have `is_tension_cluster=True`, set `is_tension_edge=True` on the edge. Update the LLM edge-labelling prompt (see below) to note this context.
3. **Observability:** Add `stage_complete` call with tension edge count.

**File:** `prompts/relational_prompts.py` — MODIFY FROM MVP

Add an optional section to the edge labelling prompt:
```
{tension_note}
```
Where `tension_note` is either empty string or `"NOTE: Both clusters contain contested or contradicted codes. The edge between them may represent a methodological tension or unresolved debate."` depending on `is_tension_edge`.

---

### Phase 8 — Audit

Checks:
1. `clustering_agent` takes `_finalise_clusters` path when `bertopic_clusters` is set in state — PASS/FAIL
2. `cluster_report.csv` exists in `outputs/{run_id}/clustering/` — PASS/FAIL
3. Neo4j nodes have `epistemic_distribution` property — PASS/FAIL
4. `is_tension_edge` set correctly on edges between two tension clusters — PASS/FAIL
5. All clustering visualisations generated — PASS/FAIL

**Gate:** 4/5 must pass.

---

## Phase 9 — Evaluation Agent (Stage 8) and ISR Exporter (Stage 9)

**What this phase does:** Promotes evaluation to a first-class pipeline stage. Implements `EvaluationAgent` as a LangGraph node that runs all three baselines automatically and generates the comparison table. Completes `ISRExporter` to generate the full `isr_appendix/` folder.

**Files touched:** `evaluation/evaluation_agent.py` (NEW), `evaluation/metrics.py` (MODIFY — add metrics 6 and 7), `utils/isr_exporter.py` (complete implementation)

---

### Phase 9 — Section 9.1: EvaluationAgent Node

**File:** `evaluation/evaluation_agent.py` — NEW IN V2

```python
def evaluation_agent(state: PipelineState) -> PipelineState:
    """
    Stage 8: Run all three baselines on the same corpus.
    Compute and export comparison metrics.
    """
```

This node:
1. Calls `baseline_tfidf.run(paper_ids, run_id)`, `baseline_embeddings.run(paper_ids, run_id)`, `baseline_single_agent.run(paper_ids, run_id)` — all existing from Phase 1.
2. Collects metrics from `evaluation/metrics.py` for all four methods (3 baselines + v2 system).
3. Generates `baseline_comparison.csv` and `comparison_chart.png` — save to `outputs/{run_id}/evaluation/`.
4. Generates `spot_check_sample.csv` using `spot_check_sampler(codes, n=30)` — save to `outputs/{run_id}/evaluation/`.
5. Prints comparison table to terminal using `rich.table.Table`.
6. Calls `stage_complete`.

---

### Phase 9 — Section 9.2: Additional Metrics

**File:** `evaluation/metrics.py` — MODIFY FROM MVP

Add two new functions:

```python
def epistemic_calibration_score(codes: List[Dict], human_ratings: List[Dict]) -> float:
    """
    Proportion of verified codes where epistemic_status matches human annotation.
    Returns NaN if human_ratings is empty (pre-rating).
    """

def contradiction_recall(codes: List[Dict], human_ratings: List[Dict]) -> float:
    """
    Of codes flagged contested/contradicted, proportion human annotator agrees
    represent genuinely contested territory.
    Returns NaN if human_ratings is empty.
    """
```

Both return `float("nan")` when `human_ratings` is empty — the pipeline reports these as `"Pending human rating"` in the comparison table and fills them in after the researcher completes the spot-check CSV.

---

### Phase 9 — Section 9.3: Complete ISR Exporter

**File:** `utils/isr_exporter.py` — complete implementation (extends the Phase 1 log writer)

```python
def export_isr_appendix(run_id: str, query: str, state: PipelineState):
    """
    Generates all files in outputs/{run_id}/isr_appendix/:
    - genai_use_log.json
    - run_metadata.json
    - human_decisions_log.json (already written incrementally — just verify it exists)
    - pipeline_summary.md
    """
```

`genai_use_log.json`: query `isr_genai_log` table for all rows with `run_id`. Format as structured JSON with totals per stage and grand total.

`run_metadata.json`: snapshot of all settings constants from `config/settings.py` (use `vars()` or explicit dict), plus: `run_id`, `query`, `paper_count`, `chunk_count`, `code_count`, `cluster_count`, timestamps.

`pipeline_summary.md`: template-filled Markdown (no LLM call). Template:

```markdown
# CGT Analysis Pipeline Summary

**Run ID:** {run_id}
**Query:** {query}
**Date:** {date}

## GenAI Use
This analysis used {total_llm_calls} LLM API calls via Groq ({model}).
All calls were used for: query expansion (1 call), cluster code labelling 
({n_cluster} calls), knowledge graph edge labelling (~{n_kg} calls).
No LLM calls were used for groundedness verification (local NLI model used instead).

## Corpus
{paper_count} academic papers retrieved from OpenAlex.
{fulltext_count} papers had full-text access; {abstract_count} used abstract only.
Human review was conducted at two mandatory checkpoints.

## Key Findings
Clusters identified: {cluster_labels_list}
Tension clusters (contested evidence): {tension_cluster_labels}

## Limitations
[Standard limitations section — NLI domain gap, corpus size, single-query scope]

## Human Oversight
All corpus selection and contested code decisions were made with researcher involvement.
See human_decisions_log.json for full audit trail.
```

---

### Phase 9 — Audit

Checks:
1. All three baselines run without error on test corpus — PASS/FAIL each
2. `baseline_comparison.csv` generated in outputs — PASS/FAIL
3. `comparison_chart.png` generated — PASS/FAIL
4. `isr_appendix/` folder has all 4 required files — PASS/FAIL
5. `genai_use_log.json` total call count matches `isr_genai_log` table count for run — PASS/FAIL
6. `pipeline_summary.md` is non-empty and contains run_id — PASS/FAIL

**Gate:** 5/6 must pass.

---

## Phase 10 — Pipeline Wiring and main.py (Full v2 Integration)

**What this phase does:** Wires all v2 agents into the LangGraph StateGraph. Updates `main.py` with the interactive query prompt, `wipe_run` call, and `--auto-accept` handling. Tests the full end-to-end v2 pipeline.

**Files touched:** `graph/pipeline.py` (MODIFY), `main.py` (MODIFY)

---

### Phase 10 — Section 10.1: Updated Pipeline Graph

**File:** `graph/pipeline.py` — MODIFY FROM MVP

The v2 pipeline topology (from SSOT Section 6.1):

```python
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver

workflow = StateGraph(PipelineState)

# Add nodes
workflow.add_node("query_expansion", query_expansion_agent)
workflow.add_node("ingest", ingest_agent)
workflow.add_node("salience_filter", salience_filter_agent)
workflow.add_node("sensing", sensing_agent)
workflow.add_node("bertopic_coding", bertopic_coding_agent)
workflow.add_node("groundedness_v2", groundedness_agent_v2)
workflow.add_node("clustering", clustering_agent)
workflow.add_node("relational", relational_agent)
workflow.add_node("evaluation", evaluation_agent)
workflow.add_node("isr_export", isr_export_node)
workflow.add_node("error_handler", error_handler_node)

# Edges
workflow.set_entry_point("query_expansion")
workflow.add_edge("query_expansion", "ingest")
workflow.add_edge("ingest", "salience_filter")
workflow.add_edge("salience_filter", "sensing")
workflow.add_edge("sensing", "bertopic_coding")
workflow.add_edge("bertopic_coding", "groundedness_v2")

# Conditional: after groundedness, check if codes exist
workflow.add_conditional_edges("groundedness_v2", 
    lambda s: "clustering" if s.get("verified_codes") else "error_handler")

workflow.add_edge("clustering", "relational")
workflow.add_edge("relational", "evaluation")
workflow.add_edge("evaluation", "isr_export")
workflow.add_edge("isr_export", END)
workflow.add_edge("error_handler", END)

checkpointer = MemorySaver()
app = workflow.compile(checkpointer=checkpointer)
```

The MVP nodes (`coding_agent`, `groundedness_agent`) are removed from the main graph but their functions remain importable for baseline use.

---

### Phase 10 — Section 10.2: Updated main.py

**File:** `main.py` — MODIFY FROM MVP

Key changes:

**Interactive query prompt (when `--query` not passed as CLI arg):**
```python
from rich.console import Console
console = Console()

def prompt_query() -> Tuple[str, str]:
    console.print("\n[bold blue]CGT Multi-Agent Pipeline v2[/bold blue]")
    query = console.input("[bold]Enter your research query:[/bold]\n> ").strip()
    if not query:
        query = console.input("> ").strip()
    if not query:
        console.print("No query entered. Exiting.")
        sys.exit(0)
    tag = console.input("[bold]Enter a short run tag (alphanumeric + underscores):[/bold]\n> ").strip()
    # validate tag: re.match(r'^[a-z0-9_]{1,30}$', tag)
    return query, tag
```

**DB wipe at run start:**
```python
from utils.db_wipe import wipe_run
# After generating run_id:
wipe_run(run_id)
logger.info(f"DB wiped for run_id={run_id}")
```

**Outputs directory creation:**
```python
import os
run_output_dir = os.path.join(OUTPUTS_DIR, run_id)
os.makedirs(run_output_dir, exist_ok=True)
for subdir in ["corpus","coding","clustering","groundedness","knowledge_graph","evaluation","isr_appendix","logs"]:
    os.makedirs(os.path.join(run_output_dir, subdir), exist_ok=True)
```

**Pipeline header:**
```python
from utils.observability import pipeline_header
pipeline_header(run_id, query, ["Query Expansion","Ingest","Salience","Sensing","BERTopic","Groundedness","Clusters","KG","Eval","Export"])
```

CLI args remain: `--query`, `--tag`, `--max-papers`, `--auto-accept`, `--resume`, `--skip-baselines`.

---

### Phase 10 — Final Audit: `tests/audit_phase10.py`

Full end-to-end audit on a small corpus (5 papers, auto-accept):

```
python main.py --query "grounded theory qualitative methods" --tag "v2_audit" --max-papers 5 --auto-accept --skip-baselines
```

Checks:
1. `runs` table shows `status='complete'` for audit run — PASS/FAIL
2. All pipeline tables have rows for the audit `run_id` — PASS/FAIL per table (papers, chunks, codes, clusters, groundedness_log, salience_scores, query_expansions, isr_genai_log)
3. `outputs/v2_audit_{timestamp}/` has all 8 subdirectories populated — PASS/FAIL
4. `isr_appendix/pipeline_summary.md` is non-empty — PASS/FAIL
5. Total LLM calls ≤ 19 (budget: 12–18, plus small buffer) — PASS/FAIL
6. Neo4j has cluster nodes for audit run — PASS/FAIL
7. Resume run: `python main.py --resume {run_id}` completes without error — PASS/FAIL
8. No `ERROR` level entries in `outputs/{run_id}/logs/pipeline_{run_id}.log` — PASS/FAIL

Prints: `Phase 10 Audit (End-to-End v2): X/8 checks passed`

**Gate:** 7/8 must pass. The LLM call budget check (5) is the hardest — if it fails, audit the `isr_genai_log` to find which stage consumed excess calls.

---

## Appendix A — Human Actions Summary (v2)

| Phase | Action |
|---|---|
| Base Setup | Add `UNPAYWALL_EMAIL` to `.env` |
| Base Setup | Run `pip install -r requirements.txt` |
| Base Setup | Run `python -m spacy download en_core_web_sm` |
| Base Setup | Run `db/schema_v2_migration.sql` in Supabase SQL Editor |
| Base Setup | Run `mkdir -p outputs` in project root |
| Base Setup | Run `tests/audit_v2.py` — verify 7/7 pass |
| Phase 3 | Inspect corpus table at HI-1, review flagged papers |
| Phase 7 | Review contested codes at HI-2 (or use `--auto-accept`) |
| Phase 9 | Rate spot-check sample: open `spot_check_sample.csv`, rate 1–5, save as `spot_check_rated.csv` |

---

## Appendix B — Phase Completion Checklist

| Phase | Description | Gate |
|---|---|---|
| Base Setup | Packages, schema migration, db_wipe, env vars | 7/7 audit checks |
| Phase 1 | Observability + ISR log writer | 4/4 checks |
| Phase 2 | QueryExpansionAgent (Stage 1) | 3/4 checks |
| Phase 3 | IngestAgent v2 + HI-1 upgrade | 5/6 checks |
| Phase 4 | SalienceFilterAgent (Stage 3) | 4/5 checks |
| Phase 5 | SensingAgent mod + NLI + FAISS utilities | 4/4 checks |
| Phase 6 | BERTopicCodingAgent (Stage 4) | 5/6 checks |
| Phase 7 | GroundednessAgentV2 + HI-2 (Stage 5) | 5/6 checks |
| Phase 8 | ClusteringAgent + RelationalAgent mods | 4/5 checks |
| Phase 9 | EvaluationAgent + ISR Exporter | 5/6 checks |
| Phase 10 | Pipeline wiring + main.py + E2E audit | 7/8 checks |

---

## Appendix C — LLM Call Budget Reference

| Stage | Agent | Calls | Notes |
|---|---|---|---|
| 1 | QueryExpansionAgent | 1 | Fixed |
| 4 | BERTopicCodingAgent | n_clusters | Typically 8–12 for 30–40 papers |
| 7 | RelationalAgent | ~4–6 | Edge labelling for distinct pairs |
| **Total** | | **13–19** | Budget: ≤18 for full 40-paper corpus |

Baselines (Stage 8) are excluded from this budget — they use a separate Groq call path and are counted separately in `isr_genai_log` under `stage='evaluation_baseline'`.

---

## Appendix D — File Responsibility Map (v2)

| File | Responsibility | Lines target |
|---|---|---|
| `agents/query_expansion_agent.py` | Single LLM call, DB write, ISR log | <80 |
| `agents/salience_filter_agent.py` | TF-IDF + keyword density scoring | <100 |
| `agents/bertopic_coding_agent.py` | BERTopic + KeyBERT + LLM per cluster | <180 |
| `agents/groundedness_agent_v2.py` | S/E/C computation, adaptive thresholds | <150 |
| `utils/nli_verifier.py` | DeBERTa singleton + score function | <50 |
| `utils/faiss_retrieval.py` | Index build + top-k + range search | <50 |
| `utils/observability.py` | Rich stage panels + log writer | <80 |
| `utils/isr_exporter.py` | ISR log writer + appendix generation | <120 |
| `utils/fulltext_retriever.py` | DOAJ + Unpaywall + OA URL chain | <80 |
| `utils/db_wipe.py` | Run-level DB cleanup | <40 |
| `human_loop/review_cli.py` | HI-1 + HI-2 rich terminal prompts | <150 |
| `evaluation/evaluation_agent.py` | Baseline orchestration + comparison table | <100 |
| `graph/pipeline.py` | LangGraph wiring only — no logic | <80 |

No file in this list should exceed its target by more than 50 lines without a documented reason in a code comment.

---

*This document is the complete implementation guide for CGT Pipeline v2. The SSOT for all architectural and method decisions is `architecture-workflow-plan-v2.md`. The Phase 1 baseline (all MVP agents, the Supabase base schema, the LangGraph scaffold, the evaluation baselines) is assumed fully implemented and passing all Phase 1 audits. v2 builds on top of it without rewriting it.*