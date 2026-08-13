# CGT Multi-Agent Qualitative Coding Pipeline

A multi-agent LLM system for **Computational Grounded Theory (CGT)** research. This framework automates qualitative coding, clustering, and knowledge graph construction from academic paper corpora using advanced NLP, embeddings, and LLM-powered reasoning.

**Developed:** May 2026 | **Latest:** Phase V2 with BERTopic, Query Expansion, and Knowledge Graphs

---

## Table of Contents

- [Overview](#overview)
- [Architecture](#architecture)
- [Prerequisites](#prerequisites)
- [Environment Setup](#environment-setup)
  - [Supabase Configuration](#supabase-configuration)
  - [Neo4j Configuration](#neo4j-configuration)
  - [LLM Provider (Groq)](#llm-provider-groq)
  - [HuggingFace & Embeddings](#huggingface--embeddings)
  - [Unpaywall API](#unpaywall-api)
- [Installation](#installation)
- [Configuration](#configuration)
- [Running the Pipeline](#running-the-pipeline)
  - [Full Pipeline Execution](#full-pipeline-execution)
  - [Running Specific Sections](#running-specific-sections)
  - [Resume Interrupted Runs](#resume-interrupted-runs)
- [Output Structure](#output-structure)
- [Advanced Usage](#advanced-usage)
- [Troubleshooting](#troubleshooting)

---

## Overview

This pipeline implements an end-to-end qualitative research methodology:

1. **Query Expansion** → Expand and optimize research queries
2. **Paper Ingestion** → Fetch and process academic papers via Semantic Scholar
3. **Salience Filtering** → Pre-filter papers by methodological relevance
4. **Sensing** → Validate corpus structure and paper quality
5. **BERTopic Coding** → Generate initial qualitative codes using LLM + topic modeling
6. **Groundedness Verification** → Verify codes are grounded in source text via NLI
7. **Hierarchical Clustering** → Cluster codes into categories using UMAP + HDBSCAN
8. **Knowledge Graph** → Build relational graph in Neo4j connecting codes, categories, and papers
9. **Evaluation** → Run baseline comparisons (TF-IDF, single-agent, embeddings)
10. **Export** → Generate ISR appendix and comprehensive audit logs

**Key Technologies:**
- **Framework:** LangGraph (agentic workflow orchestration)
- **LLM:** Groq API (Llama 3.3 70B)
- **Embeddings:** SPECTER2 (citation-trained for academic papers)
- **Databases:** Supabase (PostgreSQL) + Neo4j AuraDB (knowledge graph)
- **Clustering:** UMAP + HDBSCAN + Gaussian Mixture Models
- **Topic Modeling:** BERTopic + KeyBERT
- **Verification:** NLI (via HuggingFace)

---

## Architecture

### Pipeline Flow

```
START
  ↓
[Query Expansion] ← Optimize research query
  ↓
[Ingest] ← Fetch papers from Semantic Scholar
  ↓ (conditional: rerun with new query)
  ↓
[Salience Filter] ← Pre-filter by methodological relevance
  ↓
[Sensing] ← Validate corpus integrity
  ↓
[BERTopic Coding] ← Generate initial codes via LLM + topic modeling
  ↓ (conditional: insufficient clusters → relax threshold → retry)
  ↓
[Groundedness V2] ← Verify codes are quoted/entailed in source text
  ↓ (conditional: no verified codes → ERROR)
  ↓
[Clustering] ← Cluster codes into categories
  ↓ (conditional: empty clusters → ERROR)
  ↓
[Relational (KG)] ← Build Neo4j knowledge graph
  ↓
[Evaluation] ← Run baseline comparisons
  ↓
[ISR Export] ← Export results and audit logs
  ↓
END
```

### Agent Responsibilities

| Agent | Responsibility | Key Outputs |
|-------|-----------------|------------|
| **Query Expansion** | Expands query with synonyms; generates include/exclude terms | `query_expansions`, `include_terms`, `exclude_terms` |
| **Ingest** | Fetches papers, extracts full-text, chunks into passages | `papers`, `chunks`, Supabase records |
| **Salience Filter** | Ranks chunks by relevance to research topic | `salience_scores`, filtered chunk list |
| **Sensing** | Validates corpus: citation counts, duplicate detection, quality metrics | Quality report, warnings |
| **BERTopic** | Generates initial codes via LLM coding agent + BERTopic clustering | `codes`, `bertopic_clusters`, confidence scores |
| **Groundedness V2** | Verifies codes quote passages; checks entailment via NLI | `verified_codes`, `groundedness_reports` |
| **Clustering** | Groups verified codes into categories (HDBSCAN + GMM) | `clusters`, category hierarchies |
| **Relational (KG)** | Builds knowledge graph: nodes (codes, categories, papers), edges (relationships) | Neo4j graph, `kg_edges`, `kg_nodes` |
| **Evaluation** | Compares vs. baselines: TF-IDF, single-agent, embeddings | Eval metrics, comparison reports |
| **ISR Export** | Exports ISR appendix, audit logs, visualizations | JSON/CSV exports in `outputs/` |

---

## Prerequisites

### System Requirements

- **OS:** Windows, macOS, or Linux
- **Python:** 3.11+ (3.11 or 3.12 recommended)
- **Memory:** 8GB+ RAM (16GB+ for local SPECTER2 embeddings)
- **Storage:** 50GB+ (for papers, embeddings, Neo4j data)

### Required Services

You must provision **three cloud services** before running the pipeline:

1. **Supabase** (PostgreSQL database for runs, papers, codes, metadata)
2. **Neo4j AuraDB** (Graph database for knowledge graph)
3. **Groq API** (LLM provider for qualitative coding)

Optional:
- **HuggingFace** (for local inference or Inference API calls)
- **Unpaywall API** (free; for full-text paper retrieval)

---

## Environment Setup

### Step 1: Supabase Configuration

Supabase is a managed PostgreSQL + vector store. It stores all pipeline metadata, papers, chunks, codes, and run records.

#### 1.1 Create Supabase Project

1. Go to [supabase.com](https://supabase.com) and sign up / log in
2. Click **"New Project"**
3. Enter:
   - **Name:** `cgt-pipeline` (or similar)
   - **Database password:** Generate a strong password (save it!)
   - **Region:** Choose closest to you
   - **Pricing:** Free tier is sufficient for testing; Pro tier ($25/mo) for production
4. Wait ~2 minutes for provisioning

#### 1.2 Retrieve Supabase Credentials

In your Supabase project dashboard:

1. Go to **Settings → API**
2. Copy:
   - **Project URL** → `SUPABASE_URL`
   - **anon public** key → `SUPABASE_ANON_KEY`
   - **service_role secret** → `SUPABASE_SERVICE_ROLE_KEY` (⚠️ keep secret!)


#### 1.3 Initialize Database Schema

The pipeline auto-creates tables on first run. Tables include:
- `runs` — Pipeline execution records
- `papers` — Academic papers (title, abstract, DOI, metadata)
- `chunks` — Paper text chunks (passage, embedding, salience score)
- `codes` — Qualitative codes (text, confidence, agent name)
- `verified_codes` — Codes that passed groundedness verification
- `clusters` — Code categories (name, member codes, memo)
- `kg_nodes` — Knowledge graph nodes (code, category, paper)
- `kg_edges` — Knowledge graph relationships (source → target, relationship type, confidence)

No manual schema creation needed—Supabase auto-creates on first insert.

---

### Step 2: Neo4j Configuration

Neo4j AuraDB is a fully managed graph database. It stores the knowledge graph: nodes (codes, categories, papers) and edges (relates_to, part_of, cited_in, etc.).

#### 2.1 Create Neo4j AuraDB Instance

1. Go to [neo4j.com/aura](https://neo4j.com/aura) and sign up / log in
2. Click **"New Instance"**
3. Configure:
   - **Instance Name:** `cgt-kg` (or similar)
   - **Type:** AuraDB Free or Professional
   - **Backup:** Enable if desired (Free tier = limited)
4. Set database password (save it!)
5. Wait for startup (~1 minute)

#### 2.2 Retrieve Neo4j Credentials

In your AuraDB instance page:

1. Click **"Copy Connection URI"** → `NEO4J_URI` (e.g., `bolt+s://abc123.neo4j.io`)
2. **Username:** Default is `neo4j`
3. **Password:** The password you set during creation → `NEO4J_PASSWORD`

Example values:
```
NEO4J_URI=bolt+s://abc123def456.neo4j.io:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=your_secure_password_here
```

#### 2.3 Neo4j Fallback Mode

The pipeline has a **fallback mode** if Neo4j is unavailable:
- Knowledge graph edges are serialized to a local JSON file (`data/fallback_queue.json`)
- The pipeline continues; you can replay edges to Neo4j later
- This prevents pipeline crashes if Neo4j is temporarily offline

---

### Step 3: LLM Provider (Groq)

Groq provides fast, affordable LLM inference via their proprietary LPU hardware. The pipeline uses **Llama 3.3 70B**.

#### 3.1 Create Groq API Account

1. Go to [console.groq.com](https://console.groq.com) and sign up
2. Navigate to **API Keys**
3. Click **"Create API Key"**
4. Copy the key → `GROQ_API_KEY`

Example value:
```
GROQ_API_KEY=gsk_abcdef123456789ghijklmnop
```

#### 3.2 Available Models

By default, the pipeline uses:
- **Primary:** `llama-3.3-70b-versatile`
- **Fallback 1:** `llama-3.1-70b-versatile`
- **Fallback 2:** `mixtral-8x7b-32768`

To change, edit [config/settings.py](config/settings.py):
```python
LLM_MODEL = "llama-3.3-70b-versatile"  # Change this line
LLM_FALLBACK_MODELS = ["llama-3.1-70b-versatile", "mixtral-8x7b-32768"]
```

#### 3.3 Groq Pricing & Rate Limits

- **Free Tier:** 5,000 requests/hour per IP (sufficient for most runs)
- **Pricing:** ~$0.05 per 1M tokens for inference
- A full pipeline run (~100 papers, 1000 codes) costs ~$5–15 in API fees

---

### Step 4: HuggingFace & Embeddings

The pipeline uses **SPECTER2**, a citation-trained embedding model from AllenAI. You can run it locally or via HuggingFace Inference API.

#### 4.1 Local SPECTER2 (Recommended for Reproducibility)

By default, the pipeline downloads and runs SPECTER2 locally:

```python
# config/settings.py
SPECTER2_USE_LOCAL = True  # Downloads model on first run; ~2GB disk
```

**Pros:** Reproducible, fast, no API costs
**Cons:** Requires GPU or will be slow (~5 sec/embedding)

#### 4.2 HuggingFace Inference API (For Efficiency)

To use HuggingFace's hosted inference:

1. Go to [huggingface.co](https://huggingface.co) and sign up
2. Create an account and agree to SPECTER2 license: [allenai/specter2](https://huggingface.co/allenai/specter2)
3. Go to **Settings → Access Tokens**
4. Create a token (read-only is fine)
5. Add to `.env`:
   ```
   HUGGINGFACE_TOKEN=hf_abc123...
   ```

6. In [config/settings.py](config/settings.py), set:
   ```python
   SPECTER2_USE_LOCAL = False  # Use HuggingFace Inference API
   ```

**Cost:** ~$0.02 per 1000 embeddings (negligible)

---

### Step 5: Unpaywall API

Unpaywall provides free access to full-text academic papers (open access versions). The pipeline uses it to download PDFs.

#### 5.1 Register Email

No account signup needed—just provide your email:

```
UNPAYWALL_EMAIL=your.email@example.com
```

The pipeline will use this email in HTTP headers to identify requests to the Unpaywall API.

---

## Installation

### Step 1: Clone the Repository

```bash
git clone https://github.com/YourOrg/CGT_multi_agent_framework.git
cd CGT_multi_agent_framework
```

### Step 2: Create Python Virtual Environment

```bash
# Create venv
python -m venv venv

# Activate venv
# On Windows:
venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate
```

### Step 3: Install Dependencies

```bash
# Upgrade pip
python -m pip install --upgrade pip

# Install all requirements
pip install -r requirements.txt

# Optional: Install spaCy language model (used for NLP preprocessing)
python -m spacy download en_core_web_sm
```

**Installation time:** ~5–10 minutes (downloads ~2GB of models)

### Step 4: Verify Installation

```bash
python -c "import langgraph; import supabase; import neo4j; import torch; print('✓ All dependencies installed')"
```

---

## Configuration

### Step 1: Create `.env` File

Copy the template and fill in your credentials:

```bash
cp .env.example .env
```

### Step 2: Edit `.env`

Open `.env` in your editor and fill in all variables:

```env
# ──────────────────────────────────────────
# Supabase (PostgreSQL + Vector Store)
# ──────────────────────────────────────────
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_ANON_KEY=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
SUPABASE_SERVICE_ROLE_KEY=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...

# ──────────────────────────────────────────
# Neo4j (Knowledge Graph Database)
# ──────────────────────────────────────────
NEO4J_URI=bolt+s://your-instance.neo4j.io:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=your_secure_password_here

# ──────────────────────────────────────────
# Groq API (LLM Provider)
# ──────────────────────────────────────────
GROQ_API_KEY=gsk_your_api_key_here

# ──────────────────────────────────────────
# HuggingFace (Optional: for Inference API)
# ──────────────────────────────────────────
HUGGINGFACE_TOKEN=hf_your_token_here

# ──────────────────────────────────────────
# Unpaywall (Free paper full-text access)
# ──────────────────────────────────────────
UNPAYWALL_EMAIL=your.email@example.com
```

### Step 3: Verify Configuration

```bash
python -c "
import os
from dotenv import load_dotenv

load_dotenv()
required = ['SUPABASE_URL', 'SUPABASE_SERVICE_ROLE_KEY', 'NEO4J_URI', 'NEO4J_PASSWORD', 'GROQ_API_KEY', 'UNPAYWALL_EMAIL']
missing = [k for k in required if not os.getenv(k)]
if missing:
    print(f'❌ Missing: {missing}')
else:
    print('✓ All required env vars configured')
"
```

### Step 4: Optional Configuration Tuning

Edit [config/settings.py](config/settings.py) to customize:

```python
# Ingestion
MAX_PAPERS_PER_QUERY = 40              # Fetch max 40 papers per query
CHUNK_SIZE_TOKENS = 400                # Paper chunks: ~400 tokens each
CHUNK_OVERLAP_TOKENS = 80              # Overlap between chunks

# LLM
LLM_MODEL = "llama-3.3-70b-versatile"  # Primary model
LLM_TEMPERATURE_CODING = 0.3           # Lower = more consistent codes
LLM_MAX_TOKENS = 512                   # Max tokens per code generation

# Coding Thresholds
CODING_CONFIDENCE_HIGH = 0.7           # Auto-accept if confidence >= 70%
CODING_CONFIDENCE_MEDIUM_LOW = 0.4     # Self-consistency check if 40–70%
CODING_CONFIDENCE_REJECT = 0.4         # Flag for human review if < 40%

# Clustering
UMAP_N_NEIGHBORS = 10
UMAP_MIN_DIST = 0.1
HDBSCAN_MIN_CLUSTER_SIZE_FRACTION = 0.04

# Knowledge Graph
KG_EDGE_CROSS_SIMILARITY_THRESHOLD = 0.35  # Min similarity for KG edges
```

---

## Running the Pipeline

### Full Pipeline Execution

Run the complete qualitative analysis pipeline:

```bash
# Basic usage: provide query and tag interactively
python main.py

# Or pass arguments directly
python main.py --query "machine learning ethics" --tag "ml_ethics_run_1"

# Advanced options:
python main.py \
  --query "machine learning ethics" \
  --tag "ml_ethics_run_1" \
  --max-papers 50 \
  --auto-accept \
  --skip-baselines
```

**Arguments:**

| Argument | Default | Description |
|----------|---------|-------------|
| `--query` | _(prompt)_ | Research query string |
| `--tag` | _(prompt)_ | Short alphanumeric run label (1–30 chars) |
| `--max-papers` | 40 | Maximum papers to fetch from Semantic Scholar |
| `--auto-accept` | False | Skip manual human review checkpoints |
| `--skip-baselines` | False | Skip evaluation baseline comparisons |
| `--resume <run_id>` | None | Resume previous run from checkpoint |

**Example: Full run with 100 papers, auto-accept mode**

```bash
python main.py \
  --query "computational grounded theory" \
  --tag "cgt_full_run" \
  --max-papers 100 \
  --auto-accept
```

### Running Specific Sections

To test or re-run individual pipeline phases, use the test/audit scripts:

#### Phase 0: Verify Configuration
```bash
python tests/audit_phase0.py
```
✓ Validates all API keys and database connections

#### Phase 1: Ingestion Only
```bash
python tests/audit_phase1.py
```
- Fetches papers, extracts full-text
- Outputs: `outputs/audit_*/corpus/`

#### Phase 2: Ingest + Salience Filtering
```bash
python tests/audit_phase2.py
```
- Filters papers by methodological relevance
- Outputs: `outputs/audit_*/corpus/salience_scores.json`

#### Phase 3: Ingest + Sensing
```bash
python tests/audit_phase3.py
```
- Validates corpus integrity and quality
- Outputs: Quality metrics and warnings

#### Phase 4: Full Coding (BERTopic)
```bash
python tests/audit_phase4.py
```
- Generates initial codes via LLM + topic modeling
- Outputs: `outputs/audit_*/coding/`

#### Phase 5: Groundedness Verification
```bash
python tests/audit_phase5.py
```
- Verifies codes are grounded in source text
- Outputs: `outputs/audit_*/groundedness/`

#### Phase 6: Clustering
```bash
python tests/audit_phase6.py
```
- Clusters codes into categories
- Outputs: `outputs/audit_*/clustering/`

#### Phase 7: Knowledge Graph
```bash
python tests/audit_phase7.py
```
- Builds Neo4j knowledge graph
- Outputs: KG stats and Neo4j records

#### Phase 8: Evaluation
```bash
python tests/audit_phase8.py
```
- Compares vs. baselines (TF-IDF, single-agent, embeddings)
- Outputs: `outputs/audit_*/evaluation/`

**Interactive Testing**

For real-time debugging:

```bash
# Start Python interactive shell
python

# Then:
from tests.audit_phase1 import *
# Run manual tests and inspect state
```

---

### Resume Interrupted Runs

If a pipeline run is interrupted, you can resume from the last checkpoint:

```bash
# List recent run IDs
ls outputs/

# Resume specific run (e.g., cgt_run_1_20260619_120000)
python main.py --resume "cgt_run_1_20260619_120000"
```

**How Resume Works:**

1. LangGraph saves checkpoint after each agent completes
2. `--resume` loads the last checkpoint from memory
3. Pipeline continues from the next node (no re-work)
4. Supabase status updated from `error` → `running`
5. Outputs append to existing run directory

**Example Resume Session:**

```bash
# First attempt interrupted at "groundedness_v2" node
python main.py --query "test" --tag "test_run"
# (interrupted due to network error)

# Resume from groundedness_v2 node
python main.py --resume "test_run_20260619_120000"
# (continues from groundedness → clustering → KG → eval → export)
```

---

## Output Structure

Each run generates a comprehensive output directory:

```
outputs/
├── cgt_run_1_20260619_120000/          # Run ID (tag_timestamp)
│   ├── corpus/
│   │   ├── papers.json                 # Metadata for all papers
│   │   ├── chunks.json                 # Text passages and embeddings
│   │   ├── salience_scores.json        # Relevance scores per chunk
│   │   └── sensing_report.json         # Quality metrics and warnings
│   │
│   ├── coding/
│   │   ├── codes.json                  # All codes with confidence, LLM reasoning
│   │   ├── code_quotes.json            # Source passages for each code
│   │   └── bertopic_topics.json        # BERTopic topic clusters
│   │
│   ├── groundedness/
│   │   ├── verified_codes.json         # Codes that passed NLI check
│   │   ├── groundedness_report.json    # Pass rates, failure reasons
│   │   └── nli_scores.json             # Entailment scores per code
│   │
│   ├── clustering/
│   │   ├── clusters.json               # Hierarchical category structure
│   │   ├── cluster_members.json        # Code→category assignments
│   │   ├── cluster_visualizations/     # UMAP scatter plots, dendrograms
│   │   └── memos.json                  # Category descriptions (from GMM)
│   │
│   ├── knowledge_graph/
│   │   ├── kg_nodes.json               # Nodes: codes, categories, papers
│   │   ├── kg_edges.json               # Relationships and metadata
│   │   ├── neo4j_stats.json            # Graph stats (node count, edge count)
│   │   └── kg_fallback_queue.json      # (If Neo4j offline) edges queued locally
│   │
│   ├── evaluation/
│   │   ├── baseline_tfidf.json         # TF-IDF baseline comparison
│   │   ├── baseline_embeddings.json    # Embedding similarity baseline
│   │   ├── baseline_single_agent.json  # Single-agent baseline (no clustering)
│   │   └── metrics.json                # Evaluation metrics (precision, recall, etc.)
│   │
│   ├── isr_appendix/
│   │   ├── ISR_Appendix.md             # Markdown report (ISR format)
│   │   ├── ISR_Appendix.pdf            # PDF version (if pandoc installed)
│   │   ├── appendix_tables.json        # Audit tables (codes, categories, papers)
│   │   └── appendix_figures/           # Visualizations
│   │
│   ├── logs/
│   │   ├── pipeline.log                # Full execution logs
│   │   ├── error_state.json            # (If error) full state snapshot
│   │   └── checkpoints/                # LangGraph checkpoints (internal)
│   │
│   └── metadata.json                   # Run summary (start time, query, settings)
```

**Key Output Files:**

| File | Contents |
|------|----------|
| `corpus/papers.json` | Paper metadata (title, authors, DOI, PDF URL) |
| `corpus/chunks.json` | Text passages (passage, embeddings, paper_id) |
| `coding/codes.json` | Generated codes (text, confidence, reasoning) |
| `clustering/clusters.json` | Categories with member codes and descriptions |
| `knowledge_graph/kg_edges.json` | Knowledge graph relationships |
| `isr_appendix/ISR_Appendix.md` | Publication-ready ISR report |
| `evaluation/metrics.json` | Baseline comparison metrics |

---

## Advanced Usage

### Custom Query Expansion

To expand your research query:

```python
from agents.query_expansion_agent import query_expansion_agent
from graph.state import PipelineState

state = PipelineState({
    "query": "machine learning ethics",
    "run_id": "test_run"
})

result = query_expansion_agent(state)
print(result["query_expansions"])
# Output: ["AI fairness", "algorithmic bias", "responsible AI", ...]
```

### Standalone Embedding Generation

Generate embeddings for custom texts:

```python
from models.embeddings import get_embeddings_batch

texts = [
    "This paper discusses algorithmic bias in machine learning systems.",
    "We propose a fairness-aware classification algorithm."
]

embeddings = get_embeddings_batch(texts)
print(embeddings)  # List of 768-dim vectors
```

### Neo4j Query on Knowledge Graph

After running the pipeline, query your knowledge graph:

```bash
# Via Neo4j Browser
# Connect to: bolt+s://your-instance.neo4j.io:7687
# Username: neo4j
# Password: your_password

# Example Cypher queries:

# Find all codes related to "fairness"
MATCH (code:Code)
WHERE code.text CONTAINS "fairness"
RETURN code.text, code.confidence

# Find categories and their member codes
MATCH (category:Category)-[:CONTAINS]->(code:Code)
RETURN category.name, COUNT(code) as code_count

# Get code co-occurrence in papers
MATCH (code1:Code)-[:APPEARS_IN]->(paper:Paper)
      <-[:APPEARS_IN]-(code2:Code)
WHERE code1.id < code2.id
RETURN code1.text, code2.text, COUNT(paper) as shared_papers
ORDER BY shared_papers DESC
LIMIT 10
```

### Adjusting LLM Parameters

To make coding more or less conservative:

```python
# config/settings.py

# More conservative (fewer, higher-confidence codes):
LLM_TEMPERATURE_CODING = 0.1
CODING_CONFIDENCE_HIGH = 0.8

# More exploratory (more codes, accept lower confidence):
LLM_TEMPERATURE_CODING = 0.7
CODING_CONFIDENCE_HIGH = 0.5
```

### Parallel Baseline Runs

Run multiple queries in sequence:

```bash
# Run 1
python main.py --query "machine learning ethics" --tag "ethics" --auto-accept

# Run 2 (starts after Run 1 completes)
python main.py --query "privacy-preserving ML" --tag "privacy" --auto-accept

# Run 3
python main.py --query "explainable AI" --tag "xai" --auto-accept
```

---

## Troubleshooting

### "Missing SUPABASE_URL" Error

**Problem:** `SUPABASE_URL environment variable is missing.`

**Solution:**
1. Check `.env` file exists and is in project root
2. Verify `SUPABASE_URL=...` is filled in (not blank)
3. Reload `.env`: `python -c "from dotenv import load_dotenv; load_dotenv(); import os; print(os.getenv('SUPABASE_URL'))"`

### "Neo4j connection refused"

**Problem:** Pipeline runs but Neo4j edges aren't recorded.

**Solution:**
- This is expected behavior! The pipeline has a **fallback mode**:
  - Edges are saved to `data/fallback_queue.json` locally
  - Neo4j becomes optional (not blocking)
  - You can manually sync edges to Neo4j later:
    ```bash
    python utils/neo4j_fallback_replay.py data/fallback_queue.json
    ```

Alternatively, check Neo4j AuraDB is online:
```bash
python -c "from db.neo4j_client import Neo4jClient; c = Neo4jClient(); print('Connected' if c.connect() else 'Offline')"
```

### Groq Rate Limit: "429 Too Many Requests"

**Problem:** Pipeline fails with `rate_limit_exceeded`.

**Solution:**
1. The pipeline has automatic retry with exponential backoff—wait and resume:
   ```bash
   python main.py --resume "your_run_id"
   ```
2. Groq Free tier: 5,000 req/hour. Reduce `--max-papers` or wait 1 hour.
3. Upgrade to Groq Pro for higher limits.

### GPU Out of Memory (SPECTER2)

**Problem:** CUDA OOM error when using local SPECTER2.

**Solution:**
Option A: Reduce batch size in [config/settings.py](config/settings.py):
```python
EMBEDDING_BATCH_SIZE = 8  # Default 16; reduce for smaller GPU
```

Option B: Use HuggingFace Inference API (no GPU needed locally):
```python
# config/settings.py
SPECTER2_USE_LOCAL = False
# Add HUGGINGFACE_TOKEN to .env
```

### "No papers found" Error

**Problem:** Query expansion returns 0 papers.

**Solution:**
1. Try a broader query: `"machine learning"` instead of `"novel unsupervised foobar"`
2. Increase `--max-papers` to 100 or higher
3. Check Semantic Scholar is online: `curl https://api.semanticscholar.org/graph/v1/paper/search?query=test&limit=1`

### "No verified codes after groundedness check"

**Problem:** All codes are filtered out during groundedness verification.

**Solution:**
1. This usually means codes aren't well-quoted in papers.
2. Reduce NLI threshold in [config/settings.py](config/settings.py):
   ```python
   GROUNDEDNESS_ENTAILMENT_THRESHOLD = 0.50  # Default 0.65; be more lenient
   ```
3. Alternatively, inspect `outputs/<run_id>/groundedness/groundedness_report.json` to see which codes failed and why.

### Knowledge Graph Empty (Neo4j Fallback)

**Problem:** Neo4j has no data, but `kg_fallback_queue.json` exists.

**Solution:**
Replay the fallback queue:
```bash
python -c "
from db.neo4j_client import Neo4jClient
import json

client = Neo4jClient()
if not client.connect():
    print('Neo4j still offline')
    exit(1)

with open('data/fallback_queue.json') as f:
    edges = json.load(f)

for edge in edges:
    client.create_relationship(
        edge['source_id'], 
        edge['source_label'], 
        edge['target_id'], 
        edge['target_label'],
        edge['relationship_type'],
        edge.get('confidence', 0.5)
    )

print(f'Replayed {len(edges)} edges to Neo4j')
"
```

### "Chunk size too large" Error

**Problem:** PDF extraction fails due to corrupt/scanned PDFs.

**Solution:**
This is handled gracefully—papers that fail are logged and skipped. The pipeline continues with remaining papers. Check logs:
```bash
tail -100 outputs/<run_id>/logs/pipeline.log | grep -i "error\|warn"
```

---

## Performance

### Execution Time

| Phase | Time (100 papers) | Notes |
|-------|-------------------|-------|
| Query Expansion | 1–2 min | LLM query expansion |
| Ingestion | 10–30 min | PDF download & extraction (network I/O) |
| Salience Filtering | 5–10 min | Embedding + TF-IDF scoring |
| Sensing | 2–5 min | Quality validation |
| BERTopic Coding | 20–40 min | LLM code generation (batch processing) |
| Groundedness | 10–20 min | NLI verification |
| Clustering | 5–10 min | UMAP + HDBSCAN |
| Knowledge Graph | 5–15 min | Neo4j writes (or fallback queue) |
| Evaluation | 5–10 min | Baseline comparisons |
| **Total** | **~70–150 min** | 1–2.5 hours end-to-end |



---

**Author:** Shreya Shah  
