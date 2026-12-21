# PRODUCT_DIRECTION.md — Pivoting CGT_Agentic from research pipeline to product

**Written:** 2026-12-21 · **Companion to:** `UNDERSTANDING.md` (what exists today)
**Purpose:** Three candidate product directions, evaluated against a hard zero-cost deployment constraint and a specific set of skills to demonstrate. Ends with a recommendation and a reference architecture.

---

## 1. The brief, restated

Convert the existing CGT research pipeline into a **product researchers would actually use**, which:

- solves a real problem (not a demo of a technique)
- demonstrates: **embeddings**, **retrieval & reconstruction** (emphasised), **GenAI/LLMs**, **LLM alignment**, **knowledge graphs**, **chunking strategy**
- has a front end and is **deployed on a public URL**
- costs **£0/$0, permanently** — no trials, no credits that expire, no "free for 12 months"
- stands out on a resume

The zero-cost constraint is not a footnote. It is the **primary architectural driver**, and it eliminates the current design as-is. So I'll deal with it first, because it narrows the candidate space before we even discuss products.

---

## 2. The binding constraint: you cannot run the current stack for free

### 2.1 What the pipeline needs today

| Component | Resident memory (fp32, CPU) |
|---|---|
| PyTorch runtime (import alone) | ~250–350 MB |
| SPECTER2 base encoder | ~440 MB |
| DeBERTa-v3-base NLI cross-encoder | ~440 MB |
| MiniLM (chunking diversity) + KeyBERT's own MiniLM | ~180 MB |
| UMAP + HDBSCAN (numba/llvmlite) | ~200 MB install, high transient CPU |
| spaCy `en_core_web_sm` | ~50 MB |
| **Realistic peak RSS** | **1.4–2.1 GB** |

### 2.2 What free platforms actually give you

I checked these rather than trusting memory, because free tiers moved in 2026:

- **Render free web service** — Render's own docs list **512 MB RAM / 0.1 CPU**, though a July 2026 third-party review lists 256 MB; the numbers conflict, so verify on the pricing page before committing. Spins down after **15 minutes** without inbound traffic, cold start **~30–60 s**, 750 instance-hours/month, ephemeral filesystem. ([Render free docs](https://render.com/docs/free), [cold starts](https://render.com/articles/do-render-apps-sleep-or-have-cold-starts), [review](https://jwatte.com/blog/render-com-platform-review/))
- **Hugging Face Spaces** — docs still list CPU Basic at **2 vCPU / 16 GB free**, but the same docs now say *running* a Space on compute (Gradio/Docker) requires a paid plan, and multiple forum threads from mid-2026 report CPU-Basic quota errors on single-Space and brand-new accounts. **Treat free HF Spaces compute as unreliable** — do not build the architecture on it. ([Spaces overview](https://huggingface.co/docs/hub/en/spaces-overview), [pricing](https://huggingface.co/pricing), [quota reports](https://discuss.huggingface.co/t/cpu-basic-quota-limit-with-only-one-space/180646))
- **Google Cloud Run** — scale-to-zero, **2 M requests/month** free, plus a monthly vCPU-second and GiB-second allowance (Google's pages mostly show 240,000 vCPU-s / 450,000 GiB-s; some sources show 180,000 / 360,000 — verify for your billing mode). Idle non-minimum instances are not charged. You may configure **1–2 GB per instance** and still stay inside the allowance if traffic is bursty. ([Cloud Run pricing](https://cloud.google.com/run/pricing))
- **Cloudflare Workers AI** — **10,000 Neurons/day free**, includes BGE embedding models; a July 2026 changelog restricts *some* resource-intensive models to paid. Per-model Neuron rates need checking. ([pricing](https://developers.cloudflare.com/workers-ai/platform/pricing/), [changelog](https://developers.cloudflare.com/changelog/post/2026-07-28-models-require-workers-paid/))
- **Already in the stack and genuinely free:** Supabase (500 MB Postgres + pgvector), Neo4j AuraDB Free (200k nodes/400k rels, pauses when idle), Groq (free tier, rate-limited), GitHub Actions (free for public repos).

### 2.3 The three consequences

**(a) PyTorch has to go from the request path.** Torch's import footprint alone exceeds a Render free instance. The fix is **ONNX Runtime + int8 dynamic quantisation** via `optimum`: SPECTER2 drops from ~440 MB fp32 to **~110 MB int8**, a 6-layer MiniLM to **~23 MB**, and `onnxruntime` is ~50 MB against torch's ~800 MB on disk. Expect **2–4× faster CPU inference** and a peak RSS around **250–350 MB**. Quantisation costs ~1–2% on retrieval metrics — measurable, and worth measuring rather than assuming.

> This conversion is not a workaround to apologise for. It is one of the better engineering bullets the project can produce: *"cut the inference container from 2.1 GB to 180 MB and peak RSS from 1.6 GB to 310 MB via ONNX int8 quantisation, with a measured 1.4% nDCG@10 regression, enabling free-tier CPU deployment."* That sentence does more for a resume than any amount of pipeline.

**(b) UMAP + HDBSCAN must leave the request path.** numba/llvmlite is a heavy install and slow to warm. Clustering belongs in an **offline batch job** (GitHub Actions on a schedule), or should be replaced at query time by agglomerative clustering on normalised embeddings, which is pure numpy/scipy and fast at the scale involved.

**(c) Per-request compute must be bounded and cacheable.** Anything that runs a whole-corpus pipeline per query will not survive a 0.1-CPU instance with a 15-minute spin-down. **This single criterion is what separates the three candidates below more than anything else.**

---

## 3. What in the current codebase is an asset, and what is a liability

Being honest about this shapes which pivot is cheap and which is a rewrite.

**Genuine assets — keep and build on:**

| Asset | Why it matters commercially |
|---|---|
| **Contradiction retrieval (Level 3)** — retrieve topically-adjacent-but-divergent passages and test them for refutation | Nobody productises this. Every tool finds supporting evidence; almost none actively hunts counter-evidence. This is *the* differentiator. |
| **Epistemic status taxonomy** — `grounded / contested / isolated / speculative / contradicted` | A ready-made, honest product vocabulary. Far better than a true/false verdict. |
| **Verification separated from generation** — LLM generates, local NLI verifies | This *is* the LLM-alignment story, already architecturally correct |
| **OpenAlex ingest + inverted-index abstract reconstruction** | Solid, free, no API key, 250M+ works |
| **Cluster-first LLM batching** | Real cost-engineering: 104 calls → ~12 |
| **Provenance/audit logging** (`isr_genai_log`) | Rebrands cleanly as "show your work" / reproducibility |
| **Evaluation harness with baselines** | Rare and valuable — proves you measure rather than vibe |

**Liabilities — cut or move offline:**

| Liability | Disposition |
|---|---|
| BERTopic/UMAP/HDBSCAN in-request | Move offline, or replace with agglomerative |
| The CGT/qualitative-coding *framing* | Keep as internal method; never user-facing. "Open coding" means nothing to a user. |
| Whole-corpus-per-query execution model | Must become per-claim/per-query bounded work |
| CLI-blocking `input()` human loops | Become UI review surfaces |
| 43 open defects from `UNDERSTANDING.md` | Most become irrelevant if the relevant code leaves the request path; the P0 evaluation defects get fixed as part of the new eval harness |
| Neo4j as a hard dependency | Reconsider — it sleeps when idle and adds a service. Postgres adjacency + client-side force-graph covers 95% of the need. |

---

## 4. The three candidates

### Candidate A — **Evidence Audit**: paste claims, get receipts

> *"Paste a paragraph. Find out which of its claims the literature actually supports — and which it contradicts."*

**The user-facing product.** A text box. The user pastes a paragraph — their own draft's related-work section, a claim from a paper they're reviewing, or (the sharpest use case) **an AI-generated literature summary from ChatGPT/Gemini**. The system decomposes it into atomic claims and returns, per claim: a verdict, a confidence, the supporting passages, and — distinctively — **the passages that argue against it**, each linked to a real DOI.

**The pipeline, per claim:**

1. **Claim decomposition** — 1 batched LLM call: paragraph → atomic, independently-checkable claims. Vague/unverifiable claims are flagged as such rather than silently checked.
2. **Query construction** — claim → search queries. Includes **HyDE** (generate a hypothetical abstract that *would* contain this finding, embed that instead of the claim) because a claim and its evidence are asymmetric in form.
3. **Asymmetric dual retrieval** — the novel core:
   - *support leg*: retrieve passages semantically near the claim
   - *refutation leg*: generate the claim's **negation**, retrieve near that, **and** sweep the similarity band that the existing `search_in_sim_range` already implements — topically adjacent, semantically divergent
4. **Hybrid + rerank** — BM25 (OpenAlex full-text search) ∪ dense (pgvector/SPECTER2), fused by **Reciprocal Rank Fusion**, then a cross-encoder reranks top-50 → top-8.
5. **Context reconstruction** — a chunk is a fragment; entailment needs context. Parent-document retrieval expands each hit to its surrounding window, and **section-aware weighting** (below) tags where it came from.
6. **NLI verification** — local int8 ONNX cross-encoder scores (passage ⊨ claim) and (passage ⊨ ¬claim), producing S/E/C.
7. **Verdict + calibration** — composite → `Supported / Contested / Unsupported / Contradicted`, with a confidence calibrated against a hand-labelled set (not the model's self-reported number).

**The feature that makes researchers care — section-aware evidence weighting.** A claim "supported" by a sentence in someone's *Related Work* is not supported; it is a citation of a citation. Evidence from **Results** or **Methods** is primary; evidence from **Introduction** or **Related Work** is hearsay. Reconstructing IMRaD structure from the PDF and weighting evidence by provenance depth is a real methodological contribution, cheap to build on the existing `pdf_parser.py` heuristics, and something no mainstream tool exposes.

**Skills demonstrated:**

| Skill | How |
|---|---|
| Retrieval | Decomposition, HyDE, hybrid BM25+dense, RRF, cross-encoder reranking, **asymmetric support/refutation retrieval** — the deepest retrieval story of the three |
| Reconstruction | Abstract reconstruction from inverted index; parent-document context expansion; **IMRaD structure recovery**; evidence provenance depth |
| Embeddings | SPECTER2 domain-specific vs general, measured; int8 quantisation with a measured regression |
| LLM alignment | **The entire product is a grounding/hallucination-detection system.** Generation and verification are different models by design. Calibrated confidence over self-reported confidence. |
| Chunking | Directly measurable: fixed vs semantic vs late chunking vs contextual retrieval, scored on entailment-detection accuracy |
| GenAI | Decomposition, negation, HyDE, synthesis — each a bounded, auditable call |
| Knowledge graphs | Lighter role: a claim↔evidence↔paper graph, and citation-graph expansion via OpenAlex `referenced_works` |

**Free-tier fit: excellent — the best of the three.** Per request: ~5 claims × ~50 candidates = a few hundred cross-encoder passes on an int8 ONNX model. Bounded, sub-10-second, aggressively cacheable (claims repeat; embeddings are immutable). Scale-to-zero friendly. No clustering in the loop.

**The demo that lands.** Paste a ChatGPT answer about a research topic. Watch a third of it turn amber and red, with the actual contradicting papers named. Anyone — recruiter, researcher, or your gran — understands that in four seconds.

**Risks.** "AI fact-checker" sounds crowded, so positioning has to be explicit: scoped to peer-reviewed literature, real retrieval rather than web search, and **epistemic status rather than true/false**. Claim decomposition quality is the weak joint and needs its own eval set. Mitigation for both: ship the eval harness and publish the numbers.

**Reuse of existing code: ~55%** — groundedness engine, NLI, FAISS/pgvector retrieval, OpenAlex ingest, PDF parsing, provenance logging. Clustering and the CGT framing drop out.

---

### Candidate B — **Grounded Synthesis**: a literature review where every sentence has a receipt

> *"Ask a question. Get a synthesis where every sentence is traceable, and the disagreements are marked."*

**The product.** Query in; out comes a structured synthesis — themes, a per-theme narrative, and a **"where this field disagrees"** section — where every sentence carries an inline provenance badge, and contested claims are visibly flagged. A theme graph shows how the areas relate, with tension edges where the literature conflicts.

This is the closest to what exists: it is the current pipeline with the output reframed from "qualitative codes" to "synthesis", and the groundedness layer surfaced as badges.

**Skills demonstrated.** Strong on embeddings, clustering, knowledge graphs (the KG is front and centre and visually striking), and generation. **Weaker on retrieval depth** — the retrieval is one-shot corpus assembly rather than the iterative, asymmetric, reranked retrieval of Candidate A.

**Free-tier fit: poor-to-moderate, and this is the problem.** Every query triggers corpus assembly → chunking → embedding → clustering → per-theme generation. That is minutes of CPU, not seconds, and it cannot run inside an HTTP request on 0.1 CPU. It requires a job queue, async workers, and a progress UI — real plumbing that produces no portfolio value. Workable mitigation: precompute a gallery of ~20 topics offline in GitHub Actions and serve those instantly, with live queries queued. But a demo where the interesting path is "come back in four minutes" is a weak demo.

**Risks.** Competes directly with Elicit, Consensus, SciSpace and Semantic Scholar on their own turf, with none of their corpus or funding. High risk of producing a handsome report that nobody reads and nobody can check. Generated-synthesis quality is hard to evaluate, which undercuts the "I measure things" story.

**Reuse: ~75%** — the highest. But reuse is not the objective; a deployed, defensible product is.

---

### Candidate C — **Screening Copilot**: PRISMA-compliant systematic review screening

> *"Define your inclusion criteria. Screen 2,000 abstracts in an afternoon, with an audit trail."*

**The product.** Enter a review protocol (PICO, inclusion/exclusion criteria). The system retrieves candidates from OpenAlex, then screens them with **active learning** — embed all abstracts, have the LLM judge an uncertainty-sampled batch, train a lightweight classifier on those judgments, re-rank the remainder, repeat. Output: a screened corpus, a **PRISMA flow diagram**, and a complete decision log with a reason per paper.

**Skills demonstrated.** Good on embeddings and active learning. Honest, auditable use of LLMs. The existing HI-1 loop and provenance log map almost perfectly onto PRISMA requirements. **But:** no contradiction engine, no knowledge graph, and shallow retrieval — mostly classification over a retrieved set.

**Free-tier fit: good.** Batch-oriented, interruptible, naturally async.

**This is the candidate with the most real-world pain behind it.** Systematic review screening genuinely consumes researcher-weeks; Covidence charges for it; Rayyan is limited. If the goal were "a tool people adopt", this would be a strong pick.

**Risks, and why it still loses.** It is mostly product plumbing — user accounts, project persistence, multi-session state, CSV/RIS import-export, collaborator roles. That is weeks of CRUD that demonstrates none of the named skills. It is the weakest of the three on "show off retrieval", which is the explicit brief. And a screening tool with no users is far less compelling than a verification tool anyone can try in one paste.

**Reuse: ~35%** — ingest and logging only.

---

## 5. Side-by-side

| | **A — Evidence Audit** | **B — Grounded Synthesis** | **C — Screening Copilot** |
|---|---|---|---|
| Retrieval depth | **Deep** (decomposition, HyDE, hybrid, RRF, rerank, asymmetric) | Moderate (one-shot assembly) | Shallow (classify a retrieved set) |
| Reconstruction | **Strong** (IMRaD, parent-doc, provenance depth) | Moderate | Weak |
| LLM alignment | **It is the product** | A feature (badges) | A feature (reasons) |
| Knowledge graph | Supporting role | **Central** | Absent |
| Chunking showcase | **Measurable against a task** | Internal detail | Minimal |
| Free-tier fit | **Excellent** (bounded, cacheable) | Poor (needs a job queue) | Good (batch) |
| Per-query latency | ~5–10 s | **2–5 min** | Batch |
| Demo quality | **Visceral** | Handsome but slow | Dry |
| Differentiation | **High** (nobody hunts counter-evidence) | Low (crowded) | Moderate |
| Real-world pain | High | Moderate | **Highest** |
| Code reuse | ~55% | ~75% | ~35% |
| Plumbing overhead | Low | High (async) | **Highest** (auth/CRUD) |

---

## 6. Recommendation: **Candidate A**, with a slice of B as a second surface

### Why

1. **It is the only one that fits the free-tier constraint without a job queue.** Bounded, cacheable, sub-10-second requests on scale-to-zero infrastructure. Given that the constraint is absolute, this nearly decides it alone.
2. **It matches the brief's emphasis exactly.** Retrieval and reconstruction were called out as the priority; A has by far the deepest story on both, and it is the only one where retrieval architecture *is* the product rather than a means to it.
3. **It builds on the codebase's one genuinely novel asset.** The contradiction-retrieval band and the epistemic taxonomy exist nowhere else. Candidate B dilutes them into badges; C discards them.
4. **"LLM alignment" stops being a buzzword.** The product's whole function is detecting ungrounded generated claims, with verification architecturally separated from generation. That is a sentence you can defend for forty minutes in an interview.
5. **The narrative is excellent, and it is true.** *"I took negative case analysis — a qualitative research method for actively seeking disconfirming evidence — and made it computational: a retrieval system that argues against its own answers."* That is a real intellectual contribution with a clean lineage from the research work, not a repackaging.
6. **It sequences into B rather than competing with it.** A's engine is a strict subset of B's. Ship A, and "synthesise a topic" becomes a second surface over the same primitives — not a rewrite. C shares almost nothing, so choosing it discards the existing work.

### The one honest argument against

Candidate C addresses more acute real-world pain. If the goal were adoption over demonstration, C wins. It isn't, and the brief says so — but it's worth knowing that's the trade being made, and C remains the right answer if the goal later shifts to "get users".

---

## 7. Reference architecture for Candidate A (all-free)

```
┌─ Next.js on Vercel (Hobby — free, non-commercial) ───────────────┐
│  Paste box · claim cards · evidence drawer · provenance graph    │
│  Optional: transformers.js in-browser query embedding (0 server) │
└───────────────────────┬─────────────────────────────────────────┘
                        │ HTTPS
┌───────────────────────▼─────────────────────────────────────────┐
│  FastAPI orchestrator — Cloud Run (scale-to-zero, free tier)     │
│  decomposition · query gen · RRF · verdict assembly · cache      │
└───┬──────────────┬──────────────┬───────────────┬───────────────┘
    │              │              │               │
┌───▼────────┐ ┌───▼─────────┐ ┌──▼───────────┐ ┌─▼──────────────┐
│ Groq       │ │ Inference   │ │ Supabase     │ │ OpenAlex       │
│ free tier  │ │ svc         │ │ free         │ │ (no key)       │
│ llama-3.3  │ │ ONNX int8:  │ │ pgvector +   │ │ works, BM25,   │
│ +Cerebras/ │ │ SPECTER2,   │ │ Postgres +   │ │ referenced_    │
│ Gemini     │ │ reranker,   │ │ cache tables │ │ works, OA PDFs │
│ fallbacks  │ │ NLI         │ │ 500MB        │ │                │
└────────────┘ └─────────────┘ └──────────────┘ └────────────────┘
                     ▲
        ┌────────────┴─────────────┐
        │ GitHub Actions (free)    │
        │ nightly: corpus refresh, │
        │ embedding backfill,      │
        │ offline clustering,      │
        │ eval harness + report    │
        └──────────────────────────┘
```

**Deployment decisions and their reasons:**

- **Inference on Cloud Run, not HF Spaces** — free HF Spaces compute is no longer dependable (§2.2). Cloud Run scales to zero, has a real free allowance, and lets you set 1 GB per instance. Render free is the fallback if the container gets under ~400 MB RSS; its 15-minute spin-down and 0.1 CPU make it second choice.
- **Cloudflare Workers AI (BGE) as the embedding escape hatch** — 10k Neurons/day free, no model hosting at all. Worth wiring behind the same interface as a documented fallback, with the SPECTER2-vs-BGE quality delta measured rather than assumed.
- **Neo4j optional, not required.** For a claim↔evidence↔paper graph at this scale, Postgres adjacency plus a client-side force-directed graph is lighter, never sleeps, and removes a service. Keep the Neo4j adapter behind the existing interface for the "I can do graph databases" line, but don't make the product depend on a service that pauses when idle.
- **Cold starts are a UX problem, so solve them in the UI** — stream progress per claim over SSE. A request that *shows* decomposition → retrieval → verification as it happens reads as sophisticated rather than slow, and it makes the architecture legible to anyone watching the demo.

### Caching strategy (this is what makes the free tier survive)

Three layers, all in Supabase: **claim-level** (normalised claim text → full verdict), **passage-level** (chunk → embedding, immutable, permanent), **NLI-level** (passage×claim → S/E/C). Popular claims cost ~zero. Cache hit rate should be a metric on the public dashboard — it's part of the engineering story.

---

## 8. What happens to the existing code

**Keep, port to ONNX:** `models/embeddings.py`, `utils/nli_verifier.py`, `utils/faiss_retrieval.py`
**Keep, extend:** `agents/ingest_agent.py` (OpenAlex), `utils/pdf_parser.py` (→ IMRaD recovery), `utils/chunking.py` (→ strategy comparison), `db/` clients, provenance logging
**Repurpose:** `agents/groundedness_agent_v2.py` → the claim-verification core, per-claim instead of per-code; `evaluation/` → a proper retrieval eval harness (fixing the P0 baseline defects in `UNDERSTANDING.md` §13 as part of the rebuild, since those baselines become the retrieval ablations)
**Move offline (GitHub Actions):** `agents/bertopic_coding_agent.py`, `agents/clustering_agent.py`
**Retire from the request path:** `agents/salience_filter_agent.py` (spaCy + TF-IDF — replaced by reranking), `agents/sensing_agent.py` (fold into ingest, fixing the double-PDF-parse defect B-11), the v1 agents, `main.py`'s CLI loop (becomes a batch entry point)
**Becomes UI:** `human_loop/review_cli.py` — HI-2 finally gets wired, as a "review contested claims" surface

### Build order

| Phase | Deliverable | Why first |
|---|---|---|
| **0** | ONNX int8 conversion + benchmark report (RSS, latency, quality delta) | De-risks the entire plan. If this fails, everything changes. Produces a resume bullet on day one. |
| **1** | Verification core as a library: claim → verdict + evidence, with a CLI | Pure logic, testable, no infra |
| **2** | Eval harness: 100–150 hand-labelled claims; ablations for retrieval mode, chunking strategy, reranking, quantisation | **Do this before the UI.** Numbers are the differentiator; and building the UI first means tuning blind. |
| **3** | FastAPI + SSE streaming on Cloud Run; caching layer | Makes it real |
| **4** | Next.js front end: paste box, claim cards, evidence drawer | Makes it demonstrable |
| **5** | IMRaD section-aware weighting | The distinctive feature — but only once the baseline is measurable, so the gain can be quantified |
| **6** | Provenance graph view; optional Neo4j adapter | The knowledge-graph surface |
| **7** | Public eval dashboard + write-up | Converts the project from "an app" to "an app with evidence" |

Phases 0–2 are where essentially all the defensible engineering value is. Phases 3–4 are what make it clickable. It's worth resisting the urge to invert that order.

---

## 9. Naming

The name should promise evidence, not AI. Candidates: **Receipts**, **Groundwork**, **Counterpoint** (leans into the contradiction angle), **Corroborate**, **Rebuttal**. `Counterpoint` best captures what nothing else does — but this is a five-minute decision, not a blocker.

---

## 10. Open questions for you

1. **Scope of input** — claims pasted as free text only, or also "audit this paper's related-work section" by DOI/PDF upload? The second is a bigger surface and a better hook, but needs PDF handling in the request path.
2. **Domain** — stay general across OpenAlex, or focus one field (IS/HCI, where the original CGT corpus lives) for better retrieval quality and a sharper pitch? Narrow usually demos better.
3. **Is Neo4j a requirement for you?** If the resume needs a graph database specifically, keep it; if "knowledge graph" is the goal, Postgres + a client-side graph is the better engineering call.
4. **Appetite for the eval set.** Phases 2's 100–150 hand-labelled claims are a few evenings of genuinely boring work, and they are what makes every other claim in the project credible. Worth confirming you want to spend that.

---

*Companion documents: `UNDERSTANDING.md` (current system, defect register). This file is a plan, not a record — it should be updated or retired once a direction is chosen.*
