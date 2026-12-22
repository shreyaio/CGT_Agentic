# UNDERSTANDING.md: the old CGT project, and what we take from it

**Updated:** 2026-12-22 · **Part A** is new and says what we carry into Evidence Atlas. **Part B** is the original description of the old code (2026-12-21).

> **If you are reading this in the new repository:** the file names, line numbers and commits in Part B belong to the old `CGT_Agentic` repository. Those files are not here.

---

# Part A: What we carry over

**Status: approved on 2026-12-22 (DEC-029).** Tools marked "test first" or "open" are not final choices. The list is based on all five plans (`architecture-workflow-plan.md`, `implemenation-plan.md`, `CGT_Arch_V2.md`, `implementation-plan-v2.md`, `CGT_V2_Fixes.md`) and on Part B. The first four plans were deleted from the old repository, but are still in its Git history.

**In one line:** carry over the ideas, not the code. `Sxx` points to the section in `architecture_log/SECTIONS.md`.

## A1. Ideas to keep

| Idea from the old project | Why it is good | What must change | Goes to |
|---|---|---|---|
| **The writer and the checker are separate** | The AI cannot approve its own work. This is the core of our honesty theme. | Fix the checker (B-44) | S07, S14 |
| **Always look for opposing evidence** | Few tools do this. It is our strongest idea. | Replace the search method, which looks for the wrong passages | S05, S07 |
| **Labels instead of true or false** | Honest and easy to understand | Use the five new labels in the spec. Drop the fixed shares (see A3). | S07 |
| **Group first, then use AI once per group** | Cut AI use from about 104 calls to a planned 12 to 18 | Test whether this grouping method finds good themes | S06, S25 |
| **Widen the question: words to include, words to exclude, nearby fields** | Matches the scope form almost exactly | The researcher fills it in and approves it. The old project created exclusions but never used them (B-42). | S03 |
| **Always search the original question too** | Stops the AI from drifting off topic | Nothing | S03 |
| **Flag doubtful papers, do not remove them** | The person decides | Becomes the approval checklist | S03 |
| **Every passage has its own ID** | Every claim can be traced back | Also store the page, which was planned but never filled in | S04 |
| **Check that a quote really is in the paper** | Catches invented quotes | It was lost in version 2 (B-22). Bring it back. The first version's method of sliding along the text is a good start. | S07 |
| **"What does not belong here" for each theme** | Keeps themes clear. Same idea as your "what it is not". | Nothing | S25, S09 |
| **A fixed list of relationship types** | Keeps the map consistent and searchable | Add "no relationship" as a valid answer (see A3) | S08 |
| **Mark areas of tension** | Shows where a field disagrees | Base it on the new labels | S08, S15 |
| **Log every AI call and its settings** | Feeds the trust page and the start of each export | It missed two stages (B-28). Log it in one central place, so nothing can skip it. | S10, S18 |
| **Compare against simpler methods** | Proves that the complex parts are worth it | The old comparisons were flawed (B-2 to B-4). Build new ones. | S22 |
| **One place for all settings, no hidden numbers** | Easy to change and explain | Save the settings with every project | S20 |
| **Test each stage before building the next** | Finds problems early | Use automatic tests | S22, S24 |
| **One bad paper must not stop everything, but a failed stage must** | Reliable without hiding problems | The old code often continued silently (B-8). The researcher must see it. | S20 |

## A2. Tools: use, test or drop

| Tool | Proposal | Why |
|---|---|---|
| **OpenAlex** | **Use** | Large and open. It now needs a key, which the old code never sends. |
| **DOAJ** | **Use** | Free, and searching needs no key |
| **Unpaywall** (finds free copies of papers) | **Consider** | Planned, but switched off in the old code |
| **Supabase / Postgres** (database) | **Likely** | Can hold data, word search and meaning search together. Decide in S19. |
| **Neo4j** (graph database) | **Open** | OPEN-03 |
| **LangGraph** | **Open** | You prefer Pydantic AI. To be tested (R8). |
| **Groq** | **Possible, as one of several** | All three models in the old settings are retired. We should never depend on one company. |
| **BERTopic, UMAP, HDBSCAN** (grouping) | **Test first** | Can force passages into a group and miss small themes (R6) |
| **KeyBERT** (key phrases) | **Test first** | Could suggest keywords without AI cost |
| **SPECTER2** | **Test, for whole papers only** | Made for papers, not passages |
| **DeBERTa** (the checker) | **Test first** | Needs the fix in B-44. Trained on everyday text, not research papers. |
| **FAISS** (fast search) | **Probably not needed** | The database can do this at our size |
| **PyMuPDF** (reads PDFs) | **Backup only** | Gives plain text without sections |
| **Fixed-size splitting** | **Only as a comparison** | Can cut sentences in half |
| **spaCy** | **Drop** | Only served the salience filter (see A3) |

## A3. What to leave behind

| Leave behind | Why |
|---|---|
| **The salience filter and the limit of 15 passages per paper** | They throw evidence away before anyone searches for it. This also makes "full paper read" untrue. |
| **Fixed shares: always 40% verified and 30% rejected** | Good papers get rejected and weak ones pass, just to fill the share |
| **One combined score (G)** | Mixes three different things into a number nobody can explain |
| **Choosing "EXTENDS" when the AI gives an unknown relationship** | It invents a link. The old prompt also told the AI to pick "the closest" type if none fit. Both break DEC-014. |
| **Filling up backup vectors with zeros** | Makes similarity scores wrong without warning (B-7) |
| **The word "codes" and other Grounded Theory terms on screen** | Researchers in other fields would not understand them |
| **Command-line approval** | Replaced by the checklist in the app |
| **The database tables as they are** | Papers can move from one project to another by mistake (B-32) |

## A4. New defects found on 2026-12-22

| # | Problem | Effect |
|---|---|---|
| **B-44** | `utils/nli_verifier.py` reads the checker's scores in the wrong order. It assumes *contradiction, neutral, entailment*. The [model's documentation](https://github.com/UKPLab/sentence-transformers/blob/master/docs/cross_encoder/pretrained_models.md) says *contradiction, entailment, neutral*. The plan asked for this to be checked, but the audit scripts contain no such check. | "Supports" and "neutral" are swapped. All past E and G scores, statuses and labels are unreliable, and the neutral gate (Fix 3) filtered the wrong passages. Contradiction scores are read correctly. |
| **B-45** | The AI models in `config/settings.py` are [retired by Groq](https://console.groq.com/docs/deprecations): `llama-3.3-70b-versatile` (August 2026, at least for free accounts), `llama-3.1-70b-versatile` and `mixtral-8x7b-32768`. | The old pipeline cannot make AI calls as configured. |
| **B-46** | OpenAlex requests are sent without a key. [Keys are required since February 2026](https://help.openalex.org/access/pricing/). | Paper search may fail or be strictly limited. |

**If you have used results from the old project anywhere, such as in a paper or presentation, B-44 matters. They should be run again after a fix.**

---

# Part B: The old project, as it was built

**Status:** Reverse-engineered from the code in this repository on 2026-12-21, cross-checked against the four planning documents.
**Scope:** What the system *actually does today*, stage by stage, plus a register of everything found broken, dead, or divergent from plan.
**Authority:** This file describes **implementation reality**. The planning docs describe **intent**. Where they disagree, this file is right about what runs and the planning docs are right about what was wanted.

> **Read this first before touching any file.** Several things in this repo look implemented but are not wired, and several CLI flags do nothing. The defect register in §13 is the part to read before making any change.

---

## 1. How to use this document

- §2–§4 — what the project is, the document lineage, and the real topology.
- §5–§8 — stack, data model, configuration, filesystem layout. Reference material.
- §9 — **the core**: a stage-by-stage walkthrough of every agent, in execution order. For each stage: file, inputs, exact steps, DB writes, state writes, outputs, LLM cost, and where it diverges from plan.
- §10–§12 — cross-cutting concerns, helper scripts, actual LLM budget.
- §13 — **the defect register**, severity-ordered, with `file:line` references.
- §14 — what deployment would require, given §13.

---

## 2. What this project is

A **research-grade Computational Grounded Theory (CGT) pipeline**. It takes a single research query, retrieves academic papers, performs qualitative open coding on their text, verifies that the codes are genuinely grounded in the source passages, groups them into categories, builds a knowledge graph of how those categories relate, and compares its output against three simpler baselines.

### 2.1 The research claim it exists to support

> *A multi-agent pipeline using domain-specific embeddings, cluster-first coding, and multi-level groundedness verification produces more semantically coherent, more traceable, and more epistemically calibrated qualitative codes than TF-IDF, embedding-only, or ungrounded single-LLM baselines on the same corpus.*

The system is **"Baseline 4"** — the full multi-agent system. Baselines 1–3 exist in `evaluation/` to be beaten. Everything more complex than Baseline 2 must earn its place by moving a measurable metric.

### 2.2 The ISR framing

The target venue is the **ISR Special Issue on Generative AI and New Methods of Inquiry**. That venue requires GenAI use to be *constitutive* of the contribution and *documented* — benefits, limitations, risks, and the role of human judgment. This shapes three design decisions that otherwise look odd:

1. **Every LLM call is logged** to `isr_genai_log` so the "GenAI Use Appendix" is generated by the pipeline, not written by hand.
2. **Two mandatory human intervention points** (HI-1 corpus confirmation, HI-2 contested-code review) exist to make human oversight auditable.
3. **The verification layer is structurally separate from the generative layer** — the LLM generates, a local NLI model verifies. The two are never the same model.

### 2.3 v1 → v2: why the architecture changed

v1 ran and failed in three ways. v2 is the response. This history explains most of the current design:

| v1 failure | Diagnosis | v2 response |
|---|---|---|
| **104 LLM calls per 40-paper run** (~50 min wall clock on Groq free tier) | One LLM call per chunk for coding, one more per code for groundedness. Structural, not tunable. | **Cluster-first coding.** BERTopic groups chunks; the LLM labels *clusters*, not passages. Groundedness moves to a local NLI model (zero API). Target: 12–18 calls total. |
| **Corpus contamination** — a "computational grounded theory" query returned dementia and clinical-trial papers ("grounded" collides across domains) | Keyword retrieval has no semantic gate | **Query expansion** (1 LLM call) + **SPECTER2 relevance pre-filter** before any analysis |
| **Groundedness passivity** — the check only asked "does the passage support this code?", never "does anything in the corpus contradict it?" | One-directional. GT requires negative case analysis (Charmaz; Lincoln & Guba). | **Three-level groundedness**: Semantic support (S), Entailment (E), **Contradiction (C)**, composited into G, with five epistemic status labels |
| **Arbitrary fixed thresholds** (0.65, 0.7) | LLM confidence is not calibrated across models/corpora | **Adaptive percentile thresholds** computed per run |

A fifth document, `CGT_V2_Fixes.md` (in-repo), patches six specific weaknesses in v2. Its state of application is tracked in §9 per stage and §13.

---

## 3. Document lineage and authority

Four planning documents exist, written in this order. **None of them is fully current with the code.**

```
architecture-workflow-plan.md   ──► implemenation-plan.md
   (v1 SSOT, Phase 1 MVP)            (v1 build guide, Phases 0–8)
            │                                  │
            │  v1 built, then failed           │
            ▼                                  ▼
      CGT_Arch_V2.md            ──►  implementation-plan-v2.md
   (v2 SSOT — supersedes v1)         (v2 build guide, Base Setup + Phases 1–10)
                                               │
                                               ▼
                                     CGT_V2_Fixes.md   (6 surgical patches)
```

**Authority order, as declared by the documents themselves:**
1. `CGT_Arch_V2.md` — architectural SSOT. Governs all design decisions.
2. `implementation-plan-v2.md` — build structure. Governs file layout and phase order.
3. `CGT_V2_Fixes.md` — patches specific sections of (2).
4. `architecture-workflow-plan.md` / `implemenation-plan.md` — v1. Historical. Still useful because v2 says "RETAIN FROM MVP" for ingest, chunking, embedding, and KG construction — those sections are the only specification for that code.

**`README.md` is the least reliable document in the repo.** It describes Semantic Scholar (the code uses OpenAlex), auto-created Supabase tables (they are not), a `kg_nodes`/`kg_edges` Supabase schema (does not exist), a `.env.example` file (deleted from the repo), a phase→audit-script mapping that is off by several stages, and fallback paths that do not match the code. Treat it as marketing copy, not documentation. See §13 D-group.

**Note on plan drift:** `implementation-plan-v2.md` specifies that query expansion emits a `constructed_openalex_query` Boolean string. The code instead emits `retrieval_topics` (3–5 weighted semantic phrases) and runs one OpenAlex search per topic. This is a deliberate, sensible evolution past the plan, not a bug — but it is undocumented anywhere except the code.

---

## 4. The pipeline as actually wired

Defined in `graph/pipeline.py::create_pipeline()`. LangGraph `StateGraph` over `graph/state.py::PipelineState`, compiled with an in-memory `MemorySaver`.

```
                                START
                                  │
                                  ▼
                 ┌──► query_expansion_node          [1 LLM call]
                 │      agents/query_expansion_agent.py
                 │                │
                 │                ▼
                 │            ingest                [0 LLM calls]
                 │      agents/ingest_agent.py
                 │      OpenAlex → relevance score → DOAJ/OA pdf → HI-1
                 │                │
                 │       route_ingest(state)
                 └─ "rerun" ◄─────┤
                                  │ "continue"
                                  ▼
                          salience_filter           [0 LLM calls]
                    agents/salience_filter_agent.py
                    chunk + TF-IDF + keyword density
                                  │
                                  ▼
                            sensing                 [0 LLM calls]
                      agents/sensing_agent.py
                      re-chunk + SPECTER2 embed (filtered only)
                                  │
                                  ▼
          ┌───────────────► bertopic_coding         [n_clusters LLM calls]
          │             agents/bertopic_coding_agent.py
          │             UMAP+HDBSCAN → KeyBERT → 1 LLM call/cluster
          │                       │
          │          _cluster_count_router(state)
          │                       │
          └─ "salience_retry" ◄───┤   (if clusters < MIN_CLUSTER_COUNT
             (one attempt only)   │    and not yet retried)
                                  │ "groundedness_v2"
                                  ▼
                         groundedness_v2            [0 LLM calls]
                   agents/groundedness_agent_v2.py
                   FAISS + local DeBERTa NLI → S, E, C → G
                                  │
                      check_groundedness(state)
                                  ├─ "error" ──► error_handler ──► END
                                  │ "continue"
                                  ▼
                           clustering               [0 LLM calls on v2 path]
                     agents/clustering_agent.py
                     _finalise_clusters(): coherence + plots + CSV
                                  │
                       check_clustering(state)
                                  ├─ "error" ──► error_handler ──► END
                                  │ "continue"
                                  ▼
                           relational               [~1 LLM call per edge]
                     agents/relational_agent.py
                     Neo4j MERGE nodes + LLM-labelled edges
                                  │
                                  ▼
                           evaluation               [≤10 LLM calls, baseline 3]
                   evaluation/evaluation_agent.py
                   3 baselines + comparison table
                                  │
                                  ▼
                           isr_export               [0 LLM calls]
                     graph/pipeline.py::isr_export_node
                     → utils/isr_exporter.py
                                  │
                                  ▼
                                 END
```

### 4.1 Stage numbering is inconsistent across the repo

Three numbering systems coexist. This is a constant source of confusion:

| Pipeline node | `stage_complete()` label in code | Log banner in agent file | v1 audit script that targets it |
|---|---|---|---|
| `query_expansion_node` | "Stage 1 — Query Expansion" | STAGE 1 | — |
| `ingest` | "Stage 2 — Corpus Ingestion" | "PHASE 3" | `audit_phase1.py` |
| `salience_filter` | "Stage 3 — Salience Pre-Filtering" | STAGE 3 | — |
| `sensing` | "Stage 3b — Chunk Embedding" | "PHASE 5" | `audit_phase2.py` |
| `bertopic_coding` | "Stage 4 — BERTopic Coding Agent" | STAGE 4 | — |
| `groundedness_v2` | "Stage 5 — Groundedness Agent V2" | STAGE 5 | — |
| `clustering` | "Stage 6 — Cluster Finalisation" | STAGE 6 | `audit_phase5.py` |
| `relational` | "Stage 7 — Relational Agent v2" | "PHASE 6" | `audit_phase6.py` |
| `evaluation` | "Stage 8 — Evaluation Agent" | STAGE 8 | `audit_phase7.py` |
| `isr_export` | (none) | — | — |

Throughout this document I use the **Stage N** names from the `stage_complete()` column, because that is what a user sees in the terminal.

---

## 5. Technology stack, as built

| Concern | Technology | Where | Notes |
|---|---|---|---|
| Orchestration | LangGraph `StateGraph` + `MemorySaver` | `graph/pipeline.py` | In-memory checkpointing only — see D-1 |
| LLM | Groq, `llama-3.3-70b-versatile` via `langchain_groq.ChatGroq` | `models/llm.py` | Fallback chain: `llama-3.1-70b-versatile`, `mixtral-8x7b-32768` |
| Paper source | **OpenAlex** `api.openalex.org/works` | `agents/ingest_agent.py:36` | Not Semantic Scholar, whatever the README says |
| Full text | DOAJ API → (Unpaywall, **stubbed out**) → OpenAlex `oa_url` | `utils/fulltext_retriever.py` | |
| PDF parsing | PyMuPDF (`fitz`) | `utils/pdf_parser.py` | |
| Chunking | `RecursiveCharacterTextSplitter`, 400 tok / 80 overlap (×4 chars) | `utils/chunking.py` | MMR diversity sampling for full-text papers |
| Embeddings | **`allenai/specter2_base`** via `sentence-transformers`, local | `models/embeddings.py` | Note: `_base`, not the adapter — see B-6 |
| Embedding fallback | `all-MiniLM-L6-v2`, **zero-padded 384→768** | `models/embeddings.py` | See B-7 |
| Vector store | Supabase pgvector, `vector(768)`, IVFFlat cosine | `db/schema.sql` | |
| Relational DB | Supabase (PostgreSQL) via `supabase-py` | `db/supabase_client.py` | Module-level singleton |
| Topic modelling | BERTopic (UMAP + HDBSCAN), precomputed embeddings | `agents/bertopic_coding_agent.py` | c-TF-IDF output discarded — see B-5 |
| Candidate codes | KeyBERT, MMR / MaxSum conditional on coherence | same | Fix 2 applied |
| Groundedness | `cross-encoder/nli-deberta-v3-base`, local, CPU/CUDA | `utils/nli_verifier.py` | Zero API calls |
| Retrieval | FAISS `IndexFlatIP` on L2-normalised vectors | `utils/faiss_retrieval.py` | = cosine similarity |
| Knowledge graph | Neo4j AuraDB, `bolt+s://`, official driver | `db/neo4j_client.py` | Offline JSON queue fallback |
| Salience NLP | spaCy `en_core_web_sm` (noun chunks) + sklearn TF-IDF | `agents/salience_filter_agent.py` | Parser enabled, NER disabled |
| Terminal UX | `rich` panels/tables | `utils/observability.py` | |
| Plots | matplotlib (`Agg`), scipy dendrograms | clustering + evaluation agents | |

**Three separate sentence-transformer models load per run**: SPECTER2 (ingest relevance), SPECTER2 again (sensing — a second `EmbeddingModel()` instance), MiniLM (chunking diversity sampling), plus KeyBERT's own default MiniLM and the DeBERTa NLI model. That is 4–5 model loads on a cold run.

---

## 6. Data model

### 6.1 Supabase — base schema (`db/schema.sql`, run once by hand)

| Table | Key columns | Written by |
|---|---|---|
| `papers` | `openalex_id` **UNIQUE**, title, abstract, year, citation_count, doi, is_oa, is_in_doaj, fulltext_status, local_pdf_path, authors/concepts jsonb, keywords[], journal, query_tag, **run_id** | Stage 2 (upsert on `openalex_id`) |
| `chunks` | `passage_id` **UNIQUE** (`{paper_uuid}_{index:04d}`), paper_id→papers, text, **embedding vector(768)**, embedding_model, chunk_source, run_id | Stage 3 (text, embedding NULL), Stage 3b (embedding filled) |
| `codes` | passage_id→chunks, paper_id→papers, verbatim_quote, code, reasoning, confidence, in_vivo, groundedness_status, cluster_id→clusters, run_id | Stage 4 (insert), Stage 5 (update scores) |
| `groundedness_log` | code_id→codes, quote_verified, entailment_result, entailment_confidence, rejection_reason, explanation, final_status, run_id | Stage 5 |
| `clusters` | cluster_index, cluster_label, coherence_score, member_count, member_code_ids uuid[], representative_code, key_themes[], memo jsonb, parent_cluster_id, run_id | Stage 4 (insert), Stage 5 + 6 (update) |
| `human_review_queue` | item_type, item_id, reason, context jsonb, status, run_id | HI-1, legacy clustering path |
| `runs` | **id = run_id** (text PK), query, query_tag, counts, settings jsonb, status, timestamps | `main.py` |

### 6.2 Supabase — v2 migration (`db/schema_v2_migration.sql`, run once by hand)

- `papers` += `specter2_relevance_score`, `relevance_flagged`, `fulltext_source`, `unpaywall_oa_url`, `fulltext_retrieval_attempted`
- `codes` += `semantic_support_score`, `entailment_score`, `contradiction_score`, `groundedness_score`, `epistemic_status` (CHECK constraint, 5 values), `candidate_codes` jsonb, `coding_method`, `groundedness_version`, `updated_at`
- `clusters` += `epistemic_distribution` jsonb, `bertopic_top_words` text[], `is_tension_cluster`, `updated_at`
- **new:** `query_expansions`, `salience_scores`, `isr_genai_log` (+ `reasoning_role`)
- indexes on run_id across the new tables

**There is no `kg_nodes` or `kg_edges` table.** The knowledge graph lives only in Neo4j and in `state["kg_edges"]`. The README claims otherwise.

### 6.3 Neo4j

One node label, one relationship family:

- **`(:Cluster)`** — merge key `{cluster_id, run_id}`. Properties: `cluster_index`, `cluster_label`, `coherence_score`, `member_count`, `representative_code`, `is_noise`, `flagged_for_review`, `key_themes`, `epistemic_distribution` (JSON **string**, not map), `is_tension_cluster`.
- **Relationships** — type name is the LLM-chosen relation, uppercased and underscored, validated against `settings.KG_RELATION_TYPES`. Properties: `confidence`, `run_id`, `is_tension_edge`.

No `Code`, `Category`, or `Paper` nodes exist, despite the README's example Cypher queries. Those queries will all return zero rows.

### 6.4 Filesystem

```
outputs/{run_id}/
├── corpus/            (created, never written to)
├── coding/            salience_scores.csv
├── clustering/        cluster_report.csv, umap_clusters.png,
│                      coherence_scores.png, dendrogram.png
├── groundedness/      groundedness_log.csv, epistemic_summary.json
├── knowledge_graph/   (created, never written to)
├── evaluation/        baseline_comparison.csv, comparison_chart.png,
│                      spot_check_sample.csv
├── isr_appendix/      genai_use_log.json, run_metadata.json,
│                      pipeline_summary.md, human_decisions_log.json
└── logs/              pipeline_{run_id}.log   ← JSON-lines stage summaries ONLY

data/
├── fulltext/          {sanitised_doi}.pdf
└── exports/
    ├── pipeline_{YYYY-MM-DD}.log      ← the REAL Python log (all agents)
    ├── neo4j_queue_{run_id}.json      ← offline Cypher queue
    ├── neo4j_graph_{run_id}.json      ← offline graph spec
    └── error_state_{run_id}.json      ← error_handler state snapshot
```

**Two different log files with confusingly similar names.** `outputs/{run_id}/logs/pipeline_{run_id}.log` contains only JSON stage-summary lines from `stage_complete()`. The actual Python logging from every agent goes to `data/exports/pipeline_{date}.log`, shared across all runs on the same day. The v2 plan and README both assume one file. See D-4.

---

## 7. Configuration (`config/settings.py`)

Single source for all constants. 138 lines, split into a v1 block and `# ─── V2: ... ───` blocks.

**Groundedness weights carry a startup assertion** (lines 118–122) — importing `settings` fails loudly if `ALPHA + BETA > 1.0` or `GAMMA > BETA`. Current values `0.30 / 0.45 / 0.25` satisfy both.

Constants that matter most, with current values:

```python
MAX_PAPERS_PER_QUERY = 40          MIN_PAPERS_TO_PROCEED = 10
CHUNK_SIZE_TOKENS = 400            CHUNK_OVERLAP_TOKENS = 80
MAX_CHUNKS_PER_PAPER = 15          EMBEDDING_BATCH_SIZE = 16

RELEVANCE_FILTER_PERCENTILE = 20   # Fix 1 applied (was mean − 0.75σ)
SALIENCE_TFIDF_WEIGHT = 0.5        SALIENCE_KEYWORD_WEIGHT = 0.5
SALIENCE_TOP_FRACTION = 0.35       # ← DEAD, never read by the salience agent

UMAP_N_NEIGHBORS = 10              UMAP_HIGH_DIM = 20
HDBSCAN_MIN_CLUSTER_SIZE_FRACTION = 0.04   _FLOOR = 3   _SAMPLES = 2
MAX_CLUSTER_SIZE_FRACTION = 0.35   MIN_CLUSTER_COUNT = 3
KEYBERT_HIGH_COHERENCE_THRESHOLD = 0.60    # Fix 2

GROUNDEDNESS_ALPHA/BETA/GAMMA = 0.30 / 0.45 / 0.25   # Fix 4
GROUNDEDNESS_VERIFIED_PERCENTILE = 60      _REJECTED_PERCENTILE = 30
CONTRADICTION_SIM_LOWER/UPPER = 0.30 / 0.50          _RETRIEVAL_K = 5
CONTRADICTION_NEUTRAL_GATE = 0.50          # Fix 3

KG_EDGE_CROSS_SIMILARITY_THRESHOLD = 0.35  KG_SHARED_PAPER_EDGE_MIN = 2
KG_RELATION_TYPES = [SUPPORTS, CHALLENGES, EXTENDS, INSTANTIATES, ENABLES]
```

**Settings referenced in code but absent from `settings.py`** (fall back to `getattr` defaults, silently):
- `PAPER_SELECTION_SEMANTIC_WEIGHT` → defaults to `0.75` at `ingest_agent.py:301`. See B-2.
- `MAX_PAPERS` → written by `main.py:102`, read by nobody. See B-1.

**Settings present but never read:** `SALIENCE_TOP_FRACTION`, `GROUNDEDNESS_QUOTE_FUZZY_THRESHOLD`, `GROUNDEDNESS_ENTAILMENT_THRESHOLD`, `GROUNDEDNESS_PASS_RATE_WARNING`, `CODING_CONFIDENCE_*`, `LLM_TEMPERATURE_VARIATION`, `CODING_BATCH_SIZE`, `CODING_BATCH_DELAY_SECONDS`, `NOISE_RATE_WARNING`, `BERTOPIC_OUTLIER_MIN_PROBABILITY` (passed but see B-5), `QUERY_EXPANSION_MAX_*_TERMS`, `UMAP_LOW_DIM`, `HUMAN_QUEUE_PAUSE_THRESHOLD`, `LIVE_PROGRESS`, `EMBEDDING_MODEL`, `EMBEDDING_FALLBACK_MODEL`, `EMBEDDING_DIM`, `FULLTEXT_SOURCES` (read, but the unpaywall branch is a no-op). Several are v1 leftovers (the `CODING_*` family belongs to the retired per-chunk coding agent).

### 7.1 Environment variables

```
SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY     (required — hard fail)
SUPABASE_ANON_KEY                            (documented, never read)
NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD        (optional — graceful fallback)
GROQ_API_KEY                                 (warn-only at init, fails at call time)
HUGGINGFACE_TOKEN                            (only used if SPECTER2_USE_LOCAL=False)
UNPAYWALL_EMAIL                              (documented, never read — source stubbed)
CGT_AUTO_ACCEPT                              (set by main.py from --auto-accept)
```

`.env.example` was deleted from the repo (commit `90c35f4`). The README still instructs `cp .env.example .env`.

---

## 8. Entry point: `main.py`

```bash
python main.py --query "computational grounded theory" --tag "cgt_run_1" \
               [--max-papers 40] [--auto-accept] [--skip-baselines] [--resume RUN_ID]
```

Sequence for a fresh run:

1. Parse args; reconfigure stdout/stderr to UTF-8 (Windows `charmap` crash guard).
2. If `--auto-accept`, set `os.environ["CGT_AUTO_ACCEPT"]="true"` — this is how the flag reaches the agents, since it is not in the state schema.
3. `settings.MAX_PAPERS = args.max_papers` — **writes a constant nobody reads** (B-1).
4. Initialise Supabase client, compile the LangGraph app.
5. If `--query`/`--tag` missing → `prompt_query()`, a `rich` interactive prompt with tag regex validation.
6. `run_id = f"{tag}_{YYYYmmdd_HHMMSS}"`.
7. `wipe_run(run_id)` — deletes rows for this run_id across all tables and Neo4j. Because the run_id is timestamped and therefore brand new, **this is a no-op on a fresh run** (B-9).
8. `os.makedirs` the eight `outputs/{run_id}/` subdirectories.
9. `pipeline_header(...)` — rich panel listing the ten stages.
10. Insert the `runs` row with `status='running'` and a 4-key settings snapshot (not the full settings dump the plan asked for).
11. Build `initial_state` (27 keys) and `app.invoke(initial_state, {"configurable": {"thread_id": run_id}})`.
12. On success: update `runs` with counts and `status='complete'`; print a plain-text summary. On exception: set `status='error'`, `sys.exit(1)`.

**`--resume` is non-functional.** The checkpointer is `MemorySaver`, which lives in process memory. A new process has an empty checkpoint store, so `app.get_state(config).next` is empty and `main.py:127` concludes the run is "already in a completed state" and exits 0. See D-1.

---

## 9. Stage-by-stage walkthrough

### Stage 1 — Query Expansion

**File:** `agents/query_expansion_agent.py` (133 lines) · **Prompt:** `prompts/query_expansion_prompts.py` · **LLM: 1 call**

**Purpose.** Turn a raw query into a precise retrieval specification *before* any paper is fetched, so corpus contamination is prevented at source rather than filtered later.

**Steps.**
1. If `QUERY_EXPANSION_ENABLED` is False → `expanded_query = query`, `retrieval_topics = [{topic: query, confidence: 1.0}]`, return.
2. Instantiate `GroqLLM`. On failure → same fallback, append to `state["errors"]`, return. Never hard-fails.
3. Render the prompt by reaching into the `ChatPromptTemplate` internals (`QUERY_EXPANSION_PROMPT.messages[0].prompt.template`) — brittle against LangChain version changes, but working.
4. `llm.call_with_retry(...)`.
5. `parse_query_expansion()` — strips markdown fences via regex, `json.loads`, validates five required keys. Returns `None` on any failure.
6. On success: write to `query_expansions`; on failure: fall back to the raw query as a single topic.
7. `log_llm_call(stage="query_expansion", reasoning_role="bibliographic_specialist")`.
8. Increment `state["total_llm_calls"]`; `stage_complete("Stage 1 — Query Expansion", ...)`.

**Output schema** (the actual one, not the plan's):
```json
{ "include_terms": [...], "exclude_terms": [...], "adjacent_domains": [...],
  "not_relevant_domains": [...],
  "retrieval_topics": [ {"topic": "...", "confidence": 0.95}, ... ] }
```

**Prompt design.** Heavily anti-drift: *"stay inside the CORE METHODOLOGICAL and THEORETICAL space"*, *"avoid broad AI/ML/NLP expansion"*, and critically **"the FIRST retrieval topic MUST be the original query itself, preserved verbatim"** — guaranteeing the original query is always searched. Confidence bands are specified (0.90–1.00 = near-identical intent).

**Divergence from plan.** The plan wanted a Boolean `constructed_openalex_query` and OpenAlex `concepts.display_name` exclude filters. The code produces semantic topics instead and runs N separate searches. **Consequence: `include_terms`, `exclude_terms`, `adjacent_domains`, and `not_relevant_domains` are stored in the database and never used by anything.** Only `retrieval_topics` affects retrieval. The exclusion half of the anti-contamination design is therefore unimplemented — contamination control rests entirely on the Stage 2 SPECTER2 relevance filter. See B-3.

**State written:** `query_expansion`, `expanded_query`, `retrieval_topics`, `total_llm_calls`.

---

### Stage 2 — Corpus Ingestion

**File:** `agents/ingest_agent.py` (382 lines) · **Helpers:** `utils/fulltext_retriever.py`, `human_loop/review_cli.py` · **LLM: 0 calls**

Four sub-functions plus the node.

#### 2.1 `reconstruct_abstract(inverted_index)` — line 21

OpenAlex returns abstracts as `{"word": [pos, pos, ...]}`. Inverts it into `{pos: word}`, sorts by position, joins with spaces. **This is the single most consequential small function in the pipeline** — if it silently returns `""`, every downstream stage degrades invisibly (no text → no chunks → no embeddings → no codes). Wrapped in try/except returning `""`.

#### 2.2 `fetch_openalex(query, max_results, query_tag)` — line 36

`@retry(stop_after_attempt(3), wait_exponential(2..30), reraise=True)`.

```
GET https://api.openalex.org/works
    search   = <topic>
    filter   = publication_year:>2011,language:en
    per-page = 50
    select   = id,doi,title,display_name,abstract_inverted_index,publication_year,
               cited_by_count,authorships,primary_location,open_access,concepts,
               keywords,referenced_works_count,language
```

Defensive parsing throughout — `primary_location.source` and `open_access` are null-checked before `.get()`, `\x00` stripped from title and abstract (pgvector/Postgres reject null bytes).

Two deviations from plan: year filter is `>2011` not `>2017`, and **`sort=cited_by_count:desc` is absent**, so OpenAlex returns relevance-ordered results. The `max_results` parameter is accepted and **never used** — `per-page` is hardcoded to 50 (B-1).

#### 2.3 `score_relevance(papers, query, embedding_model)` — line 131

1. Build `f"{title} {abstract}"` per paper, append the raw query as the last text.
2. One batched `embed_texts()` call → SPECTER2 vectors.
3. Manual cosine similarity (explicit norm guards against divide-by-zero, `1e-9` floor).
4. `threshold = np.percentile(scores, RELEVANCE_FILTER_PERCENTILE)` — **Fix 1 applied**: percentile, not mean−σ. The rationale is that SPECTER2 similarity distributions on academic corpora are left-skewed, so a σ-based cut behaves inconsistently across queries.
5. Write `specter2_relevance_score` and `relevance_flagged` onto each paper dict.
6. On embedding failure → every paper gets score `1.0`, flagged `False`. Silently disables the filter.

**Why SPECTER2 and not BM25/TF-IDF here:** surface-term matching is precisely the failure that produced dementia papers for a CGT query. SPECTER2's citation-graph training places clinical-domain papers far from IS/qualitative-methods papers even when they share the word "grounded".

#### 2.4 `save_papers_to_db(papers, run_id)` — line 177

Upsert on `on_conflict="openalex_id"`, then build `id_map` from the response to return UUIDs **in input order** — downstream stages index `paper_ids[idx]` against `papers[idx]`, so order is load-bearing. `unpaywall_oa_url` is populated from OpenAlex's `oa_url` (misleading column name, since Unpaywall is stubbed).

#### 2.5 `ingest_agent(state)` — line 225

1. Read `retrieval_topics` (fallback: raw query as single topic).
2. **For each topic**, `fetch_openalex(topic, 50, tag)`; accumulate; log per-topic confidence. Individual topic failures are caught and logged.
3. Deduplicate on `openalex_id`, preserving first-seen order.
4. If count < `MIN_PAPERS_TO_PROCEED` → log error, append to `state["errors"]`, **return with empty papers**. No error routing exists after ingest, so the pipeline proceeds into Stage 3 with nothing (B-8).
5. `EmbeddingModel()` — **second SPECTER2 load of the run** — then `score_relevance`.
6. Partition into relevant vs flagged. **If relevant < MIN_PAPERS_TO_PROCEED**: `relevant_papers = deduplicated_papers[:max(len(deduplicated_papers), MIN_PAPERS_TO_PROCEED)]` — `max(len, 10)` is `len` whenever there are ≥10 papers, so **this keeps the entire unfiltered set**, silently abandoning the relevance filter (B-4).
7. **Composite rerank:** `(cit_w·cit + rec_w·rec + sem_w·sem) / total_weight`. Weights resolve to **0.6 / 0.4 / 0.75** because `PAPER_SELECTION_SEMANTIC_WEIGHT` is missing from settings and defaults to 0.75, while the two v1 weights *are* defined. The `getattr` defaults in the code (`0.00 / 0.25 / 0.75`) reveal the intended balance — semantic-dominant — but the defined v1 constants override it (B-2).
8. Slice to `MAX_PAPERS_PER_QUERY` (40).
9. **Full-text retrieval on the selected papers only** — deliberate, avoids downloading PDFs for papers that will be discarded. `attempt_fulltext()` tries DOAJ → Unpaywall (skipped) → `oa_url`, returning `(path, source)`.
10. **HI-1** via `show_corpus_summary(...)`, honouring `CGT_AUTO_ACCEPT`.
11. Handle the returned action: `rerun` → set `hi1_decisions`, overwrite `query`, return (router sends it back to Stage 1); `quit` → error + return; empty list → error + return.
12. `save_papers_to_db`, set `state["papers"]`/`["paper_ids"]`, `stage_complete`.
13. **The entire body is wrapped in one try/except** that appends to `state["errors"]` and returns normally — any exception here becomes a silent empty-corpus continuation (B-8).

#### 2.6 HI-1 — `human_loop/review_cli.py::show_corpus_summary`

A `rich` table: `#`, Status/Score (`⚠ FLAGGED (0.42)` in red, or `OK (0.71)` in green), truncated title, year, citations, fulltext source. Options:

- `[a]` accept all · `[e 2, 5, 8]` exclude by number · `[r]` re-run with a new query · `[q]` quit
- Input parsing is forgiving: bare digits and comma-lists are treated as exclusions; unknown input defaults to accept-all; `KeyboardInterrupt`/`EOF` defaults to accept-all.

Every decision is dual-logged: a row per paper in `human_review_queue` (accepted/excluded) **and** an append to `outputs/{run_id}/isr_appendix/human_decisions_log.json`. `--auto-accept` still writes a log entry marked `auto_accept` — the audit trail records that no human looked.

**State written:** `papers`, `paper_ids`, `hi1_decisions`, `query` (on rerun), `errors`.

---

### Stage 3 — Salience Pre-Filtering

**File:** `agents/salience_filter_agent.py` (285 lines) · **LLM: 0 calls**

**Purpose.** This is *the* mechanism that makes v2 affordable. Academic text is mostly boilerplate — literature-review transitions, background definitions, acknowledgements. Filtering to the analytically dense ~35% before embedding and topic modelling is what cuts a ~50-chunk corpus to ~15–20 and keeps LLM calls proportional to clusters rather than passages.

**Steps.**
1. `spacy.load("en_core_web_sm", disable=["ner"])` **at module import** — the parser is kept because `doc.noun_chunks` needs it. Import fails loudly if the model is absent.
2. Guard: no papers in state → error, return.
3. **Chunk every paper.** Full-text → `extract_text_from_pdf()` (falling back to abstract if extraction yields nothing); otherwise the abstract. Strip null bytes. `chunk_text(text, paper_uuid, source)`.
4. **Per-paper DB insert with per-paper quarantine** — `save_chunks_without_embeddings_to_db()` writes rows with `embedding=NULL`, batched 50 at a time. A paper whose chunks fail to insert is **dropped from the corpus**, its DOI printed to stderr, and `state["papers"]`/`["paper_ids"]` are rebuilt from the survivors. This is a good pattern: item-level failure, loudly reported, pipeline continues.
5. **TF-IDF component.** Fit `TfidfVectorizer(stop_words='english')` across all chunks. Run `nlp.pipe(texts, batch_size=50)`; per chunk, collect non-stop non-punct tokens from `doc.noun_chunks`, look each up in the TF-IDF vocabulary, and take the **mean weight of the found noun-phrase tokens**. Chunks with no noun phrases or no vocabulary hits score 0.0.
6. **Keyword density component.** Count case-insensitive `METHODOLOGICAL_INDICATORS` substring occurrences, divide by word count. (Substring, so "methodology" matches "method" — inflates slightly but consistently.)
7. `S = 0.5·tfidf + 0.5·keyword_density`; `threshold = mean(S) + 0.2·std(S)`; `included = S >= threshold`.
8. Write to `salience_scores` (delete-by-passage_id, then insert) and `outputs/{run_id}/coding/salience_scores.csv`.
9. `state["salience_filtered_passage_ids"] = [included passage_ids]`.
10. `stage_complete` with total/included/excluded/threshold/retention-rate.

**Research grounding.** TF-IDF distinctiveness (Sparck Jones 1972) plus rhetorical-function density drawn from Argumentative Zoning (Teufel & Moens 2002) — the claim being that analytical value concentrates in method and finding sentences, not background or transitions.

**Notes.**
- The cutoff is `mean + 0.2σ`, which retains whatever fraction that happens to be — typically 35–45%, but **not** controlled by `SALIENCE_TOP_FRACTION`, which the agent never reads. This is what makes the Fix 6 retry node inert (B-10).
- `delete().in_("passage_id", [...])` with hundreds of ids builds a very long URL; large full-text corpora risk HTTP 414 (B-12).

**State written:** `salience_filtered_passage_ids`, `papers` (pruned), `paper_ids` (pruned), `errors`.

---

### Stage 3b — Sensing / Embedding

**File:** `agents/sensing_agent.py` (174 lines) · **Model:** `models/embeddings.py` · **LLM: 0 calls**

**Steps.**
1. Guard on papers; instantiate `EmbeddingModel()` (SPECTER2 load #2 of the run).
2. **Re-extract every PDF and re-chunk every paper from scratch** — an exact repeat of Stage 3 steps 3. `chunk_text` is deterministic (`passage_id = {paper_uuid}_{idx:04d}`), so the ids line up, but all PDF parsing and MMR diversity sampling is performed twice per run (B-11).
3. Filter: `chunks_to_embed = [c for c in all_chunks if c["passage_id"] in set(salience_filtered_passage_ids)]`.
4. Embed in `EMBEDDING_BATCH_SIZE` (16) batches via `embed_batch()`.
5. `save_chunks_to_db()` — upsert on `passage_id`, batches of 50, now carrying `embedding` and `embedding_model`.
6. `state["chunks_embedded"]`, `state["chunk_count"]`; `stage_complete` reporting total/embedded/fallback counts.

**`utils/chunking.py::chunk_text`.** `RecursiveCharacterTextSplitter`, `chunk_size = 400×4` chars, `overlap = 80×4`, separators `["\n\n", "\n", " ", ""]` (the plan's `". "` sentence separator is missing, so splits can land mid-sentence). For `source == "fulltext"` exceeding `MAX_CHUNKS_PER_PAPER` (15), it runs **greedy MMR diversity sampling**: encode all chunks with MiniLM, build a cosine matrix, seed with chunk 0 (introductory context), then repeatedly add the candidate whose maximum similarity to the already-selected set is smallest. Selected indices are re-sorted into reading order and **re-indexed**, so `passage_id` reflects post-selection position. On any failure it degrades to the first 15 sequential chunks.

**`models/embeddings.py::EmbeddingModel`.** Three-tier resilience:
- **A** — SPECTER2 (local `sentence-transformers` or HF Inference API per `SPECTER2_USE_LOCAL`). Tags `embedding_model="specter2"`.
- **B** — on API error, sleep 60 s and retry once. Local failures raise immediately (no point retrying a missing model).
- **C** — fall back to local MiniLM, tag `embedding_model="fallback_minilm"`, and set `api_failed=True` so subsequent batches skip straight to the fallback.

Two caveats: the local model is **`allenai/specter2_base`**, the base encoder without the proximity adapter (B-6); and MiniLM's 384-d vectors are **zero-padded to 768** to satisfy the pgvector column, which makes them geometrically incomparable to real SPECTER2 vectors while remaining silently storable (B-7).

**`utils/pdf_parser.py`.** PyMuPDF text extraction with three heuristics: drop purely numeric lines (page numbers); drop sub-20-character lines among the first or last three lines of a page (headers/footers); find the **last** line matching `^\s*references\s*$` (case-insensitive) and truncate there. Strips null bytes. Returns `""` on any failure rather than raising.

**State written:** `chunks_embedded`, `chunk_count`, `errors`.

---

### Stage 4 — BERTopic Coding

**File:** `agents/bertopic_coding_agent.py` (559 lines — the largest file) · **Prompt:** `prompts/bertopic_coding_prompts.py` · **LLM: 1 call per cluster**

**Purpose.** The structural heart of v2. Instead of asking an LLM to invent a code for each passage, the system **clusters first and labels second**: BERTopic groups semantically similar chunks, KeyBERT extracts candidate keyphrases *from the actual text* (grounded by construction), and the LLM's job is reduced to selecting/refining among grounded candidates and writing the memo. This simultaneously cuts calls from ~52 to ~10 and reduces hallucination, because the LLM is choosing rather than generating.

**4a — Retrieve embeddings.** Query `chunks` for the salience-filtered `passage_id`s, keep rows with a non-null embedding (parsing pgvector string form if needed), build `embeddings (n, 768)` and a parallel `texts` list. Three distinct guard-and-return paths for: no salience ids, no DB rows, no valid embeddings.

**4b — `run_bertopic_clustering(texts, embeddings)`** (line 44). Extensively hardened for small corpora — every parameter is clamped against `n_samples`:
```
n_samples < 4            → return all zeros (single topic), skip BERTopic entirely
min_cluster_size  = clamp(max(FLOOR, n·FRACTION), 2, n−1)
min_samples       = min(HDBSCAN_MIN_SAMPLES, min_cluster_size)
n_neighbors       = clamp(UMAP_N_NEIGHBORS, 2, n−1)
umap_dim          = clamp(UMAP_HIGH_DIM, 2, n−2)
```
UMAP(`metric='cosine'`, `random_state=42`) → HDBSCAN(`euclidean`, `eom`, `prediction_data=True`) → `BERTopic(calculate_probabilities=True).fit_transform(texts, embeddings=embeddings)` → `reduce_outliers(threshold=BERTOPIC_OUTLIER_MIN_PROBABILITY)` in its own try/except. **Any BERTopic exception collapses everything into a single topic 0** (line 119) — a silent, total degradation of the analysis. The fitted `topic_model` is discarded, so **c-TF-IDF topic words are never retrieved** (B-5).

Determinism comes from the fixed `random_state=42` — non-negotiable for the reproducibility claim.

**4e — Oversized-cluster split** (line 208, runs *before* KeyBERT despite the "4e" label). For any topic holding more than `MAX_CLUSTER_SIZE_FRACTION` (35%) of chunks and ≥4 members: extract that subset, re-run UMAP(≤5 comp) + HDBSCAN(`min_cluster_size=2`); if that still yields ≤1 cluster, force `GaussianMixture(n_components=min(3, n))` and take the hard argmax. Members are relabelled `"{t}_{sub}"`, which converts the whole label array to **strings** from here on. Applied once, never recursively — the goal is to prevent a degenerate "one cluster holds 60% of everything" result, not to perfectly resolve ambiguity.

**Coherence is computed twice, two different ways** — `compute_cluster_coherence()` (line 122) uses the correct upper-triangle mean over `n(n−1)/2` pairs and feeds the `clusters` table; the inline block at line 286–290 uses `fill_diagonal(0).mean()`, dividing by `n²` instead, and feeds the KeyBERT mode decision. The second systematically **understates** coherence (by 25% at n=4, 10% at n=10), so Fix 2's MMR branch almost never fires (B-13).

**4c — KeyBERT candidates** (line 256). Per non-noise topic: concatenate member texts, compute inline coherence, then — **Fix 2** — branch on `KEYBERT_HIGH_COHERENCE_THRESHOLD` (0.60):
- coherence ≥ 0.60 → `use_mmr=True, diversity=0.3` — tight cluster, want the most *representative* phrases near its semantic centre
- coherence < 0.60 → `use_maxsum=True` — diffuse cluster, want *coverage* across the concept space

Both with `keyphrase_ngram_range=(2,4)`, `stop_words='english'`, `nr_candidates=20`, `top_n=5`. Mode and coherence are recorded per cluster for observability. KeyBERT load failure or extraction failure degrades to the literal placeholder `["grounded concept"]`.

**4d — One LLM call per cluster** (line 352).
- **Noise topic (`"-1"`)**: no LLM call. Each noise chunk gets a `codes` row with `code="noise"`, `confidence=0.0`, `verbatim_quote = text[:150]`, `groundedness_status="rejected"`, `flagged_for_review=True`. **These rows are appended to `state["codes"]`** and therefore flow into Stage 5 (B-14).
- **Real topics**: compute the cluster centroid, normalise, rank members by cosine similarity to it, take the **top 5 most central chunks** as representative passages. Render the prompt with query, `top_words` (= `keyphrases[:3]`, *not* c-TF-IDF), full keyphrase list, and the numbered passages. Call `call_with_retry`, parse, `log_llm_call(stage="bertopic_coding", reasoning_role="grounded_theory_specialist")`.
- **Parse failure fallback**: synthesise a code from `keyphrases[0]`, confidence 0.40, and a skeleton memo with `"purpose": "Automatic cluster synthesis."`. Never stops the pipeline.

**4f — DB writes.**
- One `clusters` row per topic: `cluster_index = int(t.split("_")[0])` — so sub-clusters `3_0`, `3_1`, `3_2` all record `cluster_index = 3`, and `parent_cluster_id` is never set even though the column exists (B-15). `bertopic_top_words = keyphrases[:3]`.
- **One `codes` row per member chunk, all sharing the cluster's single code**, reasoning, confidence, and `candidate_codes`. The quote is per-chunk: if the LLM's quote is not an exact case-insensitive substring of that chunk, it is replaced by `chunk_text[:250] + "..."`. Since the quote came from one of five representative passages, **most chunks in a cluster receive their own truncated text as the "verbatim quote"** (B-16).
- Second pass to `UPDATE clusters SET member_code_ids`.

**The conceptual consequence of 4f is the single most important thing to understand about this pipeline:** a "code" is not a per-passage interpretation. It is a cluster label stamped onto every member passage. `len(codes) == len(embedded chunks)`, not the number of distinct concepts. Everything downstream that counts, scores, or clusters "codes" is really operating on passages carrying duplicated labels. This is a defensible design (it preserves passage-level traceability for the groundedness stage) but it must be stated plainly in any write-up, and it makes `traceability_rate` ≈ 1.0 by construction.

**State written:** `bertopic_clusters`, `codes`, `coding_complete`.

**Routing out** — `_cluster_count_router` (`graph/pipeline.py:91`): if non-noise clusters < `MIN_CLUSTER_COUNT` (3) and `salience_retry_attempted` is false → `"salience_retry"`; on a second failure it attempts to set `low_cluster_warning` **inside a router function**, where LangGraph discards state mutations (B-17).

---

### Stage 5 — Groundedness V2

**File:** `agents/groundedness_agent_v2.py` (328 lines) · **Utils:** `utils/nli_verifier.py`, `utils/faiss_retrieval.py` · **LLM: 0 calls**

**Purpose.** The primary theoretical contribution. Replaces v1's binary pass/fail with a three-level scored epistemic framework, computed entirely locally — which is also what removes the second-largest source of API calls.

**5a — Build the index.** Fetch all `chunks` for this `run_id` with embeddings; `build_index()` → FAISS `IndexFlatIP` over L2-normalised vectors (inner product on unit vectors = cosine similarity). Exact search; for 50–500 chunks approximate indexing is unnecessary.

**5b — Per code, three levels:**

**Level 1 — Semantic Support (S).** `search_top_k(index, code_embedding, k=5)`; `S = mean(top-5 similarities)`. Intended to measure *breadth of corpus-level support* — whether the code's conceptual territory recurs across the corpus or is an isolated phenomenon.
> **As implemented, S is not measuring that.** The query vector is the code's own source-chunk embedding, and that chunk is *in* the index, so the top-1 hit is always itself at similarity 1.0. The SSOT specifies the *cluster centroid* as the query. With SPECTER2's high baseline similarity on topically-focused corpora, S also compresses into a narrow high band, carrying little discriminative signal (B-18).

**Level 2 — Entailment (E).** `score_entailment(premise=source_chunk_text, hypothesis=code_text)` against local `cross-encoder/nli-deberta-v3-base`; `E = P(entailment)`.
> **Why a cross-encoder, not a bi-encoder:** premise and hypothesis are encoded *jointly*, so inter-token interaction informs the judgment; SBERT-style independent encoding loses exactly the signal entailment depends on. **Why DeBERTa, not an LLM:** LLM self-reported confidence is not calibrated (Kadavath et al. 2022); DeBERTa-v3-base fine-tuned on MNLI reaches ~90.6% with probabilities calibrated by the fine-tuning, runs locally, and has no rate limit. The code assumes label order `{contradiction:0, neutral:1, entailment:2}`. **Correction, 2026-12-22: this is wrong.** The model's order is contradiction, entailment, neutral, so `E` actually holds the *neutral* score. See B-44 in Part A.

**Level 3 — Contradiction (C).** The novel component — computational **negative case analysis**. `search_in_sim_range(index, code_embedding, 0.30, 0.50, k=5)` retrieves passages that are *topically adjacent but semantically divergent* — the ones most likely to challenge the code. Each is scored as premise against the code as hypothesis.
> **Fix 3 applied** — a **neutral gate**: only passages with `P(neutral) < CONTRADICTION_NEUTRAL_GATE` (0.50) contribute. A passage the model cannot take a side on is uninformative, and its 0.15–0.20 noise-level contradiction probability would otherwise penalise a genuinely grounded code. Genuine contradictions have low neutral mass and pass the gate cleanly.
>
> `C = max(engaged contradiction scores)`, else `0.0`. The winning passage is kept as `contesting_passage` for HI-2 display.
>
> **Empirically this band is probably near-empty.** SPECTER2 chunk-to-chunk similarity on a focused corpus typically sits at 0.7–0.9; the 0.30–0.50 window may match nothing, giving `C = 0.0` for every code and reducing the headline Level-3 contribution to a no-op. **This needs measuring on a real run before any claim is made about it** (B-19).

**Composite.** **Fix 4 applied:**
```python
G = ALPHA·(S × E) + BETA·E − GAMMA·C      # 0.30·(S·E) + 0.45·E − 0.25·C
```
The multiplicative `S × E` term is the point: under the original additive form, a code could clear the verified threshold on broad corpus presence alone while its direct textual entailment was weak. Broad presence without entailment is not groundedness. The product is high only when *both* hold. Worked example from the fixes doc — S=0.8, E=0.4, C=0.1: additive → 0.40 (borderline contested), multiplicative → 0.251 (correctly rejected).

**5c — Adaptive thresholds.** After scoring *all* codes:
```python
verified_threshold = np.percentile(g_scores, 60)
rejected_threshold = np.percentile(g_scores, 30)
```
G ≥ 60th → `verified`; G < 30th → `rejected`; between → `pending` (i.e. contested, awaiting HI-2).

> **This mechanism deserves explicit scrutiny.** It is *defensible* — reportable as *"codes were classified as verified if their composite groundedness score exceeded the 60th percentile of the run-specific distribution"* — and it avoids the indefensible fixed constants of v1. But it **guarantees the same 40/30/30 split on every run regardless of quality**. A run where every code is excellent still rejects 30%; a run where every code is garbage still verifies 40%. "Pass rate" therefore carries zero information about analysis quality, and cross-run comparison of the *labels* is meaningless — only the absolute G values are comparable. The SSOT acknowledges the last point (§16, "Adaptive thresholds are run-specific"). See B-20.

**5d — Epistemic status** — `assign_epistemic_status(S, E, C)` (line 23), a pattern table over thresholds rather than the composite:

| Condition | Label | Meaning |
|---|---|---|
| E≥0.6, C≤0.3, S≥0.5 | `grounded` | well-supported, unchallenged, corpus-wide |
| E≥0.6, C≥0.5, S≥0.5 | `contested` | well-supported **but challenged** — tension present |
| E≥0.6, C≤0.3, S<0.5 | `isolated` | locally supported, not corpus-wide |
| E<0.4, C≤0.3 | `speculative` | weak evidence, unchallenged but unsupported |
| E<0.4, C≥0.5 | `contradicted` | actively contradicted by corpus evidence |
| otherwise | `contested` | borderline default |

`contested` and `contradicted` are the ISR-valuable categories: they surface *theoretical tension in the literature itself*, which a human reader might miss. Note that with C ≡ 0.0 (B-19), `contested` and `contradicted` become unreachable except via the borderline default — gutting the headline finding.

**5e — Persistence.**
- Per code: `UPDATE codes SET semantic_support_score, entailment_score, contradiction_score, groundedness_score, epistemic_status, groundedness_status, groundedness_version` — **one HTTP round trip each** (B-21).
- Per code: `INSERT groundedness_log`. Note `quote_verified` and `entailment_result` are both recorded as `E >= 0.6` — **no actual quote verification happens anywhere in v2**. v1's `SequenceMatcher` check is gone and `GROUNDEDNESS_QUOTE_FUZZY_THRESHOLD` is dead (B-22).
- Per cluster: `epistemic_distribution` (a `Counter` of member statuses) and `is_tension_cluster = (contested + contradicted) / total > 0.40`. Tension cluster ids are collected into state as **strings**.
- Export `groundedness_log.csv` and `epistemic_summary.json`.

**5f — HI-2 is specified, implemented, and never invoked.** `contested_codes` is computed here and then discarded. `human_loop/review_cli.py::show_contested_review` (line 218) is fully written — per-code rich cards showing code, cluster, G/S/E/C, supporting passage, contesting passage, with `[a]`/`[u]`/`[r]`/`[s]` options and full decision logging — and **has zero call sites in the repository**. `state["hi2_decisions"]` is never written. The claim of "two mandatory human intervention points" is currently half true (B-23).

**State written:** `verified_codes`, `rejected_codes`, `tension_cluster_ids`, `errors`. (`groundedness_complete` and `groundedness_scores` are declared in the schema but never set here.)

---

### Stage 6 — Cluster Finalisation

**File:** `agents/clustering_agent.py` (537 lines) · **LLM: 0 calls on the v2 path**

The file holds **two execution paths**, selected at line 530:
```python
if state.get("bertopic_clusters") or state.get("codes") and any("cluster_id" in c for c in state["codes"]):
    return _finalise_clusters(state)   # v2
else:
    return _run_full_clustering(state) # v1 legacy / baselines
```

#### `_finalise_clusters(state)` — the v2 path (line 227)

BERTopic already clustered in Stage 4, so this stage only *finalises*: recompute coherence over the surviving verified codes, apply tension flags, and produce the figures.

1. Fetch `codes` where `run_id` matches **and `groundedness_status = 'verified'`**. Empty → warn and return (which then trips `check_clustering` → `error_handler`).
2. `get_code_embeddings()` — fetch each code's source-chunk embedding by `passage_id`. **Codes inherit their passage's embedding; codes are never embedded standalone.** This is deliberate and important: a 2–6 word code is too sparse to embed meaningfully, so clusters form around *discourse regions in paper space* rather than around word overlap in the labels. It is also the reason TF-IDF + K-means (Baseline 1) is expected to lose.
3. Fetch all `clusters` for the run.
4. Group verified codes by `cluster_id`; per group compute coherence as the upper-triangle mean of pairwise cosine similarity; `UPDATE clusters SET coherence_score, is_tension_cluster`.
5. **Figures** (matplotlib `Agg`), each independently try/excepted so one failure cannot kill the stage:
   - `umap_clusters.png` — fresh 2-D UMAP of verified-code embeddings, coloured by cluster, with a text-placeholder fallback for <2 points
   - `coherence_scores.png` — horizontal bars with the 0.45 warning line
   - `dendrogram.png` — scipy Ward linkage over cluster centroids (≥2 clusters required)
   - `cluster_report.csv` — id, label, coherence, member_count, is_tension_cluster
6. `state["clusters"] = list(clusters_map.values())`, `clustering_complete = True`, `stage_complete`.

**Two reporting defects here.** `clusters_map` is *every* cluster row for the run, including clusters whose members were all rejected in Stage 5 — those enter the report with `coherences.get(cl_id, 1.0)`, i.e. **a fabricated perfect coherence of 1.0** (B-24). And `member_count` is still the Stage 4 value (all member chunks), not the count of verified members, so the report overstates every cluster (B-25). The `stage_complete` elapsed time is hardcoded `1.0` (cosmetic).

#### `_run_full_clustering(state)` — the legacy path (line 410)

The v1 implementation, retained for baselines and the old audit scripts: fetch verified codes → `run_clustering()` → `compute_cluster_coherence()` → one LLM memo call per cluster via `generate_cluster_memo()` → insert clusters, update `codes.cluster_id`, enqueue low-coherence clusters for human review.

`run_clustering()` (line 67) is worth knowing because the evaluation stability metric reuses its shape: 2-D UMAP for visualisation, 10-D or 20-D UMAP for clustering (20 only when n≥50, to avoid overfitting UMAP on small sets), HDBSCAN(`eom`), then the same oversized split with GMM fallback. It ends with a blunt override — **if fewer than 4 non-noise clusters result, discard HDBSCAN entirely and force `GaussianMixture(n_components=min(5, n))`** (line 161), which destroys noise handling and forces assignment. Not on the v2 path, but it is on the legacy path and it is heavy-handed.

**State written:** `clusters`, `clustering_complete`, `noise_codes` (legacy path only).

---

### Stage 7 — Relational Agent / Knowledge Graph

**File:** `agents/relational_agent.py` (396 lines) · **Prompt:** `prompts/relational_prompts.py` · **LLM: 1 call per candidate edge**

**Purpose.** The CGT **axial coding** analogue — not just *what* categories exist, but *how they relate*. None of the three baselines produces anything comparable, so this is a contribution on its own. Phase 1 scope is explicit: cluster-level semantics with LLM-labelled edges, **not** token-level relation extraction (that is Phase 2).

**1. Gather.** Fetch verified codes for the run (`id, passage_id, cluster_id`), fetch their chunk embeddings, and build parallel `embeddings` / `labels` arrays where `labels[i]` is the cluster UUID of code *i*. Four separate early-return guards, each setting empty `kg_nodes`/`kg_edges` and `relational_complete = True` so the pipeline always finishes.

**2. Nodes.** `Neo4jClient().connect()`, then one `MERGE (c:Cluster {cluster_id, run_id}) SET ...` per cluster. `MERGE` (not `CREATE`) makes re-runs idempotent; `run_id` as part of the merge key namespaces runs so multiple analyses coexist in one AuraDB instance. `epistemic_distribution` is serialised to a **JSON string** because Neo4j properties cannot hold nested maps.

**3. Edge candidacy** — `find_edge_candidates()` (line 24). A pair qualifies on **either**:
- mean cross-cluster cosine similarity ≥ `KG_EDGE_CROSS_SIMILARITY_THRESHOLD` (0.35 — deliberately permissive, to catch topically related but distinct clusters), **or**
- ≥ `KG_SHARED_PAPER_EDGE_MIN` (2) papers contributing codes to both clusters

Every pair's similarity and shared-paper count is logged, which is good for debugging threshold choices. Candidates are sorted by similarity and **capped at 50** to bound LLM cost.

> **Bug:** the shared-paper query at line 47 filters on `groundedness_status = 'verified'` but **omits `run_id`**, so it aggregates verified codes from *every run ever stored*. On a database with history, shared-paper counts are inflated and edges are created that this run's data does not support (B-26).

**4. Edge labelling** — `label_edge()` (line 99). **Fix 5 partially applied.** `KG_RELATION_TYPES` is formatted into the system prompt as a closed list; the LLM must choose one; the response is validated against the list and out-of-taxonomy values default to `EXTENDS` with a warning. The rationale is graph queryability: free-text labels produced "extends" / "builds on" / "draws from" as three distinct edge types across runs, making `MATCH ()-[:X]->()` useless.

> **Fix 5 is only half done.** The taxonomy in `settings.py` has **5 of the specified 7 types** — `CONTRASTS_WITH` and, critically, **`THEORETICAL_TENSION` are missing**. Fix 5's stated payoff was that `MATCH ()-[:THEORETICAL_TENSION]->()` would reliably find tension edges across runs; that is currently impossible (B-27).

When `is_tension_edge` is true (both endpoint clusters flagged), a `tension_note` is injected telling the model the edge may represent a methodological tension or unresolved debate.

Two further issues: `GroqLLM()` is **re-instantiated on every edge** (line 114, wasteful), and **`log_llm_call` is never called here** — so every Stage 7 LLM call is invisible to `isr_genai_log`, which is the file the ISR appendix is generated from (B-28).

**5. Edge write.** `direction` selects the Cypher: `A_to_B`, `B_to_A`, or **bidirectional, which writes two directed relationships**. The relationship type is f-string-interpolated into the Cypher (acceptable only because it was validated against the closed taxonomy first; with a free-text label this would be an injection vector). Properties: `confidence`, `run_id`, `is_tension_edge`.

**6. Fallback.** If Neo4j is unavailable, `Neo4jClient.run_query` has already queued every Cypher statement to `data/exports/neo4j_queue_{run_id}.json`, and this stage additionally writes a complete `data/exports/neo4j_graph_{run_id}.json` graph spec. Note: **both land in `data/exports/`, not `outputs/{run_id}/knowledge_graph/`** — which is created empty (D-5).

**State written:** `kg_nodes`, `kg_edges`, `relational_complete`, `errors`.

---

### Stage 8 — Evaluation

**File:** `evaluation/evaluation_agent.py` (282 lines) · **Metrics:** `evaluation/metrics.py` · **LLM: ≤10 calls (baseline 3)**

**Purpose.** Produce the quantitative results table the research claim rests on. Promoted in v2 from a manual script to a first-class pipeline node.

**Steps.**
1. Fetch verified codes; none → skip.
2. Reuse `get_code_embeddings()`; map `cluster_id` → integer labels; compute the four v2 metrics.
3. Run all three baselines.
4. Assemble a four-row comparison (3 baselines + "CGT Multi-Agent V2") across 8 columns.
5. Emit `baseline_comparison.csv`, `comparison_chart.png` (grouped bars: coherence / inter-cluster distance / traceability), `spot_check_sample.csv`.
6. Print a `rich` table, with a plain-text fallback.
7. `stage_complete`; set `evaluation_complete`.

**Metrics (`evaluation/metrics.py`).**
- `cluster_coherence` — mean intra-cluster cosine similarity, noise excluded, singletons counted as 1.0. **Higher better.**
- `inter_cluster_distance` — mean pairwise cosine *distance* between centroids. **Higher better** (more distinct categories).
- `cluster_count_stability` — std of non-noise cluster counts across 10 UMAP seeds. **Lower better.**
- `traceability_rate` — fraction of codes with a non-empty `verbatim_quote`.
- `spot_check_sampler(codes, n=30)` — `random.seed(42)` then `random.sample`, for reproducible human rating.
- `epistemic_calibration_score` / `contradiction_recall` — **Metrics 6 and 7, the two that validate v2's novelty.** Both implemented correctly. **Both are imported and never called.** The agent hardcodes `float("nan")` into all eight cells, and no code anywhere loads a `spot_check_rated.csv` back in (B-29).

**The baselines, and why they currently cannot support the research claim** — this is the most serious cluster of problems in the repository:

| | Specified | Implemented | Consequence |
|---|---|---|---|
| **B1 TF-IDF** (`baseline_tfidf.py`) | TF-IDF on title+abstract → K-means, **k by elbow method** | TF-IDF on the same salience-filtered chunks → K-means with **hardcoded `n_clusters = 3`** (line 64) | "Clusters Count" is a constant, not a finding |
| **B2 Embeddings** (`baseline_embeddings.py`) | **SBERT `all-MiniLM-L6-v2`** on title+abstract → **same UMAP+HDBSCAN as the main pipeline** | **The identical SPECTER2 chunk embeddings** → K-means, `n_clusters = 3` (line 59) | **The SPECTER2-vs-SBERT comparison — the system's stated primary accuracy differentiator — is not being run at all.** B2 is now "SPECTER2 + K-means". |
| **B3 Single-agent** (`baseline_single_agent.py`) | One LLM call per passage, no quote requirement, no groundedness → SPECTER2 + HDBSCAN | LLM called for **the first 10 chunks only** (line 70); every remaining chunk gets `code = first four words of the chunk` and `verbatim_quote = text[:100]`. K-means, `n_clusters = 3`. No ISR logging. | Beyond 10 chunks this is not an LLM baseline. Its traceability is ~1.0 for a trivial reason. **The isolation of the groundedness layer's contribution — the paper's cleanest finding — is not measured.** |

Two further structural problems with the comparison:
- **All four methods are scored in SPECTER2 embedding space**, including TF-IDF's clusters. Since the main pipeline *clusters in that very space*, the metric is structurally biased toward it. This is arguably the right choice (a shared metric space is needed for comparability) but it must be declared.
- **All baselines read the salience-filtered chunk set** (they filter on `ch.get("embedding")`, and only filtered chunks were embedded), so they inherit the v2 system's own preprocessing advantage rather than running on the raw corpus.

`--skip-baselines` is parsed, placed in `initial_state`, and **never read by this agent** — baselines always run (B-30).

---

### Stage 9 — ISR Export

**Node:** `graph/pipeline.py::isr_export_node` → `utils/isr_exporter.py::export_isr_appendix` · **LLM: 0 calls**

Generates `outputs/{run_id}/isr_appendix/`:

- **`genai_use_log.json`** — every `isr_genai_log` row for the run, plus per-stage and grand totals (calls, input/output tokens, latency). This *is* the ISR GenAI Use Appendix. It is only as complete as the `log_llm_call` call sites, which omit Stages 7 and 8 (B-28).
- **`run_metadata.json`** — run_id, query, UTC timestamp, counts (papers / chunks / **verified** codes / clusters), and a reflective dump of every uppercase JSON-serialisable constant in `settings.py`. This is the reproducibility record.
- **`pipeline_summary.md`** — template-filled, no LLM call: GenAI Use (total calls, per-stage split), Corpus, Key Findings (cluster labels, tension cluster labels), a canned Limitations paragraph, Human Oversight.
- **`human_decisions_log.json`** — normally written incrementally by `review_cli`; if absent, back-filled from `human_review_queue`.

Then, if `low_cluster_warning` is set, `warn_low_clusters()` prints a yellow panel and appends to the run log.

> **Bug:** line 159 queries `papers.select("id, is_fulltext")`. **There is no `is_fulltext` column** — it is `fulltext_status`. The query raises, the except swallows it, and every `pipeline_summary.md` ever generated reports *"0 papers had full-text access; 0 used abstract only"* (B-31).

---

## 10. Cross-cutting concerns

### 10.1 Logging and observability — two parallel systems

- **`utils/logging_utils.py::get_logger(name)`** — console + file handlers, `[timestamp] [level] [name] message`, level from `settings.LOG_LEVEL`, `propagate=False`, idempotent (returns early if handlers already attached). Writes to **`data/exports/pipeline_{YYYY-MM-DD}.log`** — one file per *day*, shared across runs.
- **`utils/observability.py`** — `pipeline_header()` and `stage_complete()` render `rich` panels and append JSON lines to **`outputs/{run_id}/logs/pipeline_{run_id}.log`**. Also reconfigures stdout/stderr to UTF-8 at import and degrades `✓` to `[OK]` when the console encoding is not UTF-8 (Windows).

Both files are named `pipeline_*.log` and contain different things. Neither contains what the other has. The v2 plan's audit check "no ERROR entries in `outputs/{run_id}/logs/pipeline_{run_id}.log`" cannot work, because errors go to the other file (D-4).

### 10.2 Error-handling philosophy

The declared rule is **"item-level failure is tolerated and logged; stage-level failure is escalated."** The implementation is inconsistent:

| Pattern | Where | Assessment |
|---|---|---|
| Per-paper quarantine with stderr report and corpus rebuild | `salience_filter_agent` step 4 | **Exemplary** — exactly the intended pattern |
| Independent try/except per figure | `_finalise_clusters` | Good — one broken plot cannot kill the stage |
| Guard-and-return with `state["errors"].append` | every agent's entry | Good in principle |
| **Blanket try/except around an entire agent body** | `ingest_agent:225–382` | **Bad** — turns any failure into a silent empty-corpus continuation (B-8) |
| **BERTopic exception → all chunks become topic 0** | `bertopic_coding_agent:119` | **Bad** — total analytical collapse reported only as a warning |
| `error_handler` node: dump state to JSON, raise `RuntimeError` | `graph/pipeline.py:26` | Correct, but only reachable from two routers |

Only two conditions actually route to `error_handler`: zero verified codes after Stage 5, and zero clusters after Stage 6. **Empty corpus, zero chunks, and zero embeddings all pass through silently** and surface three stages later as "no verified codes".

`utils/fallback.py` — the module the v1 architecture designates as the central retry/degradation strategy — **contains only a docstring**. So does `retrieval/rag.py` (superseded in practice by `utils/faiss_retrieval.py`).

### 10.3 Neo4j graceful degradation

`Neo4jClient` never raises on connection failure. `connect()` returns a boolean and sets `self.available`; `ping()` runs `RETURN 1` with a 5 s connection timeout (AuraDB free instances sleep and need waking). When unavailable, `run_query()` appends `{query, params, timestamp}` to `data/exports/neo4j_queue_{run_id}.json` and returns `[{"status": "queued", ...}]`, so callers proceed unchanged. `neo_4j.py` at the repo root replays a queue — but with a **hardcoded `run_id`** from a past run.

### 10.4 State schema hygiene

`PipelineState` declares 32 keys. Three keys are written that are **not declared**: `skip_baselines` (main.py), `evaluation_complete` (evaluation agent), `isr_export_complete` (isr_export_node). LangGraph builds channels only for declared keys, so undeclared keys are filtered out — which is a second, independent reason `--skip-baselines` cannot work. Conversely, `groundedness_scores` and `groundedness_complete` are declared and never written.

---

## 11. Support scripts, tests, and audits

### 11.1 Inspection scripts (`tests/test_*.py`)

Per the v1 architecture these are **not unit tests** — they are *inspection scripts* a researcher runs after a stage to see what it actually produced: print a human-readable summary, save at least one plot, flag anomalies, and read from Supabase without re-running the pipeline. "In CGT research you cannot just trust the output — you need to see inside it."

| File | Entry point | Default run_id |
|---|---|---|
| `test_ingest.py` | `inspect_ingest(run_id, query_tag)` | `"test_run_123"` |
| `test_sensing.py` | `visualize_sensing(run_id)` | `"audit_run_phase1"` |
| `test_coding.py` | `run_coding_inspection(run_id)` | `"audit_run_phase3"` |
| `test_groundedness.py` | `run_groundedness_inspection(run_id)` | `"audit_run_phase2"` |
| `test_groundedness_v2.py` | `run_tests()` | `"test_run"` |
| `test_clustering.py` | `run_clustering_inspection(run_id)` | `"audit_run_phase2"` |
| `test_relational.py` | `run_relational_inspection(run_id)` | `"audit_run_phase2"` |
| `test_salience.py` | `main()` | — |

The stale default run_ids mean running any of these without an argument inspects a run that does not exist. `test_salience.py:24` **mutates `settings.MAX_PAPERS_PER_QUERY = 3` at import time** — harmless while nothing imports it, a landmine if anything ever does.

### 11.2 Audit scripts — the gate system is out of date

The methodology's central rule is *"No phase begins until the previous phase's audit passes."* The audit scripts in `tests/` are **v1 audits**:

| Script | Actually audits | Status |
|---|---|---|
| `audit_phase0.py` | Connections + base schema | Still valid |
| `audit_phase1.py` | v1 ingest | Partly valid |
| `audit_phase2.py` | v1 sensing | Partly valid |
| `audit_phase3.py` | **imports `agents.coding_agent`** — the retired v1 per-chunk coder | Audits code not in the pipeline |
| `audit_phase4.py` | **imports `agents.groundedness_agent`** — the retired v1 binary checker | Audits code not in the pipeline |
| `audit_phase5.py` | Clustering | Partly valid |
| `audit_phase6.py` | Relational | Partly valid |
| `audit_phase7.py` | Evaluation | Partly valid |
| `audit_phase8.py` | v1 end-to-end | Invokes the v1 topology |
| `audit_v2.py` | v2 base setup, 7 checks | Valid |

**`tests/audit_phase10.py` — the v2 end-to-end audit the plan requires (8 checks, gate 8/9 after Fix 6) — does not exist.** So the v2 pipeline has never been gated end-to-end by its own methodology. This also means the LLM-call-budget check (the plan's "hardest" check) has never run.

`agents/coding_agent.py` (284 lines) and `agents/groundedness_agent.py` (293 lines) are the retired v1 agents, retained only for those two stale audits.

### 11.3 Root-level utilities

| File | Purpose | Note |
|---|---|---|
| `inspect_run.py` | Browse the 10 most recent runs, drill into clusters/codes | Genuinely useful; `--run-id` optional |
| `cleanup_fulltext.py` | Wipe `data/fulltext/` PDFs with a rich confirm prompt | Fine |
| `utils/db_wipe.py` | Delete one run's rows + its Neo4j nodes | Called by `main.py` |
| `utils/db_wipe_all.py` | Nuke every pipeline table + the whole graph | Dangerous but clearly labelled |
| `neo_4j.py` | Replay an offline Cypher queue | **Hardcoded `run_id = "cgt_2_20260523_153111"`** |
| `replay_relational_cgt_run_11.py` | Re-run Stage 7 for one historical run | **Hardcoded run_id and query** |
| `notebooks/phase1_analysis.ipynb` | — | **A single markdown cell. Empty placeholder.** |

The two hardcoded replay scripts are one-off debugging artefacts that were committed. They should be parameterised or deleted.

---

## 12. LLM call budget — planned vs actual

| Stage | Planned | Actual | Logged to `isr_genai_log`? |
|---|---|---|---|
| 1 Query expansion | 1 | 1 | ✅ |
| 4 BERTopic coding | n_clusters (8–12) | n_clusters, **+1 per sub-cluster after oversized splits** | ✅ |
| 7 Relational | 4–6 | **1 per candidate edge, capped at 50** | ❌ **not logged** |
| 8 Evaluation (B3) | counted separately | ≤10 | ❌ **not logged** |
| **Total** | **13–19** | **~11–60+** | **partially logged** |

Two reasons the real number can exceed the stated ≤18 budget:
1. Stage 7 makes one call per *candidate edge*, not per "distinct cluster pair". With 10 clusters, the permissive 0.35 similarity threshold can qualify most of the 45 pairs, and the cap is 50.
2. Oversized-cluster splitting in Stage 4 multiplies cluster-labelling calls.

And because Stages 7 and 8 never log, **`genai_use_log.json` systematically under-reports the run** — which is precisely the artefact ISR transparency depends on. Any budget claim made from this appendix today is wrong.

---

## 13. Defect register

*Three more defects, B-44 to B-46, were added on 2026-12-22. They are in Part A, section A4. B-44 is P0.*

Severity: **P0** = produces wrong research output or a dead headline feature · **P1** = feature silently does nothing, or a real correctness bug · **P2** = waste, hygiene, cosmetics · **D** = documentation wrong.

### P0 — research validity

| # | Defect | Location |
|---|---|---|
| **B-2** | **Baseline 2 does not test what it exists to test.** Specified as SBERT `all-MiniLM-L6-v2` on title+abstract with the pipeline's own UMAP+HDBSCAN; implemented as the *identical SPECTER2 chunk embeddings* + K-means. The SPECTER2-vs-general-embeddings comparison — the stated primary accuracy differentiator — is not being run. | `evaluation/baseline_embeddings.py:59,161` |
| **B-3** | **Baseline 3 is an LLM baseline for 10 chunks only.** Every chunk after index 9 gets `code = first four words` and `verbatim_quote = text[:100]`. The isolation of the groundedness layer's contribution is therefore not measured, and B3's traceability of ~1.0 is an artefact. | `evaluation/baseline_single_agent.py:70,100-109` |
| **B-4** | **All three baselines hardcode `n_clusters = 3`.** No elbow method, no HDBSCAN. "Clusters Count" is a constant across every baseline row of the results table. | `baseline_tfidf.py:64`, `baseline_embeddings.py:59`, `baseline_single_agent.py:113` |
| **B-16** | **`verbatim_quote` is usually the chunk's own truncated text.** One LLM quote per cluster is stamped onto every member chunk; when it is not an exact substring of that chunk (the common case, since it came from one of five representative passages) it is replaced by `chunk_text[:250]`. `traceability_rate` ≈ 1.0 by construction and is not evidence of grounding. | `agents/bertopic_coding_agent.py:499-501` |
| **B-18** | **Semantic Support (S) does not measure corpus breadth.** The query vector is the code's own source-chunk embedding and that chunk is in the FAISS index, so top-1 is always self at 1.0. SSOT specifies the cluster centroid. S is inflated and weakly discriminative. | `agents/groundedness_agent_v2.py:158` |
| **B-19** | **Contradiction (C) is probably identically 0.0.** The 0.30–0.50 similarity retrieval band is likely empty on a focused SPECTER2 corpus (typical chunk-chunk similarity 0.7–0.9). If so, Level 3 — the novel contribution — contributes nothing, and `contested`/`contradicted` become unreachable except via the borderline default. **Measure this on a real run before claiming anything about it.** | `agents/groundedness_agent_v2.py:166`, `settings.py:114-115` |
| **B-20** | **Percentile thresholds force a fixed 40/30/30 verified/pending/rejected split every run**, independent of actual quality. "Pass rate" is uninformative; label-level cross-run comparison is meaningless. Defensible as a method, but must be reported as such — and a quality floor should be considered. | `agents/groundedness_agent_v2.py:210-211` |
| **B-23** | **HI-2 is never invoked.** `show_contested_review` is fully implemented with zero call sites; `hi2_decisions` is never written; `contested_codes` is computed in Stage 5 and discarded. The "two mandatory human intervention points" claim is currently half true. | `human_loop/review_cli.py:218`; absent from `groundedness_agent_v2.py` |
| **B-28** | **Stages 7 and 8 never call `log_llm_call`**, so `isr_genai_log` — and the `genai_use_log.json` appendix generated from it — systematically under-report the run. Directly contradicts agent rule #9 ("ISR logging is not optional. Missing entries are a research integrity issue."). | `agents/relational_agent.py:99-148`, `evaluation/baseline_single_agent.py` |
| **B-29** | **Metrics 6 and 7 are never computed.** `epistemic_calibration_score` and `contradiction_recall` are implemented and imported, then every cell is hardcoded `float("nan")`. No code reads a rated spot-check CSV back in. These are the two metrics that validate v2's novelty. | `evaluation/evaluation_agent.py:111-148`; no loader exists |

### P1 — silent no-ops and correctness bugs

| # | Defect | Location |
|---|---|---|
| **B-1** | **`--max-papers` does nothing.** `main.py` sets `settings.MAX_PAPERS`; ingest reads `MAX_PAPERS_PER_QUERY`. Separately, `fetch_openalex`'s `max_results` parameter is accepted and never used — `per-page` is hardcoded to 50. | `main.py:102`, `ingest_agent.py:36,47,292` |
| **B-5** | **BERTopic's c-TF-IDF output is discarded.** `run_bertopic_clustering` returns only the topic array; the fitted model is dropped. `bertopic_top_words` is actually `keyphrases[:3]`, and the prompt mislabels them "Top c-TF-IDF Representative Words". SSOT §7.2 names c-TF-IDF as a core reason for choosing BERTopic. | `bertopic_coding_agent.py:117,396,479` |
| **B-6** | Local embeddings load **`allenai/specter2_base`** (base encoder) rather than SPECTER2 with its proximity adapter. `settings.EMBEDDING_MODEL = "allenai/specter2"` is never read. Methodologically material — the citation-trained adapter is the whole argument for SPECTER2. | `models/embeddings.py:34` |
| **B-7** | **MiniLM fallback vectors are zero-padded 384→768** to satisfy the pgvector column. Padded vectors are geometrically incomparable to SPECTER2 vectors but are stored and used identically, silently corrupting similarity for affected chunks. (Also makes the planned "384 for fallback chunks" audit check unsatisfiable.) | `models/embeddings.py:69-72` |
| **B-8** | **`ingest_agent`'s entire body is one try/except** that appends to `errors` and returns normally. Any failure — plus the `MIN_PAPERS_TO_PROCEED` path and the `quit` path — yields a silent empty-corpus continuation. No error routing exists after ingest. | `ingest_agent.py:225-382` |
| **B-9** | **`wipe_run(run_id)` is a no-op on fresh runs** — the run_id is timestamped and brand new, so nothing matches. Agent rule #8 ("DB is wiped at run start… no accumulation of stale data") is unmet; Supabase accumulates every run forever, which is what makes B-26 harmful. | `main.py:160`, `utils/db_wipe.py` |
| **B-10** | **Fix 6's salience-retry node is inert.** It increments `SALIENCE_TOP_FRACTION`, which the salience agent never reads (it uses `mean + 0.2σ`). The retry re-chunks, re-embeds, and re-clusters identical data for an identical result. Pure wasted work plus one wasted round of LLM cluster-labelling. | `graph/pipeline.py:103-114` vs `salience_filter_agent.py:229` |
| **B-13** | **Coherence is computed two different ways.** `compute_cluster_coherence` uses the correct upper-triangle mean; the inline KeyBERT-mode block uses `fill_diagonal(0).mean()`, dividing by n² instead of n(n−1). The latter understates coherence by ~25% at n=4, so **Fix 2's MMR branch almost never fires**. | `bertopic_coding_agent.py:122-145` vs `286-290` |
| **B-14** | **Noise chunks enter groundedness scoring.** Rows with `code="noise"` are appended to `state["codes"]`; Stage 5 overwrites their `groundedness_status`, so a literal "noise" code above the 60th G percentile is marked **verified** and flows into clustering, the KG, and the evaluation table. | `bertopic_coding_agent.py:357-378`, `groundedness_agent_v2.py:143` |
| **B-17** | **`low_cluster_warning` set inside a router is discarded.** LangGraph routers return a string; state mutations in them are not persisted. The warning banner therefore never fires. | `graph/pipeline.py:100` |
| **B-21** | **Two HTTP round trips per code** in Stage 5 (one `codes` UPDATE, one `groundedness_log` INSERT), unbatched. Hundreds of codes means hundreds of sequential requests. | `groundedness_agent_v2.py:232-258` |
| **B-22** | **No quote verification exists in v2.** `quote_verified` is recorded as `E >= 0.6`. v1's `SequenceMatcher` fuzzy check is gone and `GROUNDEDNESS_QUOTE_FUZZY_THRESHOLD` is dead. Combined with B-16, nothing verifies that a quote appears in its passage. | `groundedness_agent_v2.py:249` |
| **B-24** | **Clusters with zero verified members report coherence 1.0.** `coherences.get(cl_id, 1.0)` is applied to every cluster row, including those whose members were all rejected. The coherence chart and CSV show fabricated perfect scores. | `clustering_agent.py:313,391` |
| **B-25** | **`member_count` is never updated after groundedness.** The cluster report carries the Stage 4 count (all member chunks), overstating every cluster relative to its verified membership. | `clustering_agent.py:396` |
| **B-26** | **Shared-paper edge candidacy queries across all runs.** The query filters `groundedness_status='verified'` but omits `run_id`, inflating shared-paper counts with history from every prior run and creating edges this run's data does not support. | `relational_agent.py:47` |
| **B-27** | **Fix 5 taxonomy incomplete — 5 of 7 types.** `CONTRASTS_WITH` and `THEORETICAL_TENSION` are missing, so the fix's stated payoff (`MATCH ()-[:THEORETICAL_TENSION]->()` across runs) is unachievable. | `settings.py:125-131` |
| **B-30** | **`--skip-baselines` does nothing.** Set into `initial_state`, never read by the evaluation agent, and not in `PipelineState` (so LangGraph filters it out anyway). Baselines always run. | `main.py:225`, `evaluation_agent.py` |
| **B-31** | **`pipeline_summary.md` always reports 0 full-text / 0 abstract-only.** The query selects a non-existent `is_fulltext` column (the real column is `fulltext_status`); the exception is swallowed and both counters stay 0. | `isr_exporter.py:159-161` |
| **D-1** | **`--resume` is non-functional.** `MemorySaver` is in-process; a new process has no checkpoints, so `get_state().next` is empty and main concludes the run is complete and exits 0. Needs `SqliteSaver`/`PostgresSaver` to work as documented. | `graph/pipeline.py:211`, `main.py:124-131` |
| **B-32** | **Run isolation is broken at the schema level.** `papers.openalex_id` is globally unique with a single `run_id` column, and `chunks.passage_id` (`{paper_uuid}_{index}`) is globally unique — so re-running an overlapping corpus **reassigns existing papers and chunks to the new run**, silently detaching them from earlier runs whose `codes` still reference them. | `db/schema.sql`, upserts in ingest/salience/sensing |

### P2 — waste and hygiene

| # | Defect | Location |
|---|---|---|
| **B-11** | **Every PDF is parsed and chunked twice per run** — once in Stage 3, again in Stage 3b. Deterministic, so ids align, but all extraction and MMR sampling is duplicated. | `salience_filter_agent.py:107-153` + `sensing_agent.py:372-403` |
| **B-12** | `salience_scores` delete uses `.in_("passage_id", [...])` with hundreds of ids — long URL, HTTP 414 risk on large corpora. | `salience_filter_agent.py:261` |
| **B-15** | Sub-clusters all record `cluster_index = int(t.split("_")[0])`, so `3_0/3_1/3_2` collide on index 3; `parent_cluster_id` is never set despite existing in the schema; `is_sub` is computed and unused. | `bertopic_coding_agent.py:464-468` |
| **B-33** | 4–5 sentence-transformer/NLI models load per run (SPECTER2 ×2, MiniLM for chunking, KeyBERT's own, DeBERTa). `GroqLLM()` is re-instantiated per edge in Stage 7. | `ingest_agent.py:272`, `sensing_agent.py:362`, `relational_agent.py:114` |
| **B-34** | `utils/fallback.py` and `retrieval/rag.py` are **docstring-only stubs**, though the v1 architecture designates `fallback.py` as the central error-handling module. | both files |
| **B-35** | `notebooks/phase1_analysis.ipynb` contains **one markdown cell**. `neo_4j.py` and `replay_relational_cgt_run_11.py` carry **hardcoded run_ids**. `test_*.py` default to stale run_ids. `test_salience.py:24` mutates global settings at import. | repo root, `tests/` |
| **B-36** | **`tests/audit_phase10.py` does not exist** — the v2 end-to-end audit gate the plan requires has never been run. `audit_phase3/4.py` audit the retired v1 agents. `agents/coding_agent.py` and `agents/groundedness_agent.py` survive only for those stale audits. | `tests/` |
| **B-37** | `schema_v2_migration.sql` uses `ADD CONSTRAINT chk_epistemic_status` with no `IF NOT EXISTS` (Postgres has no such form), so re-running the migration fails on that statement. | `db/schema_v2_migration.sql` |
| **B-38** | Query expansion renders prompts via `PROMPT.messages[0].prompt.template` — reaching into LangChain internals, brittle across versions. | `query_expansion_agent.py:53-54` |
| **B-39** | `requirements.txt` pins `sentence-transformers<3.0.0` and leaves `numpy` open above 1.26 — a known compatibility hazard with `hdbscan`/`umap-learn`/BERTopic under numpy 2.x and Python 3.13. Worth pinning deliberately. | `requirements.txt` |
| **B-40** | `stage_complete(..., 1.0)` hardcodes elapsed time in `_finalise_clusters` and `evaluation_agent`. | `clustering_agent.py:404`, `evaluation_agent.py:279` |
| **B-41** | Chunking separators omit `". "`, so splits can land mid-sentence where the plan intended sentence boundaries. | `utils/chunking.py:44` |
| **B-42** | `include_terms` / `exclude_terms` / `adjacent_domains` / `not_relevant_domains` are generated, stored, and **never used**. The exclusion half of the anti-contamination design is unimplemented; contamination control rests solely on the Stage 2 relevance filter. | `query_expansion_agent.py:81-90` |
| **B-43** | Three keys are written to state but undeclared in `PipelineState` (`skip_baselines`, `evaluation_complete`, `isr_export_complete`); two are declared and never written (`groundedness_scores`, `groundedness_complete`). | `graph/state.py` |

### D — documentation defects (README unless noted)

| # | Defect |
|---|---|
| **D-2** | Claims papers come from **Semantic Scholar**; the code uses **OpenAlex** throughout, including the troubleshooting `curl` example. |
| **D-3** | *"No manual schema creation needed — Supabase auto-creates on first insert."* **False and actively harmful.** `db/schema.sql` and `db/schema_v2_migration.sql` must both be run by hand in the SQL Editor or every write fails. |
| **D-4** | Documents one log at `outputs/<run_id>/logs/pipeline.log`. Reality: two files — JSON stage summaries at `outputs/{run_id}/logs/pipeline_{run_id}.log`, and the real Python log at `data/exports/pipeline_{date}.log`. |
| **D-5** | Neo4j fallback documented at `data/fallback_queue.json` with a replay script `utils/neo4j_fallback_replay.py`. Reality: `data/exports/neo4j_queue_{run_id}.json` + `neo4j_graph_{run_id}.json`; **the replay script does not exist** (`neo_4j.py` does, with a hardcoded run_id). The `outputs/{run_id}/knowledge_graph/` directory is created and never written to. |
| **D-6** | Claims Supabase `kg_nodes` and `kg_edges` tables, and gives example Cypher over `:Code`, `:Category`, `:Paper` nodes with `:CONTAINS`/`:APPEARS_IN`. **None of these exist** — the graph has only `:Cluster` nodes and taxonomy-typed relationships. Every example query returns zero rows. |
| **D-7** | The "Running Specific Sections" phase→script mapping is wrong at nearly every row (claims phase4=BERTopic, phase5=groundedness, phase7=KG, phase8=evaluation; actually phase3=v1 coding, phase4=v1 groundedness, phase5=clustering, phase6=relational, phase7=evaluation, phase8=v1 e2e). |
| **D-8** | Instructs `cp .env.example .env`; the file was deleted from the repo (commit `90c35f4`). |
| **D-9** | Documents Unpaywall setup as a required step; `attempt_fulltext` **skips Unpaywall entirely** ("Stubbed out/bypassed per user directive"). `UNPAYWALL_EMAIL` is never read. The `papers.unpaywall_oa_url` column is populated from OpenAlex's `oa_url`. |
| **D-10** | Describes resume as working ("LangGraph saves checkpoint after each agent… continues from the next node"). See D-1 — it cannot work with `MemorySaver`. |
| **D-11** | `SPECTER2_USE_LOCAL = True` is described as downloading ~2 GB; `specter2_base` is ~440 MB. Groq pricing/rate-limit figures and the "$5–15 per run" estimate are stated with false precision and contradict the free-tier design the architecture is built around. |
| **D-12** | Output-structure tree documents roughly 25 files per run; the pipeline actually writes **12**. `corpus/` and `knowledge_graph/` are always empty; no `nli_scores.json`, `codes.json`, `chunks.json`, `memos.json`, `ISR_Appendix.md/pdf`, or `cluster_visualizations/`. |
| **D-13** | Documents `get_embeddings_batch(texts)` and a `query_expansion_agent` returning a flat list of strings. Neither API exists — it is `EmbeddingModel().embed_texts()` and a structured `retrieval_topics` dict. |

---

## 14. What deployment would require

The stated goal is a deployed web application that is genuinely useful. Taking the register above as the starting point:

**Must fix before any run is used as evidence** (P0 group): the three baselines (B-2/B-3/B-4), quote grounding (B-16/B-22), S and C validity (B-18/B-19), HI-2 wiring (B-23), ISR log completeness (B-28), and Metrics 6/7 (B-29). Until these land, the comparison table is not defensible and the appendix under-reports.

**Must fix before a multi-user deployment** (architectural, not cosmetic):
- **Run isolation (B-32)** — a web app runs many analyses over one database. Papers and chunks currently get reassigned between runs. Needs composite keys or run-scoped chunk ids, plus a `run_id` filter on every query (B-26 is the first symptom).
- **Durable checkpointing (D-1)** — `MemorySaver` cannot survive a request boundary, let alone a worker restart. `PostgresSaver` against the existing Supabase instance is the natural fit and makes `--resume` real.
- **The human-in-the-loop points are `input()` calls.** HI-1 and HI-2 block on stdin. A web deployment needs LangGraph `interrupt()` with the decision arriving over HTTP. This is the largest single piece of work and it touches `review_cli.py`, both agents, and the graph wiring.
- **Per-code DB round trips (B-21)** and double PDF parsing (B-11) are tolerable in a CLI and not in a request path.
- **Model loading (B-33)** — 4–5 model loads per run must become a warm, shared process.

**Should fix for honesty of the artefact:** the README is wrong in thirteen documented ways (D-group). For a public deployment it should be rewritten from this file rather than patched.

**The cheap, high-value fixes** — worth doing first, in roughly this order: B-31 (one-word column name), B-27 (two list entries), B-26 (add a `run_id` filter), B-13 (use the correct coherence function), B-1 and B-30 (make two documented flags real), B-14 (exclude `code="noise"` from Stage 5), B-24/B-25 (stop reporting fabricated 1.0 coherence and stale member counts), B-28 (add two `log_llm_call` sites). None is more than a few lines, and together they remove most of the silently-wrong numbers from the output.

---

*Written from the state of the repository at commit `f06659b` on branch `claude/relaxed-pascal-v442gl`. When the code changes, this file is stale — update §9 and §13 together with any fix.*
