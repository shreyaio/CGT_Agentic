# PRODUCT_DIRECTION_UNCONSTRAINED.md — Two serious products, infrastructure paid

**Written:** 2026-12-21 · **Companions:** `UNDERSTANDING.md` (what exists), `PRODUCT_DIRECTION.md` (the zero-cost version)
**Premise change:** Hosting, GPUs, managed databases and vector stores are **paid for**. Only the LLM inference stays cheap/free where possible, and testers may bring their own API keys. Multi-agent systems that burn model calls are acceptable.

**Mandate:** two "beast" candidates. Both must address real pain and both must put a knowledge graph at the centre. One should be **retrieval-maximalist with minimal agent machinery**; one should be **retrieval plus genuine multi-agent coordination**, newer technology, and an evaluation harness.

---

## 1. What lifting the cost ceiling actually changes

`PRODUCT_DIRECTION.md` was shaped by a 512 MB RAM ceiling. Almost every compromise in it came from that single number. With paid infrastructure, these become available:

| Previously impossible | Now available | What it unlocks |
|---|---|---|
| fp32 transformers in the request path | GPU inference (A10/L4/T4 class) | Full-precision rerankers, ColBERT late interaction, NLI ensembles |
| Bounded per-request compute | Minute-scale async jobs, worker queues | Corpus-wide analysis, multi-hop agent loops |
| ~50k vectors in Supabase free | Managed vector DB (Qdrant/Weaviate/Vespa/pgvector on real hardware) | **Millions of chunks** — a standing corpus rather than per-query retrieval |
| Neo4j Aura Free (200k nodes, sleeps) | Neo4j paid / self-hosted | A graph that is always on and large enough to be interesting |
| No background processing | Scheduled workers, continuous ingestion | **A product that updates itself** |
| Single small model | Model routing; self-hosted Qwen/Llama for bulk extraction | Cheap extraction at volume, expensive reasoning only where it matters |

The most important of these is the fourth: **a persistent, large, pre-built index.** The free-tier design had to retrieve from OpenAlex live, per query. A paid design can maintain a standing corpus of millions of embedded, chunked, structurally-parsed papers — which is the difference between a clever demo and something with a moat.

**One tension worth naming up front.** "LLMs stay free" and "multi-agent" are in conflict: a seven-agent system makes dozens of calls per run, and Groq's free tier will throttle that hard. With paid infrastructure the clean answer is **model routing** — self-host a quantised Qwen3 or Llama on your own GPU for the high-volume mechanical work (extraction, classification, entity resolution), and spend hosted-API calls only on the small number of genuinely hard reasoning steps. That is also a better engineering story than "I called GPT for everything."

---

## 2. Market survey

I checked these rather than recalling them, because the space moved a lot in 2026.

### 2.1 Who exists, and what they actually do

| Product | What it does well | Where it stops |
|---|---|---|
| **scite.ai** | *The closest competitor to the thesis below.* Classifies ~1.3–1.6B citation statements as **supporting / mentioning / contrasting**. Has an MCP server. | Operates on **citation statements**, not claims. Cannot check *your* claim. No claim-to-claim graph. No replication tracking. No temporal view. And the label accuracy is the headline weakness — see §2.2. |
| **Elicit** | Best-in-class structured data extraction; in one RCT comparison, extraction accuracy **13–26% higher than manual**; genuine systematic-review support | Extraction, not reasoning across the corpus. No persistent graph. No contradiction detection. Peer-reviewed evaluations still say "not ready without human oversight". No citation manager. |
| **Consensus** | Fast yes/no/mixed consensus meter over a question | Shallow by design; weaker for formal screening than Elicit or Covidence; coverage lags on recent/specialised work. The name implies a consensus the tool hasn't established. |
| **Undermind** | Multi-minute iterative "deep search"; strong recall for discovery | Output is a **ranked discovery set, not a documented denominator**. No synthesis of agreement/disagreement. No graph. |
| **Connected Papers / Litmaps / Research Rabbit / Inciteful** | Citation-similarity graph visualisation; good for exploring a neighbourhood | **Paper-level only.** The graph says "these papers are related", never *how* or *whether they agree*. |
| **ORKG (Open Research Knowledge Graph)** | The right idea — semantic, contribution-level description of papers, with comparisons | **Manually curated**, therefore sparse. Coverage is the binding problem. |
| **Semantic Scholar / OpenAlex / Crossref / OpenCitations** | Open corpus infrastructure, APIs, SPECTER embeddings | Infrastructure, not a product. This is your *input*, not your competitor. |
| **Ai2 Asta / AstaBench** | Agentic science assistants plus a rigorous public benchmark (2,400 problems, 57 agents evaluated, ICLR 2026, `agent-eval` toolkit and leaderboard) | Research platform rather than a researcher-facing product. **And their own headline finding is that agentic AI "remains far from solving" research assistance** — which is an opening, not a closed door. |
| **SaneCite** | Tracks citations to **retracted** papers; reports 40.7% of 51,626 post-retraction citations still cite the paper *as support* | Scoped to retraction only — and retraction is the rare case (see §2.3). |
| **Covidence / Rayyan / DistillerSR / Nested Knowledge** | Systematic review workflow, screening, PRISMA | Workflow tooling. No semantics, no graph, no verification. Mostly paid. |
| **Deep Research (OpenAI/Gemini/Perplexity)** | Impressive general synthesis with citations | Not scientific-corpus-native; no structural grounding; no persistence; citations are retrieved, not verified. |

### 2.2 The measured weakness in the nearest competitor

scite's classifier accuracy, from a 2021 HKUST Library evaluation reported via CASRAI:

| Label | Accuracy |
|---|---|
| `mentioning` | **97%** |
| `supporting` | **64%** |
| `contrasting` | **59%** |

The easy class is nearly solved; **the two classes that carry all the epistemic value are barely better than a coin flip on a three-way problem.** scite's own founding paper concedes the three-category scheme "misses some nuance". Coverage compounds it: a library notice records ~26M full-text articles analysed against an estimated 80M papers in existence, with reviewers reporting thinner coverage in humanities, non-English and regional journals, niche fields and recent preprints.

> **This is the single most useful fact in this document.** It gives you a public, citable baseline to beat with a specific number attached. "We detect claim-level refutation at 78% where the incumbent citation-level classifier reports 59%" is a resume line with a referent, and it is a far stronger claim than anything you can say about a synthesis tool.

### 2.3 The gap nobody is filling

Stack the findings up:

- Citation inaccuracy runs at roughly **20–26%** in the biomedical literature.
- **98.2%** of citations to retracted articles, in one otolaryngology study of 80 retracted papers, did not acknowledge the retracted status.
- **26.8%** of all citations to retracted articles arrive *after* retraction.
- And the deeper point: **retraction is the rare case.** The overwhelming majority of wrong findings are never retracted. They are quietly contradicted by later, better-powered work — and then keep getting cited, because *no infrastructure exists that tracks whether a specific finding has held up.*

Connected Papers will show you the neighbourhood. scite will show you citation sentiment at 59% accuracy. Elicit will extract a table. Undermind will find the papers. **None of them will tell you whether the claim is still standing.**

That is the gap. It is real, it is measurable, it matters to every researcher alive, and both candidates below attack it from different angles.

---

## 3. Candidate 1 — **THE CLAIM GRAPH**
### *Retrieval-maximalist. Minimal agent machinery. A claim-level epistemic graph of the literature.*

**Working name:** Counterpoint · *Standing* · Crosscheck

### 3.1 The thesis

Science is indexed at the wrong granularity. Citation graphs connect **papers**; scite connects **citation statements**. Knowledge lives at neither level — it lives at the level of the **claim**. So: extract atomic claims from the literature, link claims to claims with typed epistemic relations, and let researchers query the result.

### 3.2 The graph schema

**Nodes**
- `Claim` — atomic, independently checkable assertion. Carries: canonical text, embedding, source paper, **section of origin**, exact sentence span, extraction confidence
- `Study` — design, population, n, effect size, pre-registration status (where extractable)
- `Paper`, `Author`, `Venue`, `Concept` — standard bibliographic scaffolding from OpenAlex
- `Entity` — the constructs a claim is about, so claims about the same thing in different words can be found

**Edges** — a closed, typed epistemic taxonomy (learning from the Fix-5 lesson in `UNDERSTANDING.md`, where an open vocabulary made the graph unqueryable):

| Relation | Meaning |
|---|---|
| `SUPPORTS` | independent evidence in the same direction |
| `REFUTES` | evidence in the opposite direction |
| `QUALIFIES` | holds, but only under stated conditions |
| `REPLICATES` / `FAILS_TO_REPLICATE` | explicit replication attempt and its outcome |
| `SUPERSEDES` | later, better-powered work displacing earlier |
| `MEASURES_DIFFERENTLY` | apparent disagreement that is operational, not substantive |
| `DEPENDS_ON` | inferential dependency — *this is the one that enables cascade analysis* |

Every edge carries: confidence, the evidence passages on **both** sides, and **the method by which it was inferred** (NLI / citation context / explicit replication statement). That last field is what makes the graph auditable rather than oracular.

### 3.3 The retrieval stack — this is the beast

| Layer | Technique | Rationale |
|---|---|---|
| **Lexical** | BM25 + **SPLADE** learned sparse | A 2026 financial-document benchmark found BM25 beating `text-embedding-3-large` on every metric but Recall@20 — lexical is not obsolete, and learned sparse adds neural term expansion on top |
| **Dense** | **BGE-M3** (emits dense, sparse *and* ColBERT vectors from one MIT-licensed model) alongside **SPECTER2** for citation-aware proximity; Qwen3-Embedding / Gemini Embedding as upper-bound comparators | Domain-specific vs general-purpose embeddings, **measured rather than asserted** — fixing the exact defect (B-2) that invalidated the current baselines |
| **Late interaction** | **ColBERT** multi-vector reranking | Token-level matching catches claim↔evidence alignment that pooled single vectors wash out. Note a 2026 patent benchmark where ColBERT models underperformed single-vector ones — so this is a hypothesis to test, not an assumption. |
| **Fusion** | Reciprocal Rank Fusion across all legs | |
| **Reranking** | Cross-encoder, plus a listwise LLM reranker as an ablation | |
| **⭐ Asymmetric retrieval** | A **support leg** and an independent **refutation leg**: LLM-negated claim, contrary-evidence HyDE, and the topically-adjacent-but-divergent similarity band already implemented in `groundedness_agent_v2.py` | **The differentiator. Everyone retrieves support; almost nobody retrieves refutation as a first-class objective.** |
| **Query transformation** | HyDE, decomposition, multi-query, step-back prompting | A claim and its evidence are asymmetric in form; HyDE closes that gap |
| **Graph-aware** | Expansion along OpenAlex `referenced_works` / `cited_by`; **citation context sentences as a retrieval signal** | Citation context is free, abundant, under-exploited supervision |
| **Hierarchical** | **RAPTOR** recursive summarisation; **GraphRAG** community detection over the claim graph, with a router for local vs global questions | "What does this field believe about X?" needs a different retrieval mode than "is claim Y true?" |
| **Chunking** | A **first-class benchmarked experiment**: fixed / semantic / **late chunking** / **contextual retrieval** / proposition-level | This is where the chunking-strategy showcase lives — measured on the downstream task, not on vibes |
| **Reconstruction** | Parent-document expansion; **IMRaD structure recovery** (GROBID); provenance-depth weighting | A claim "supported" by a sentence in someone's *Related Work* is a citation of a citation, not evidence. **Weighting evidence by where in the paper it came from is a real methodological contribution that no mainstream tool exposes.** |

### 3.4 Verification layer — the alignment story

- NLI cross-encoder **ensemble**, with probabilities **calibrated** (temperature scaling or isotonic regression on a labelled dev set) rather than trusted raw
- **Explicit abstention** — "insufficient evidence" is a first-class verdict, not a low-confidence guess
- Generation and verification remain **architecturally separate models**, inherited from the current design and kept deliberately
- Benchmarked against **scite's published 59% / 64%**, plus SciFact, SciFact-Open and HealthVer

### 3.5 Product surfaces

1. **Check a claim** — paste anything; get its standing, with support *and* refutation retrieved and cited
2. **Claim dossier** — the full evidence subgraph, plus a **temporal support curve**. *The killer visual: a claim strongly supported 2010–2015, quietly demolished 2018–2024, still being cited approvingly in 2026.*
3. **Fragile claims** — high citation count, weak or contested evidence base. A generalisation of SaneCite's retraction tracking to the far larger population of claims that were never retracted, merely refuted.
4. **Cascade analysis** — follow `DEPENDS_ON` edges: *which published conclusions rest on a claim that has since failed?* Nothing on the market does this, and it is the thing a researcher would screenshot.
5. **Audit my draft** — paste a related-work section; get per-claim standing before a reviewer finds it
6. **Graph exploration** — the claim network for a field

### 3.6 Honest assessment

**Multi-agent content:** deliberately minimal. A heavy *offline* extraction pipeline and a powerful *online* retrieval path. One synthesis call. This is a retrieval and data-engineering project, and it does not pretend otherwise.

**Hardest part:** claim **entity resolution** — recognising that "SSRIs reduce depressive symptoms in adults" and "adult MDD patients show symptom reduction on selective serotonin reuptake inhibitors" are the same claim. This is genuinely hard, and it is also exactly the kind of hard that is worth demonstrating.

**Main risk:** extraction quality at scale. A claim graph built on sloppy extraction is worse than no graph, because it looks authoritative. Mitigation: narrow the domain (§7), ship precision/recall numbers for the extractor itself, and surface extraction confidence in the UI.

**What it signals:** *"I am an IR/retrieval engineer who measures things and beats published baselines."*

---

## 4. Candidate 2 — **THE LIVING REVIEW**
### *Multi-agent coordination over the retrieval stack, with a knowledge graph as working memory and a real evaluation harness.*

**Working name:** Vigil · Standing Review · Sentinel

### 4.1 The thesis

Systematic reviews take **6–18 months** and are frequently out of date on the day they publish. "Living systematic reviews" are a recognised need with essentially no tooling behind them. Meanwhile every AI research tool on the market is **stateless**: you ask, it answers, it forgets. Nothing *keeps watching*.

So: a multi-agent system that conducts a genuine investigation, maintains a knowledge graph as its working memory, submits its own conclusions to an adversarial agent whose only job is to destroy them, and then **stays alive** — re-running as new evidence lands and alerting you when your conclusion changes.

### 4.2 The agent graph (LangGraph, with real cycles)

```
                    ┌─────────────────────────────────────┐
                    │          SUPERVISOR                 │
                    │  (routing, budget, termination)     │
                    └───────────────┬─────────────────────┘
                                    ▼
                               PLANNER ◄──────────── replan
                        (sub-questions, protocol)        ▲
                                    │                    │
                    ┌───── Send() fan-out ─────┐         │
                    ▼           ▼              ▼         │
               RETRIEVER   RETRIEVER      RETRIEVER      │
                  (sub-q 1)  (sub-q 2)     (sub-q N)     │
                    └───────────┬──────────────┘         │
                                ▼                        │
                     READER / EXTRACTOR ×N                │
            (claims, design, n, effect size, limits)     │
                                │                        │
                                ▼                        │
                       GRAPH BUILDER                     │
              (entity resolution, merge, conflict detect) │
                                │                        │
              ┌─────────────────┼─────────────────┐      │
              ▼                                   ▼      │
    ⭐ ADVERSARY / VERIFIER              GAP ANALYST     │
   (separate model + prompt lineage;   (structural holes,│
    its only job: refute every claim    single-source    │
    the system is about to assert)      claims, untested │
              │                          populations)    │
              └─────────────────┬─────────────────┘      │
                                ▼                        │
                        CRITIC (rubric-scored) ──────────┘
                                │ pass
                                ▼
                        interrupt() ──► HUMAN REVIEW
                                │
                                ▼
                 REPORT + GRAPH + FULL AUDIT TRAIL
                                │
                                ▼
                    ⭐ WATCHER (scheduled re-run,
                       graph diff, conclusion-change alert)
```

**Why each agent earns its place** — the failure mode of agentic projects is agents that exist to be counted:

| Agent | Distinct job | Why not just one LLM call |
|---|---|---|
| **Planner** | Decomposes into sub-questions; maintains an explicit, revisable protocol | Enables replanning when the Critic rejects — the thing that makes this a graph rather than a chain |
| **Retrievers** | Parallel fan-out, one per sub-question, each running Candidate 1's stack | Genuine parallelism via `Send`; sub-questions need different retrieval modes |
| **Reader/Extractor** | Structured extraction under constrained decoding | High volume, mechanical → **the right job for a cheap self-hosted model** |
| **Graph Builder** | Entity resolution and merge; detects contradictions structurally | Needs the whole graph in view, not one document |
| **⭐ Adversary** | Attempts to refute every claim the system asserts. **Separate model, separate prompt lineage.** | A model does not reliably critique its own output. Institutionalised disconfirmation is the alignment showpiece — and it is **negative case analysis, the qualitative method the original research was built on, finally made architectural.** |
| **Gap Analyst** | Queries the graph *structurally*: understudied intersections, single-source claims, unresolved contradictions, populations never tested | Cannot be done from text — needs the graph. **This is why the KG is load-bearing rather than decorative.** |
| **Critic** | Scores the draft against an explicit rubric; can return work | Creates the bounded cycle |
| **Watcher** | Scheduled re-execution, graph diff, conclusion-change detection | **The feature nothing on the market has** |

### 4.3 Newer technology, with a reason for each

- **LangGraph used properly** — cycles, `Send` API for parallel fan-out, **subgraphs** per agent, `interrupt()` for human-in-the-loop, and **Postgres checkpointing**. (This directly fixes defect D-1 in `UNDERSTANDING.md`: the current `MemorySaver` makes `--resume` a lie. Durable checkpointing makes mid-run human approval and crash recovery real.)
- **MCP (Model Context Protocol)** — expose the retrieval and graph tools as an MCP server, so Claude, Cursor or any MCP client can drive your stack directly. Current, demonstrable, genuinely useful, and *scite already ships one* — so it is table stakes rather than a flourish.
- **Structured outputs / constrained decoding** for every extraction step
- **Model routing** — self-hosted quantised Qwen3/Llama for bulk extraction on your own GPU; hosted frontier calls reserved for adversarial reasoning and final synthesis. Report the quality/cost curve.
- **Observability** — Langfuse or LangSmith plus OpenTelemetry, with per-agent token, cost and latency attribution. A trace view in the product itself.
- **Semantic caching** across runs, since the Watcher re-runs constantly

### 4.4 The harness — what separates this from a demo

This is the part that makes Candidate 2 defensible, and it is the part most portfolio agent projects skip.

**External benchmark.** Run against **AstaBench** — 2,400 problems, Ai2's `agent-eval` toolkit, a public leaderboard, accepted to ICLR 2026, with cost-controlled scoring. Ai2 evaluated 57 agents across 22 classes and concluded agentic AI "remains far from solving" scientific research assistance. Appearing on that leaderboard with honest numbers is worth more than any amount of demo polish.

**Your own harness — the clever bit.** Take **published systematic reviews whose conclusions are known.** Restrict the agent to literature available *before* the review's search cutoff. Ask it the review's own question. **Does it reach the same conclusion?** Then: does it find the same included studies (retrieval recall against a gold denominator — exactly what Undermind cannot give you)? This is cheap to build, genuinely rigorous, and nobody in a portfolio context does it.

**Metrics to publish:** retrieval recall vs gold included-studies, claim extraction precision/recall, hallucination rate, conclusion agreement, **cost per run**, tool-call efficiency, and **self-correction rate** — how often the Critic cycle measurably improves the output, which is the honest test of whether the multi-agent structure earns its keep. If it doesn't, say so; that finding is itself worth publishing.

### 4.5 Honest assessment

**Hardest part:** making the cycles terminate usefully and proving the agent structure beats a well-tuned single-pass pipeline. Measure it. If a single strong pass wins, that is a real result and far more interesting than a seven-agent system nobody evaluated.

**Main risk:** agentic research assistants are the single most crowded category in 2026 portfolios. **The harness is the entire defence.** Without published evaluation numbers this is indistinguishable from a thousand LangGraph tutorials; with them, it is in a different category.

**What it signals:** *"I can design, orchestrate, instrument and rigorously evaluate complex multi-agent systems."*

---

## 5. Side by side

| | **1 — The Claim Graph** | **2 — The Living Review** |
|---|---|---|
| Centre of gravity | Retrieval + data engineering | Orchestration + evaluation |
| Retrieval depth | **Maximal** (6 retrieval layers, benchmarked) | Strong, but a consumer of #1's stack |
| Knowledge graph | **Is the product** | **Working memory + gap substrate** |
| Multi-agent | Minimal by design | **Central** |
| New tech | ColBERT, SPLADE, BGE-M3, RAPTOR, GraphRAG, late/contextual chunking | LangGraph cycles + subgraphs, MCP, constrained decoding, model routing, OTel tracing |
| Measurable baseline to beat | **Yes — scite at 59%/64%**, plus SciFact | **Yes — AstaBench leaderboard**, plus gold systematic reviews |
| Hardest problem | Claim entity resolution at scale | Proving the agent structure beats a single pass |
| Biggest risk | Extraction quality (authoritative-looking garbage) | Category crowding |
| Demo quality | **Very high** (the temporal support curve; cascade analysis) | High, but slow — needs trace/progress UI |
| Crowding in 2026 | **Low** | **High** |
| Reuse of existing code | ~50% | ~40% |
| Signal | IR/retrieval engineer who measures | Systems/agent engineer who ships and evaluates |

---

## 6. Recommendation

**Build Candidate 1 first; Candidate 2 is its second act.**

They are not alternatives — **Candidate 2 strictly consumes Candidate 1.** Every agent in the Living Review needs a retrieval stack and a claim graph to read and write. Build the graph and the retrieval first and the agent layer becomes an addition; build the agents first and you will spend the project orchestrating calls to a retrieval system that isn't good enough yet, which is precisely the failure mode of most agentic portfolio projects.

**If you can only ship one, ship Candidate 1.** Three reasons:

1. **It has a public baseline with a number attached.** scite's 59% contrasting / 64% supporting accuracy is citable, and beating it is a concrete claim. Candidate 2's strongest number — an AstaBench placing — is harder to win and harder to explain.
2. **Agentic research assistants are the most crowded portfolio category of 2026; rigorous retrieval evaluation is not.** Counter-positioning matters: the differentiated thing is not "I built agents", it is "I built a retrieval system and *proved* it works".
3. **The claim graph is a durable asset.** It outlives the demo, and it is what makes Candidate 2 possible.

**The strongest single move:** build Candidate 1, **expose it as an MCP server**, and add a thin agentic layer over it. That captures most of Candidate 2's systems story — orchestration, routing, tracing — without the full seven-agent build, and it makes the retrieval stack usable from Claude or Cursor on day one.

And the narrative holds together across both, which matters when someone asks why this project exists: *you took negative case analysis — a qualitative research method for actively seeking disconfirming evidence — and made it computational, first as a retrieval objective, then as an agent whose job is to argue against its own conclusions.* That is a real intellectual through-line from the original CGT work, not a repackaging.

---

## 7. Three decisions that shape everything

1. **Domain scope.** A claim graph over all of OpenAlex is a data-engineering project with no end. **Pick one field** — biomedical (best structured abstracts, richest replication literature, clearest pain, and where all the citation-accuracy statistics come from) or IS/HCI (where your existing corpus lives, and where you have domain judgment to evaluate output). Biomedical gives better evidence and better numbers; IS/HCI gives you the ability to tell when the system is wrong. **I lean biomedical for the evidence, IS/HCI for the evaluability** — and if you want one answer: biomedical, with a narrow sub-area, because the pain is sharpest and most legible there.
2. **Corpus scale.** 10k well-processed papers with excellent extraction beats 1M with mediocre extraction, and it is the difference between a weekend of GPU time and a month of it. Start at ~10–50k in one sub-field.
3. **Extraction model.** Self-hosted Qwen3 on your own GPU for claim extraction at volume, or hosted API? This drives cost and build complexity more than any other choice. Self-hosting is the better story and the better economics at scale.

---

## 8. Build order (Candidate 1, with the Candidate 2 on-ramp)

| Phase | Deliverable | Note |
|---|---|---|
| **0** | Domain + corpus selection; ingest 10–50k papers; GROBID IMRaD parsing | Boring, foundational, do not skip |
| **1** | Claim extraction pipeline + **its own precision/recall eval set** | Everything downstream inherits this quality |
| **2** | Retrieval stack: BM25/SPLADE/BGE-M3/ColBERT + RRF + reranking, behind one interface | |
| **3** | **Retrieval eval harness**: BEIR/SciFact + chunking-strategy ablations | **Before the UI.** Tuning blind is the classic mistake. |
| **4** | Asymmetric support/refutation retrieval + calibrated NLI; **benchmark against scite's 59%** | The differentiator, with its number |
| **5** | Neo4j claim graph: typed edges, entity resolution, cascade queries | The product's spine |
| **6** | Front end: claim check, dossier, temporal support curve, graph explorer | |
| **7** | **MCP server** exposing retrieval + graph tools | The Candidate 2 on-ramp, cheap to add |
| **8** | Public eval dashboard + write-up | Converts "an app" into "an app with evidence" |
| **9+** | Agent layer: Planner/Retriever/Adversary/Gap Analyst + AstaBench | Candidate 2 proper |

---

## Sources

- [Render free tier](https://render.com/docs/free) · [cold starts](https://render.com/articles/do-render-apps-sleep-or-have-cold-starts) · [platform review](https://jwatte.com/blog/render-com-platform-review/)
- [HF Spaces overview](https://huggingface.co/docs/hub/en/spaces-overview) · [HF pricing](https://huggingface.co/pricing) · [CPU-Basic quota reports](https://discuss.huggingface.co/t/cpu-basic-quota-limit-with-only-one-space/180646)
- [Cloud Run pricing](https://cloud.google.com/run/pricing) · [Cloudflare Workers AI pricing](https://developers.cloudflare.com/workers-ai/platform/pricing/)
- scite: [founding paper (Quantitative Science Studies)](https://direct.mit.edu/qss/article/2/3/882/102990/scite-A-smart-citation-index-that-displays-the) · [features](https://scite.ai/features) · [accuracy & coverage figures via CASRAI](https://casrai.org/guides/scite-ai) · [Assistant/MCP limitations](https://blog-sc.hku.hk/features-and-limitations-of-scite-assistant-and-scite-mcp/)
- Ai2: [Asta](https://allenai.org/blog/asta) · [AstaBench](https://allenai.org/blog/astabench) · [paper (arXiv 2510.21652)](https://arxiv.org/abs/2510.21652v1) · [ICLR 2026](https://iclr.cc/virtual/2026/poster/10009971)
- Elicit evaluations: [vs traditional searching](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC12483133/) · [extraction vs human reviewers](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC12462964/) · [AI tools as second reviewers](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC12257877/)
- Citation integrity: [citation accuracy in clinical research](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC8712974/) · [continued citation of retracted papers](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC9520488/) · [retraction clarity in otolaryngology](https://pmc.ncbi.nlm.nih.gov/articles/PMC12439187/) · [SaneCite findings](https://sanecite.com/findings) · [Retraction Watch](https://retractionwatch.com/2026/04/27/citation-rates-retracted-corrected-articles-asemi-clinical-trials/)
- Retrieval: [UIBK-Embedding: unifying dense and late interaction](https://arxiv.org/pdf/2610.27195) · [Jina-ColBERT-v2](https://arxiv.org/pdf/2408.16672) · [BM25 vs dense on text-and-table docs](https://arxiv.org/pdf/2604.01733) · [embedding model rankings](https://www.premai.io/blog/best-embedding-models-for-rag-2026-ranked-by-mteb-score-cost-and-self-hosting/)

*Market figures from vendor and review sites are approximate and were inconsistent across sources; the scite accuracy numbers date from a 2021 evaluation and should be re-verified before being used as a published comparison.*
