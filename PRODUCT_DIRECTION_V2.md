# PRODUCT_DIRECTION_V2.md — Two buildable candidates under real constraints

> **Status, 2026-12-22: background only.** Candidate A, **Evidence Atlas**, was chosen. This file explains why. For anything newer, follow `EVIDENCE_ATLAS_SPEC.md` and `architecture_log/`. What has changed since:
> - **Retrieval tools (section 3.4) are candidates, not decisions.** We test them first. See `architecture_log/sections/S00-foundation.md`.
> - **OpenAlex now needs a key**, and also offers search by meaning.
> - **Relationship types** are no longer a fixed list of 8. Researchers can add their own.
> - **The fields and "what to decide" in section 8** are now tracked as OPEN-02 and OPEN-03 in the decision log.
> - **The build order in section 7** is replaced by the order in `architecture_log/SECTIONS.md`.
> - `PRODUCT_DIRECTION.md`, mentioned below, stays in the old repository.

**Written:** 2026-12-21 · **Supersedes:** `PRODUCT_DIRECTION.md` and the deleted unconstrained draft
**Companion:** `UNDERSTANDING.md` (what exists today)

**Actual constraints, as stated:**
- **No GPU.** CPU-only laptop. Google Colab free GPU available for *offline batch work only* — not as a server.
- **No self-hosted models.** Free API providers only (Google AI Studio / Gemini, Groq, OpenRouter free models).
- **Paid = deployment upgrade only.** Eventually a Render paid plan: more CPU/RAM, still no GPU.
- **GitHub first, deployed second.** The repo is the primary artifact.
- **Showcase:** retrieval quality + knowledge graphs. Proof that this is not a basic RAG system.
- **Base already exists:** OpenAlex + DOAJ ingest, chunking, embeddings, NLI, Neo4j.

---

## 1. Can the previous two candidates be built? No. Here's exactly what breaks.

You were right to ask. Both died on the same two facts: **no GPU**, and **free-tier LLM call budgets are far smaller than I assumed**.

### 1.1 The LLM budget is the real ceiling

I checked Google's free tier rather than recalling it, and the numbers are worse than the folklore. Google's own rate-limit page only exposes a few free-tier rows publicly; third-party readings from October–November 2026 report **5 RPM / 20 requests per day for Gemini 3.8 Flash**, with ~500 RPD for Flash-Lite models. Older guides still cite 1,500 RPD, which at least one source says Google does not confirm. Limits are **per project, not per key**, and the authoritative per-model numbers are only visible in AI Studio after login. ([Gemini rate limits](https://ai.google.dev/gemini-api/docs/rate-limits), [Nov 2026 reading](https://infro.io/blog/gemini-api-rate-limits-and-free-tier-by-model-read-26-nov-2026), [free-tier analysis](https://www.aifreeapi.com/en/posts/gemini-api-rate-limits-per-tier))

**Plan pessimistically: a few hundred LLM calls per day across all free providers combined.**

### 1.2 What that kills

| Previous plan element | Why it dies |
|---|---|
| Claim extraction over 10–50k papers | 10–50k LLM calls. At a few hundred/day that is **weeks of babysitting rate limits**, not a build. |
| 7-agent Living Review | Hundreds of calls *per run*. One run per day, maybe. Evaluation needs hundreds of runs. Dead. |
| AstaBench leaderboard entry | 2,400 problems × an agentic loop each. Not remotely affordable. |
| ColBERT late-interaction at scale | Multi-vector indexes are 10–100× the memory of single-vector. Millions of chunks won't fit in 512 MB–2 GB, and indexing wants a GPU. |
| SPLADE indexing | Needs a GPU to be practical at corpus scale. |
| Self-hosted Qwen/Llama for bulk extraction | No GPU. Not possible at all. |
| Millions of chunks in a standing index | Exceeds Supabase free (500 MB) and any Render disk you'd pay for. |

### 1.3 What survives, and is genuinely strong

Here is the thing worth internalising: **almost all of the retrieval sophistication is CPU-cheap. It was never the GPU-hungry part.**

| Component | CPU cost | Verdict |
|---|---|---|
| BM25 / lexical | Postgres `tsvector` — essentially free | ✅ Ship it |
| Dense embedding | ONNX int8 `bge-small-en-v1.5` (384-d, ~33 MB) — 20–40 chunks/sec | ✅ Ship it |
| RRF fusion | Pure arithmetic | ✅ Ship it |
| Cross-encoder reranking | ONNX int8 `ms-marco-MiniLM-L-6-v2` (~23 MB) — 100–200 pairs/sec | ✅ **Ship it.** Reranking top-50 takes under a second. |
| NLI entailment | ONNX int8 small NLI model (~70 MB) | ✅ Ship it |
| Graph algorithms | networkx / Neo4j on a few thousand nodes | ✅ Ship it |
| Chunking strategies | Pure preprocessing | ✅ Ship it |
| HyDE / decomposition | 1–3 LLM calls per query | ⚠️ Ration it |
| Per-document LLM extraction | 1 call per document | ❌ Only on tiny corpora |

**Total model footprint: ~130 MB on disk, ~300–350 MB RSS with `onnxruntime`.** That fits a Render Starter instance with room to spare.

### 1.4 The design rule that follows

> **The LLM must be a garnish, not the engine.**
>
> All retrieval, reranking, verification and graph querying runs **locally on CPU, deterministically, with zero API calls**. LLM calls are rationed to a one-time corpus build (~20–40) and are **optional at query time**.

This is not a compromise. It is a *better* architecture and a much better interview answer: *"the retrieval and verification layer is entirely local and deterministic — the LLM is optional, and I can show you the system working with it switched off."* Most RAG projects collapse without their LLM. Yours shouldn't.

It also vindicates something already in your codebase: **cluster-first batching**, which cut v1's 104 calls to ~12. That instinct was right and becomes the core economic mechanism.

---

## 2. The product gap, answered directly

You asked what gap is left, product-wise rather than research-wise. Here it is.

**The market splits into two camps, and both miss the same thing:**

- **Broad and shallow** — Elicit, Consensus, Undermind, scite, Semantic Scholar. They cover all of science and answer thinly. scite is the closest to verification, and its published label accuracy is **59% contrasting / 64% supporting** against 97% for the trivial `mentioning` class. Coverage is ~26M full texts against ~80M papers.
- **Narrow and opaque** — NotebookLM (free, genuinely good, and your real competitor), SciSpace chat-with-PDF, ChatGPT with uploads. They work on *your* documents but are black boxes: no retrieval transparency, no structure you can query, no verification, no way to know what was missed.

**Nothing does narrow *and* rigorous.** Nothing takes a bounded corpus — the 50–300 documents a researcher actually cares about — and produces a **queryable, verifiable, graph-structured representation** of what's in it, including where it disagrees with itself.

And here's why that gap is the right one for you: **a knowledge graph is most valuable precisely when a corpus is too big to hold in your head but small enough that you'd otherwise read all of it.** That's 50–300 documents. Which is *exactly* the scale your constraints permit. The constraint and the opportunity point the same way.

Both candidates below attack that gap.

---

## 3. Candidate A — **EVIDENCE ATLAS**
### *A research question in. A verifiable tension map of its literature out.*

**One line:** *"Not a chatbot over papers. A queryable map of what a literature says, what it disagrees about, and what rests on weak ground."*

### 3.1 The pain

A researcher entering a new area must read 100–300 papers to learn: what's established, what's contested, what everyone cites but nobody tested, and where the open gaps are. That takes months, and the output lives in their head. Literature reviews are stale on arrival, and nothing tells you **where a field disagrees with itself**.

### 3.2 What it does

1. **Question → corpus.** Query expansion (1 LLM call, already built) → OpenAlex + DOAJ → SPECTER2/BGE relevance filter → **100–300 papers**, with a human confirmation step (HI-1, already built).
2. **Corpus → structured chunks.** PDF parse, **IMRaD section recovery**, chunking strategy applied per the benchmark (§3.4).
3. **Chunks → claims.** Cluster-first: embed, cluster, then **one LLM call per cluster** rather than per chunk. ~15–25 calls for the whole corpus.
4. **Claims → verified claims.** Local ONNX NLI. **Zero API calls.** Three levels: semantic support, entailment, and — the differentiator — **actively retrieved refutation**.
5. **Verified claims → graph.** Neo4j with a closed epistemic taxonomy: `SUPPORTS`, `REFUTES`, `QUALIFIES`, `REPLICATES`, `FAILS_TO_REPLICATE`, `SUPERSEDES`, `MEASURES_DIFFERENTLY`, `DEPENDS_ON`. Each edge carries both evidence passages and *the method by which it was inferred*.
6. **Graph → answers.** Community detection for field structure, centrality for load-bearing claims, **path queries for inferential chains**, temporal subgraphs for how support shifted.

### 3.3 Product surfaces

- **Tension map** — the corpus as a graph, with contested regions highlighted. The thing people screenshot.
- **Claim check** — paste a claim, get its standing in *this* corpus, with support and refutation side by side
- **Fragile claims** — high in-corpus citation count, weak evidence base
- **Dependency chains** — follow `DEPENDS_ON`: which conclusions rest on a claim that has since been contested
- **Audit my draft** — paste your related-work section, get per-claim standing before a reviewer finds the problem
- **Retrieval inspector** — *show your work*: for any answer, every retrieval stage, every candidate, every score. This is the anti-NotebookLM feature and it costs nothing to build.

### 3.4 The retrieval stack — all CPU

| Stage | Technique | Cost |
|---|---|---|
| Lexical | Postgres `tsvector` BM25 | free |
| Dense | ONNX int8 `bge-small-en-v1.5`; SPECTER2 as a measured comparator | ~33 MB, 20–40 chunks/s |
| Fusion | Reciprocal Rank Fusion | free |
| Rerank | ONNX int8 `ms-marco-MiniLM-L-6-v2` cross-encoder, top-50 → top-8 | ~23 MB, <1 s |
| **⭐ Asymmetric retrieval** | A support leg **and** an independent refutation leg: negated-claim embedding + the divergent similarity band already in `groundedness_agent_v2.py` | 1 LLM call per claim batch |
| Query transform | HyDE, decomposition, step-back | 1–2 calls, cacheable |
| Reconstruction | Parent-document expansion; **IMRaD provenance weighting** — evidence from Results outranks evidence from Related Work | free |
| Graph-aware | Expansion along OpenAlex `referenced_works` / `cited_by`; citation-context sentences as a retrieval signal | free |
| **Chunking** | Benchmarked: fixed / semantic / **late chunking** / **contextual retrieval** / proposition | free |

**Ablations you can't ship but should report.** Run **ColBERT and SPLADE in Colab** against the same eval set, publish the numbers, and document *why you didn't ship them* (memory, no GPU at serve time). Evaluating a technique and rejecting it with evidence is a stronger signal than shipping it uncritically — and it costs one afternoon of free GPU.

### 3.5 The harness

- **SciFact / SciFact-Open subset** for claim verification — public, standard, cheap to run (NLI is local)
- **Retrieval ablations**: each stage on/off, measured on nDCG@10 and Recall@20
- **Chunking comparison** on the downstream verification task, not on a proxy
- **The number that matters:** refutation-detection accuracy versus **scite's published 59%**. One citable comparison beats a dozen self-defined metrics.
- Fixes the P0 baseline defects in `UNDERSTANDING.md` §13 along the way, since those baselines become your retrieval ablations.

### 3.6 Feasibility — the actual arithmetic

| Resource | 200-paper corpus | Budget |
|---|---|---|
| Chunks | ~1,900 | — |
| Embedding time | ~60–90 s CPU, one-off | fine |
| Vector storage | 1,900 × 384 × 4 B = **2.9 MB** | Supabase free holds ~100 corpora |
| Graph size | ~2–5k nodes | Aura Free holds 200k |
| **LLM calls, corpus build** | 1 expansion + ~18 cluster labels + ~25 edge labels ≈ **45** | one sitting |
| **LLM calls, interactive query** | **0–2** | ✅ |
| Model footprint | ~130 MB disk / ~330 MB RSS | ✅ Render Starter |

**Verdict: comfortably buildable.** The binding resource is your attention during corpus builds, not compute.

---

## 4. Candidate B — **GROUNDED**
### *The CGT engine pointed at the data grounded theory was actually invented for.*

**One line:** *"Qualitative coding with receipts — for the researchers that AI tooling forgot."*

### 4.1 The product gap this exploits

Here's the connection I think you've been circling. Your project is called **Computer-Assisted Grounded Theory** — but grounded theory was never a method for reading academic papers. It was invented (Glaser & Strauss) for **interview transcripts, field notes, open-ended survey responses, focus groups**. The original pipeline applied a transcript-analysis method to abstracts. Point it at the data it was designed for and the whole thing clicks into place.

**And that audience is genuinely abandoned:**
- NVivo, ATLAS.ti, MAXQDA: **£500–1,500/year**, desktop-only, barely any AI, hostile UX
- Dovetail, Marvin, Condens, Looppanel: paid SaaS aimed at corporate UX teams, not academics
- Taguette, Delve: free/cheap but minimal
- **None of them verify anything.** They assist coding; they don't tell you whether a code is actually grounded in the data, and none does negative case analysis — which is a *required* step in the method they're selling.

PhD students, social scientists and UX researchers hand-code hundreds of transcripts. It takes weeks. The tools are expensive and dumb. That is a sharper, more neglected pain than literature review, where five funded companies already compete.

### 4.2 What it does

1. **Intake:** transcripts, open-ended survey responses, field notes, forum/review corpora (plain text, DOCX, VTT, CSV)
2. **Open coding:** cluster-first → candidate codes from KeyBERT grounded in the actual text → one LLM call per cluster to label and write the memo
3. **Grounding verification:** every code is checked by local NLI against the passages it claims to describe. **A code that isn't entailed by its own evidence gets flagged.** No commercial tool does this.
4. **⭐ Negative case analysis:** actively retrieve passages that *contradict* each code — the method's own requirement, automated for the first time
5. **Axial coding graph:** Neo4j — how codes relate, which co-occur, which conflict, which are peripheral
6. **Saturation tracking:** does code discovery plateau as transcripts are added? A real methodological question, answered empirically with an embedding-novelty curve
7. **Export:** codebook, coded extracts, graph, audit trail — in formats a thesis appendix or an NVivo import can use

### 4.3 Why the retrieval problem here is *harder*, not easier

This is the part that makes it a legitimate retrieval showcase rather than a CRUD app.

Academic text is formal, dense and lexically consistent. **Interview speech is none of those.** The same concept arrives as *"I felt out of my depth"*, *"I had no clue what I was doing"*, *"total imposter syndrome"*, *"everyone else seemed to get it"*. BM25 finds none of these from any of the others. And embedding models are trained predominantly on formal text, so dense retrieval degrades on colloquial speech too.

So: **lexical mismatch is severe, dense retrieval is weakened, and hybrid retrieval becomes genuinely necessary rather than fashionable.** You can *demonstrate* that with numbers — the same ablation that looks marginal on papers will show a large, honest gap here. "Hybrid retrieval improved recall by 4% on academic abstracts and 31% on interview transcripts, and here's why" is a far better story than a generic benchmark.

Add to that: turn-level and speaker-aware chunking, coreference across conversational turns, and context reconstruction (a quote means nothing without the question that prompted it). All CPU-cheap, all substantive.

### 4.4 Feasibility

| Resource | 40 transcripts (~400k words) | Budget |
|---|---|---|
| Chunks | ~1,600 | — |
| Embedding | ~60 s CPU | fine |
| Storage | ~2.5 MB | trivial |
| **LLM calls, full coding pass** | ~20 cluster labels + ~30 axial edges ≈ **50** | one sitting |
| Query-time calls | **0** | ✅ |

**Demo data is free and abundant:** public forum corpora, open-ended survey datasets, podcast/parliamentary transcripts, product reviews. No cold-start problem.

**Code reuse: the highest of any option (~70%).** This is what the existing pipeline was built to do — the pivot is the input format and the framing, not the engine.

---

## 5. Side by side

| | **A — Evidence Atlas** | **B — Grounded** |
|---|---|---|
| Input | A research question → OpenAlex corpus | The user's own qualitative data |
| Pain | Literature review takes months | Qualitative coding takes weeks and the tools cost £500–1,500/yr |
| Competition | **Crowded** — Elicit, Consensus, Undermind, scite, NotebookLM | **Thin** — expensive legacy desktop tools, no AI, no verification |
| Retrieval challenge | Strong, but academic text is the easy case | **Harder and more demonstrable** — severe lexical mismatch |
| Knowledge graph | Claim/tension map — central | Axial coding structure — central |
| Measurable baseline | **Yes — scite's 59%**, plus SciFact | Weaker; needs hand-labelled inter-rater agreement |
| Legibility to an AI recruiter | **Immediate** — "retrieval over scientific literature" | Needs one sentence of framing |
| Real users reachable | Harder — competing with funded products | **Easier** — an underserved audience with no free alternative |
| Code reuse | ~55% | **~70%** |
| Demo without user data | ✅ Works from a query | Needs a corpus (public data solves it) |
| LLM calls per build | ~45 | ~50 |

---

## 6. Recommendation

**Build Candidate A, and borrow B's sharpest idea.**

Reasoning, in order of weight:

1. **A matches your stated showcase exactly.** You said retrieval quality and knowledge graphs are the point. A is about retrieval over scientific literature and needs no translation for the person reading your CV. B needs a sentence of framing before its retrieval depth is visible.
2. **A has a citable baseline.** scite's published 59% contrasting-citation accuracy gives you a number to beat with a public referent. B's quality bar is inter-rater agreement against your own labels — real, but self-defined, and self-defined metrics are always discounted.
3. **A reuses the ingest half you've already debugged.** OpenAlex, DOAJ, relevance filtering, HI-1 — all working. B needs a new intake layer for transcript formats.
4. **The honest counter-argument, stated plainly:** B is the better *product*. The market is thinner, the pain is sharper, the audience is genuinely abandoned, and it reuses more code. If the goal were users rather than demonstration, I'd say B without hesitating. It isn't — but if you ever want this to have actual users, B is the pivot.

**Borrow this from B:** run the chunking and hybrid-retrieval ablations on **both** academic text and a public conversational corpus. The contrast — small gains on formal text, large gains on colloquial text — is a genuinely interesting empirical finding, it costs one extra dataset, and it demonstrates that you understand *why* retrieval techniques work rather than just that they do.

### The one-sentence version to put on a CV

> *Built a retrieval system that maps where a scientific literature disagrees with itself: hybrid lexical/dense retrieval with cross-encoder reranking and an asymmetric refutation-retrieval stage, verified by local NLI with zero API dependency, over a typed epistemic knowledge graph — evaluated on SciFact with published per-stage ablations.*

---

## 7. Build order

| Phase | Deliverable | Why here |
|---|---|---|
| **0** | ONNX int8 conversion of embedder, reranker and NLI; measured RSS, latency, quality delta | De-risks everything. If this fails the plan changes. Produces a resume bullet immediately. |
| **1** | Retrieval core behind one interface: BM25 + dense + RRF + rerank | Pure logic, no infra |
| **2** | **Eval harness**: SciFact subset + per-stage ablations + chunking comparison (both corpora) | **Before the UI.** Building the front end first means tuning blind. |
| **3** | Asymmetric refutation retrieval + calibrated NLI; benchmark vs scite's 59% | The differentiator, with its number |
| **4** | Claim extraction (cluster-first) + Neo4j graph with typed edges | The spine |
| **5** | FastAPI + SSE progress streaming; corpus build as a background job | Makes it real |
| **6** | Front end: tension map, claim check, **retrieval inspector** | The retrieval inspector is the anti-NotebookLM feature — cheap, and it shows the work |
| **7** | IMRaD provenance weighting | Distinctive, but only once the baseline is measurable so the gain can be quantified |
| **8** | Colab ablations (ColBERT, SPLADE) + public eval write-up | Turns "an app" into "an app with evidence" |

Phases 0–3 hold essentially all the defensible engineering value. 5–6 are what make it clickable. Resist inverting that order.

---

## 8. Three things to decide

1. **Field scope.** Biomedical gives the sharpest pain and all the citation-integrity statistics; IS/HCI gives you the domain knowledge to tell when the output is wrong. For a portfolio I'd take **IS/HCI** — being able to evaluate your own system's output matters more than headline pain, and your existing corpus is already there.
2. **Corpus persistence.** Build-on-demand per question (simpler, slower first query) or a pre-built standing corpus for one sub-field (instant demo, more storage)? **Pre-build one demo corpus** so the deployed site is instantly impressive, and allow on-demand builds behind it.
3. **Neo4j or Postgres.** Aura Free holds 200k nodes but pauses when idle — which will look broken on a portfolio link. Postgres adjacency plus a client-side force graph never sleeps and removes a service. If "Neo4j" needs to be on the CV, keep it behind the existing adapter interface and ship Postgres as the default.

---

## Sources

- [Gemini API rate limits (official)](https://ai.google.dev/gemini-api/docs/rate-limits) · [rate limits read Nov 2026](https://infro.io/blog/gemini-api-rate-limits-and-free-tier-by-model-read-26-nov-2026) · [per-tier analysis](https://www.aifreeapi.com/en/posts/gemini-api-rate-limits-per-tier) · [free-tier limits](https://www.memetik.ai/guides/gemini-api-free-tier-limits)
- [Render free tier](https://render.com/docs/free) · [cold starts](https://render.com/articles/do-render-apps-sleep-or-have-cold-starts)
- scite: [founding paper](https://direct.mit.edu/qss/article/2/3/882/102990/scite-A-smart-citation-index-that-displays-the) · [accuracy and coverage figures via CASRAI](https://casrai.org/guides/scite-ai) · [Assistant/MCP limitations](https://blog-sc.hku.hk/features-and-limitations-of-scite-assistant-and-scite-mcp/)
- Elicit evaluations: [vs traditional searching](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC12483133/) · [extraction vs human reviewers](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC12462964/)
- Citation integrity: [accuracy in clinical research](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC8712974/) · [continued citation of retracted papers](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC9520488/) · [SaneCite findings](https://sanecite.com/findings)
- Retrieval: [BM25 vs dense benchmark](https://arxiv.org/pdf/2604.01733) · [unifying dense and late interaction](https://arxiv.org/pdf/2610.27195) · [embedding model rankings](https://www.premai.io/blog/best-embedding-models-for-rag-2026-ranked-by-mteb-score-cost-and-self-hosting/)

*Free-tier figures from third-party sources were inconsistent and change frequently; verify Gemini's per-model limits in AI Studio for your own project before committing to an LLM budget. scite's accuracy figures date from a 2021 evaluation and should be re-verified before publication.*
