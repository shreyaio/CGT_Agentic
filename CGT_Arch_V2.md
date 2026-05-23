# CGT Multi-Agent Pipeline — Version 2 Architecture Plan
## Reflexive, Epistemically-Calibrated Computational Grounded Theory

**Author:** Shreya Shah, SPIT — May 2026  
**Document Type:** Theoretical Architecture Plan — Single Source of Truth  
**Scope:** Revised Phase 1 MVP — Efficient, ISR-Aligned, Research-Grade  
**Version:** 2.0  
**Supersedes:** CGT_Agent_Framework_Table v1.0  

---

## 0. What This Document Is

This is the theoretical architectural foundation for the revised CGT multi-agent pipeline. It addresses three compounding problems discovered in v1 operation: (1) excessive LLM API call volume making the system economically and practically unscalable, (2) corpus contamination from semantically adjacent but topically irrelevant papers, and (3) a groundedness verification layer that accepts outlier codes it should reject. 

Every design decision here is grounded in published research. Where a method is chosen over an alternative, the reason is stated with a literature reference or an empirical justification. This document deliberately separates *what* the system does from *how it is coded* — no code is included. The implementation follows from this plan, not the reverse.

The document is structured as a forward-reference: each section justifies the design choice it describes, names the problem it solves, and identifies its known limitations. This transparency is deliberate and ISR-aligned — the ISR Special Issue on Generative AI and New Methods of Inquiry explicitly requires that authors document benefits, limitations, risks, and the role of human judgment. This document pre-structures that required reflection.

---

## 1. The Core Problem Statement

### 1.1 Why v1 Failed Operationally

The v1 architecture made one foundational assumption that proved incorrect in practice: that LLM calls are cheap enough to apply to all coded units individually. Running the pipeline on a 40-paper corpus produced 52 abstract-derived chunks and required 52 API calls for coding and another 52 for groundedness verification — 104 LLM calls for a single small corpus run. At Groq free-tier rate limits (~6,000 tokens/minute), this produces ~50 minutes of wall-clock latency and introduces meaningful cost and rate-risk at any scale. The problem is structural, not a tuning issue.

### 1.2 Why v1 Failed Scientifically

Three scientific failures were observed:

**Corpus contamination:** OpenAlex keyword matching on "computational grounded theory" retrieved papers on dementia and clinical trials. The search semantics of "grounded" in medical literature overlap with "grounded theory" without sharing any conceptual space. This is a known limitation of keyword-based academic retrieval, documented in the bibliometric literature (Waltman, 2016; Visser et al., 2021). The v1 system had no mechanism to detect or reject off-topic papers before they entered the embedding and coding stages.

**Groundedness passivity:** The v1 GroundednessAgent verified that a quote existed in a passage and that an LLM judged the code to entail from the passage. This is a one-directional check. It does not ask whether contradicting evidence exists elsewhere in the corpus. A code can pass both checks and still be an epistemically weak interpretation if countervailing passages are present. This matters enormously for GT, where theoretical saturation requires not just confirming evidence but the exhaustion of disconfirming evidence (Glaser & Strauss, 1967; Charmaz, 2006).

**Threshold arbitrariness:** Confidence thresholds in v1 (0.65 for entailment, 0.7 for high-confidence coding) were fixed constants. A fixed threshold assumes a stable probability space across diverse corpora and query types. In practice, LLM confidence scores are distribution-dependent and not calibrated across model versions (Kadavath et al., 2022). Static thresholds introduce arbitrary epistemological decisions that cannot be defended in a research paper.

### 1.3 The Design Target for v2

v2 must satisfy four simultaneous constraints:

1. **Efficiency:** Total LLM calls reduced to approximately 10–20 per full run, regardless of corpus size, by making LLMs responsible only for interpretation and labelling, not for individual-unit analysis.
2. **Corpus quality:** Papers irrelevant to the research query must be identified and removed before any analytical processing begins.
3. **Epistemic calibration:** Groundedness must be a scored, multi-level property — not a binary pass/fail — and must incorporate contrastive evidence.
4. **ISR-reportability:** Every step must be documentable, reproducible, and theoretically justifiable for inclusion in an ISR submission.

---

## 2. Theoretical Foundations

Before the architecture is described, the research grounding for each major component is established. This section is the theoretical backbone.

### 2.1 Computational Grounded Theory

Grounded theory (Glaser & Strauss, 1967; Strauss & Corbin, 1990; Charmaz, 2006) is an inductive methodology for building theory from data through iterative coding and conceptual abstraction. Nelson (2020) formalised the notion of Computational Grounded Theory (CGT) as a three-stage pipeline: (1) pattern detection via computational methods, (2) pattern refinement with close reading, and (3) theory development. This pipeline is the explicit scaffold for the present system. The computational stages (1 and 2) are automated; theory development (stage 3) remains human-driven, consistent with Nelson's original intent.

The key epistemological commitment of GT is groundedness: every theoretical claim must be traceable to specific data instances. This is what distinguishes GT from deductive theory testing. The multi-level groundedness framework in this architecture operationalises that commitment computationally.

### 2.2 SPECTER2 and Domain-Specific Embeddings

Standard sentence embeddings (SBERT, Reimers & Gurevych, 2019) are trained on general-purpose corpora and produce semantically meaningful representations for conversational and short-document text. Academic text, however, has structural properties — citation relationships, disciplinary jargon, argument schemas — that general embeddings fail to capture.

SPECTER (Lo et al., 2020) and its successor SPECTER2 (Singh et al., 2022) address this by training on the Semantic Scholar Open Research Corpus using citation links as a training signal: papers that cite each other are treated as semantically related, producing a representation space where topical proximity in the academic domain corresponds to geometric proximity in embedding space. This is directly relevant: in SPECTER2 space, "computational grounded theory" and "AI qualitative methods" will be closer than "grounded theory" and "grounded (earth/clinical)" because the citation graph encodes disciplinary relationships. This is the technical basis for the corpus quality improvement.

### 2.3 BERTopic

BERTopic (Grootendorst, 2022) is a modular topic modelling framework that combines transformer embeddings with UMAP dimensionality reduction, HDBSCAN density-based clustering, and a class-based TF-IDF (c-TF-IDF) procedure for topic representation. It has been empirically demonstrated to outperform LDA on coherence metrics for short texts and domain-specific corpora (Egger & Yu, 2022).

The key advantage for this system is that BERTopic treats topic modelling as a clustering problem in embedding space, which means it inherits the semantic quality of the underlying embedding model. Using SPECTER2 embeddings as input to BERTopic produces topic clusters that reflect academic discourse structure rather than surface word co-occurrence. BERTopic also natively handles noise (via HDBSCAN's -1 label), outlier reduction, and hierarchical topic merging — all of which are directly relevant to CGT analysis.

Critically, BERTopic is deterministic given a fixed random seed. This is non-negotiable for research reproducibility.

### 2.4 KeyBERT

KeyBERT (Grootendorst, 2020) is a keyword extraction method that uses BERT-family embeddings to find keyphrases in a document that are most semantically similar to the document's embedding. It produces candidate phrases that represent the document's core concepts without requiring an LLM call. In the context of this system, KeyBERT applied to chunks within a BERTopic cluster produces cluster-level keyphrases that can serve as candidate open codes. These require LLM refinement and labelling, not LLM generation from scratch — a fundamentally different and cheaper workflow.

### 2.5 Natural Language Inference for Groundedness

Natural Language Inference (NLI) is the task of determining whether a hypothesis is entailed by, contradicted by, or neutral with respect to a premise (Bowman et al., 2015). Using an NLI model rather than an LLM for groundedness verification has three advantages: it is deterministic, it is calibrated (probability outputs from cross-encoder NLI models are better calibrated than LLM confidence self-reports), and it separates the analytical task from the generative task.

DeBERTa-v3 (He et al., 2021) fine-tuned on the Multi-Genre NLI corpus (Williams et al., 2018) consistently achieves state-of-the-art performance on NLI benchmarks and is publicly available via HuggingFace without API cost. SummaC (Laban et al., 2022) extends NLI to longer document pairs by chunking and aggregating sentence-level NLI scores, making it suitable for passage-length inputs.

For contradiction detection specifically, contrastive NLI — querying a passage as contradicting a hypothesis rather than entailing it — has been used in scientific claim verification (Wadden et al., 2020; the SCIFACT dataset) and provides the technical basis for the epistemic calibration layer in this system.

### 2.6 Dynamic Thresholding

Platt scaling (Platt, 1999) and isotonic regression (Zadrozny & Elkan, 2002) are standard post-hoc calibration methods that transform a model's raw probability scores into well-calibrated probabilities. In the absence of a labelled calibration set (which is unavailable in an unsupervised GT pipeline), distributional thresholding — setting a threshold as mean minus k standard deviations of the observed score distribution — is a principled alternative. This approach is used in anomaly detection literature (Breunig et al., 2000) and is directly applicable here: the system observes the empirical distribution of entailment confidence scores across all codes in a run and sets the threshold adaptively at the first run, rather than using a fixed prior constant.

---

## 3. System Architecture Overview

The v2 pipeline has six stages. Stages 1–3 are largely deterministic. Stage 4 is a hybrid: deterministic clustering with LLM-only at the labelling step. Stage 5 is the novel epistemic calibration layer. Stage 6 is the knowledge graph construction.

```
Query
  │
  ▼
[STAGE 1] Intelligent Query Expansion (1 LLM Call)
  │
  ▼
[STAGE 2] Corpus Ingestion + Relevance Pre-Filtering (Deterministic)
  │
  ▼
[STAGE 3] Embedding + Salience Pre-Filtering (Deterministic)
  │
  ▼
[STAGE 4] BERTopic Coding — Cluster-Level (Few LLM Calls)
  │
  ▼
[STAGE 5] Multi-Level Groundedness Verification (Deterministic NLI)
  │
  ▼
[STAGE 6] Knowledge Graph + Relational Labelling (Few LLM Calls)
  │
  ▼
Outputs: Cluster report, KG, Groundedness scores, Evaluation metrics
```

Total estimated LLM calls per full run: **8–18**, down from 104+ in v1.

---

## 4. Stage 1 — Intelligent Query Expansion

### 4.1 Purpose

Convert a user's research query into a structured retrieval specification that improves corpus precision before any paper is fetched. This eliminates corpus contamination at the source.

### 4.2 Method

One LLM call is made at pipeline initialisation. The prompt asks the model to act as a bibliographic search specialist and produce a structured JSON object containing:

- `include_terms`: canonical academic phrases and synonyms for the target domain
- `exclude_terms`: domain-specific terms that indicate off-topic papers (these are named entity exclusions, not stopwords)
- `adjacent_domains`: neighbouring fields that may contribute relevant methodology papers
- `not_relevant_domains`: fields that share surface vocabulary but are conceptually unrelated

The output is used to construct a compound Boolean query for OpenAlex using the `search` and `filter` parameters. OpenAlex supports `title_and_abstract.search` with Boolean operators. The exclude terms are applied as concept-level filters using OpenAlex's `concepts.display_name` filter, which operates on the AI-assigned concept tags rather than raw text, giving higher precision than keyword exclusion.

### 4.3 Why One Call Is Sufficient

Query expansion is a well-studied retrieval task. The LLM is not performing analysis here — it is performing structured vocabulary mapping, a task that benefits from breadth of training data rather than depth of reasoning. A single call with a structured output schema produces consistent results. Self-consistency is not needed because the output is used as a filter, not as an analytical finding. Errors in query expansion are recoverable: the corpus is shown to the researcher at the human review checkpoint before any analysis begins.

### 4.4 Research Grounding

This approach is analogous to the MeSH term expansion used in medical systematic reviews (Higgins et al., 2019) and to pseudo-relevance feedback in information retrieval (Rocchio, 1971), adapted for LLM-based vocabulary generation. In the IS literature, structured query formulation has been shown to significantly improve literature review coverage and precision (Templier & Paré, 2015).

### 4.5 Limitations

The LLM may not know recent domain-specific terminology (post-training-cutoff terms). The researcher must review the expanded query before the pipeline proceeds — this is not an optional check. Additionally, the Boolean query may still admit some off-topic papers on niche corpora; the relevance pre-filtering in Stage 2 provides a second layer.

---

## 5. Stage 2 — Corpus Ingestion and Relevance Pre-Filtering

### 5.1 Purpose

Fetch papers from OpenAlex, download available full texts from DOAJ, and perform deterministic relevance pre-filtering to remove off-topic papers before any embedding or analysis.

### 5.2 Ingestion

Unchanged from v1: OpenAlex + DOAJ fetching, abstract reconstruction from inverted index, PDF download where available, Supabase write with deduplication. Selection scoring when over 40 results: `0.6 * normalised_citation + 0.4 * normalised_recency`.

### 5.3 Relevance Pre-Filtering — the New Addition

After ingestion, each paper is scored for relevance using a fast deterministic method before any embedding computation occurs. The method is SPECTER2 embedding of the paper's abstract + title, followed by cosine similarity to the embedding of the expanded query string. Papers with similarity below an adaptive threshold (mean − 0.75 × std of the distribution) are flagged as potentially off-topic.

This is a fast operation: SPECTER2 embedding of a title + abstract takes milliseconds. The relevance scores are computed for all papers at once in a single batched embedding call.

Flagged papers are not automatically removed. They are placed in the human review queue with their relevance score and the reason for flagging. The researcher sees them at Human Intervention Point 1. This preserves human oversight while surfacing the problem automatically.

Why SPECTER2 and not a simpler method: BM25 or TF-IDF relevance scoring would match on surface terms, which is precisely the failure mode that produces dementia papers for a CGT query ("grounded" appearing in both). SPECTER2 similarity in the academic embedding space reflects citation-graph proximity, meaning papers from the clinical domain will score low relative to papers from the IS/qualitative methods domain even if they share surface vocabulary.

### 5.4 Human Intervention Point 1

The researcher sees: all 40 papers ranked by relevance score, with flagged papers highlighted. They can exclude papers, add papers, or accept the corpus. This must occur before Stage 3 begins.

### 5.5 Limitations

SPECTER2 relevance scoring assumes the query embedding is a good centroid for the target domain. For very broad or interdisciplinary queries, this may over-filter. The researcher review at HI-1 is the safeguard. Additionally, SPECTER2 may not represent very recent papers well if they cite post-training literature.

---

## 6. Stage 3 — Embedding, Chunking, and Salience Pre-Filtering

### 6.1 Purpose

Convert the confirmed corpus into embedded chunks and reduce the chunk set to the analytically salient subset before any coding begins. This is the primary mechanism for LLM call reduction.

### 6.2 Chunking

Unchanged from v1: `RecursiveCharacterTextSplitter` at 400 tokens with 80-token overlap. Full-text papers use PDF extraction; abstract-only papers use title + abstract + keywords. Each chunk assigned a `passage_id`.

### 6.3 SPECTER2 Embedding

All chunks embedded using `allenai/specter2` in batches of 16. Stored in Supabase pgvector with `embedding_model` column tracking any fallback instances.

### 6.4 Salience Pre-Filtering — TF-IDF + Methodological Density Score

Before coding, each chunk is scored for analytical salience using a composite deterministic score. The purpose is to filter out boilerplate academic text — literature review transitions, acknowledgements, citation clusters, background definitions — that is unlikely to contain codeable conceptual content. The score has two components:

**Component A: TF-IDF Salience.** A corpus-level TF-IDF matrix is fitted on all chunks from the confirmed corpus. Each chunk's salience score is the mean TF-IDF weight of its noun phrases (extracted via a lightweight dependency parser such as spaCy `en_core_web_sm`). Chunks with high TF-IDF salience contain vocabulary that is distinctive to specific papers rather than shared boilerplate. This is computed entirely in-memory with no API calls.

**Component B: Methodological Keyword Density.** A curated list of methodological indicator terms (e.g. "framework", "approach", "finding", "contribution", "model", "theory", "evidence", "analysis", "procedure", "validation") is used to score each chunk by density of these terms. This targets passages that describe research methods, findings, and theoretical contributions — the passages most relevant to GT coding. The list is stored in `config/settings.py` as `METHODOLOGICAL_INDICATORS` and is researcher-adjustable.

The composite salience score is: `S = 0.5 * TF-IDF_score + 0.5 * keyword_density_score`. Chunks in the top 30–40% of salience scores proceed to BERTopic. The exact cutoff is set adaptively at `mean + 0.2 * std` (keeping slightly above-average chunks).

This step alone is expected to reduce the chunk set from ~50 chunks to ~15–20 for a 40-paper abstract-only corpus — the majority of abstract chunks are introduction or conclusion boilerplate that scores low on both components.

### 6.5 Research Grounding

TF-IDF for salience detection in document collections is well-established (Sparck Jones, 1972). The use of methodological keyword density as a secondary salience signal draws from the scientific sentence classification literature, where sentences are labelled by rhetorical function (Teufel & Moens, 2002; Argumentative Zoning). The idea that analytical value concentrates in method and finding sentences, not in background or transition sentences, is standard in automated literature review systems (Marshall & Wallace, 2019).

### 6.6 Limitations

The fixed methodological indicator list is domain-general. For highly domain-specific queries, some domain-specific high-value terms may be absent from the list. Researcher adjustment via `settings.py` is the designed mitigation. TF-IDF salience is also sensitive to corpus size — for very small corpora (< 10 papers), distinctiveness scores will be noisier.

---

## 7. Stage 4 — BERTopic Coding

### 7.1 Purpose

Replace the pattern of one-LLM-call-per-chunk with a cluster-first, label-second workflow. BERTopic groups semantically similar chunks into topics automatically; LLM calls are used only to interpret and label clusters, not to generate codes for individual passages.

### 7.2 BERTopic Configuration

BERTopic is initialised with SPECTER2 as the embedding model (embeddings are already computed in Stage 3 — BERTopic accepts pre-computed embeddings). The internal UMAP and HDBSCAN components are configured to match v1 parameters for comparability:

- UMAP: `n_neighbors=10`, `min_dist=0.1`, `metric='cosine'`, 20D for clustering, 2D for visualisation, `random_state=42`
- HDBSCAN: `min_cluster_size = max(3, int(n_chunks * 0.04))`, `min_samples=2`, `metric='euclidean'` (on UMAP output), `cluster_selection_method='eom'`

BERTopic's topic representation layer uses c-TF-IDF, which computes TF-IDF at the cluster level by treating all documents in a cluster as one meta-document. This produces the top-n keyphrases per topic automatically, without any LLM call.

### 7.3 KeyBERT-Augmented Candidate Code Generation

For each BERTopic cluster, KeyBERT is applied to the concatenated text of all member chunks. KeyBERT extracts keyphrases using the cosine similarity between n-gram embeddings and the cluster's centroid embedding. The top 5 keyphrases per cluster become the candidate codes.

Parameters: `keyphrase_ngram_range=(2, 4)` (targeting the 2–6 word code length requirement), `stop_words='english'`, `use_maxsum=True` (maximum sum diversity — selects keyphrases that are jointly diverse, not just individually high-scoring), `nr_candidates=20`, `top_n=5`.

This generates candidate codes that are: (a) grounded in the actual text of the cluster's member passages, (b) syntactically appropriate for GT codes (noun phrases, 2–4 words), and (c) diverse within the cluster. No LLM call required for this step.

### 7.4 LLM Labelling of Clusters (Not Individual Codes)

After candidate codes are generated for each cluster, one LLM call per cluster is made for refinement and labelling. The prompt provides:

- The cluster's c-TF-IDF top terms (from BERTopic)
- The KeyBERT candidate keyphrases
- A sample of 3–5 representative chunk texts from the cluster

The LLM is asked to: select or refine the best code from the candidates (or propose a better one if none fit), generate the cluster memo, assign a GT phase, and produce the `boundary_note` and `coherence_note`.

This is the critical structural change from v1: **the LLM refines a set of candidate codes it has been given, rather than generating codes from scratch.** The candidate codes produced by KeyBERT are grounded by construction — they are n-grams extracted directly from the text. The LLM's role is interpretive, not generative. This massively reduces both hallucination risk and the number of calls required.

For a corpus producing 8–12 BERTopic clusters, this is 8–12 LLM calls, compared to 52 in v1.

### 7.5 Oversized Cluster Handling

Unchanged from v1: clusters containing more than 35% of all coded units are split using internal UMAP + HDBSCAN with tighter settings, with GMM fallback if a single cluster persists. KeyBERT and LLM labelling are re-applied to sub-clusters.

### 7.6 Outlier Handling

BERTopic's HDBSCAN step assigns noise labels (-1) to outliers. BERTopic additionally offers an `outlier_reduction` step using topic assignment probabilities (c-TF-IDF similarity of the outlier to the nearest topic). In v2, outlier reduction is applied with a minimum probability threshold of 0.20 — outliers with at least 0.20 similarity to any topic are soft-assigned; true noise (below 0.20 for all topics) is retained in `noise_codes`. This is more principled than v1's hard noise labelling.

### 7.7 Research Grounding

BERTopic (Grootendorst, 2022) is the direct citation. The c-TF-IDF procedure is from the same paper. KeyBERT (Grootendorst, 2020) is the direct citation for candidate code extraction. The use of pre-computed domain embeddings as input to BERTopic rather than general-purpose sentence transformers is supported by Egger & Yu (2022), who demonstrate that domain-specific embedding inputs improve BERTopic topic coherence on specialised corpora.

### 7.8 Limitations

BERTopic requires a minimum corpus size to function well — fewer than ~30 codeable chunks will produce unreliable clusters. For abstract-only corpora, this may be a binding constraint. The `min_cluster_size` parameter must be set carefully relative to corpus size. Additionally, c-TF-IDF keyphrases are extractive and may not always produce the most theoretically meaningful code label — this is why the LLM refinement step is retained.

---

## 8. Stage 5 — Multi-Level Groundedness Verification

### 8.1 Purpose

Replace the v1 binary groundedness check with a three-level, scored epistemic verification framework. This is the primary theoretical contribution of this architecture and the most ISR-significant innovation. It operationalises the GT requirement that codes be grounded not just in supporting evidence but in the exhaustion of disconfirming evidence.

### 8.2 The Three-Level Framework

#### Level 1 — Semantic Retrieval Support Score (Deterministic, No API)

For each cluster's representative code and its associated keyphrases, FAISS (Johnson et al., 2019) retrieval is run against the full chunk embedding store to identify the top-k most semantically similar passages from the entire corpus (not just the cluster's member passages). The mean cosine similarity of the top-5 retrieved passages to the cluster centroid is the Semantic Support Score (S).

This measures the breadth of corpus-level support for the code — whether the cluster reflects a recurrent discourse pattern or an isolated phenomenon. A high S indicates the code's conceptual territory appears broadly across the corpus; a low S may indicate a singleton or highly specialised finding.

**Why FAISS:** FAISS is an exact/approximate nearest-neighbour library (Johnson et al., 2019) designed for large-scale embedding retrieval. It is deterministic, runs entirely in-memory or against the Supabase pgvector index, and requires no API calls. For a corpus of 50–500 chunks, exact nearest-neighbour search is fast enough that approximate FAISS is not needed.

#### Level 2 — Entailment Verification Score (Deterministic NLI Model)

For each cluster's representative code and verbatim quote, the entailment relationship between the source passage (premise) and the code (hypothesis) is verified using a cross-encoder NLI model. The model is `cross-encoder/nli-deberta-v3-base` from HuggingFace (He et al., 2021), run locally (no API call, no rate limit).

The cross-encoder architecture processes the premise-hypothesis pair jointly, producing calibrated probability scores for three classes: entailment, neutral, contradiction. The Entailment Score (E) is the entailment class probability.

**Why a cross-encoder over a bi-encoder:** Cross-encoders process premise and hypothesis jointly, attending to inter-token relationships, and produce better-calibrated probability scores for NLI tasks. Bi-encoders (like SBERT similarity) encode premise and hypothesis independently, which loses the interaction signal needed for entailment. For short passage-code pairs, the inference cost of a cross-encoder is negligible.

**Why DeBERTa-v3 over LLM:** LLM confidence scores for entailment are not well-calibrated (Kadavath et al., 2022). DeBERTa-v3-base fine-tuned on MNLI achieves 90.6% accuracy on MNLI (He et al., 2021) and its probability scores are calibrated by the fine-tuning process. Additionally, running this model locally eliminates API dependency and rate-limit risk for the groundedness step — removing the second major source of API calls in v1.

#### Level 3 — Contradiction Search Score (Deterministic NLI + Contrastive Retrieval)

This is the novel contribution. For each cluster's code, the system actively searches for contradicting evidence. Using the same FAISS retrieval, the top-5 passages most dissimilar to the cluster centroid (bottom of the similarity distribution) that are still within a moderate relevance range (cosine similarity between 0.3 and 0.5) are retrieved as candidate contradicting passages. These represent corpus passages that are topically adjacent but semantically divergent — the passages most likely to challenge the code.

For each candidate contradicting passage, the cross-encoder NLI model scores the code as hypothesis against the contradicting passage as premise. The maximum contradiction class probability across all candidate contradicting passages is the Contradiction Score (C).

**The rationale for this step:** Grounded theory explicitly requires negative case analysis — actively seeking data that challenges emerging categories (Charmaz, 2006; Lincoln & Guba, 1985). In practice, most computational implementations of CGT skip this step entirely. The Contradiction Score operationalises negative case analysis computationally. A high C does not mean the code is wrong — it means the code describes a contested or tension-laden area of the discourse, which is itself an analytically important finding.

### 8.3 The Groundedness Score Formula

The composite Groundedness Score per code is:

```
G = α·S + β·E − γ·C
```

Where:
- `S` = Semantic Retrieval Support Score (Level 1), range [0, 1]
- `E` = Entailment Confidence Score (Level 2), range [0, 1]
- `C` = Contradiction Strength Score (Level 3), range [0, 1]
- `α = 0.25`, `β = 0.55`, `γ = 0.20` (default weights — researcher-adjustable in `settings.py`)

The weights are asymmetric: entailment (direct evidence quality) is weighted highest, semantic support (corpus breadth) is second, and the contradiction penalty is a proportionally smaller adjustment, reflecting that even contested codes have analytical value. These weights are stored as `GROUNDEDNESS_ALPHA`, `GROUNDEDNESS_BETA`, `GROUNDEDNESS_GAMMA` in `config/settings.py` and are documented as researcher-adjustable parameters.

A code with G ≥ 0.60 is classified as `verified`. A code with G between 0.40 and 0.60 is classified as `contested` (placed in human review queue with all three scores shown). A code with G < 0.40 is classified as `rejected`. These boundaries are adaptive: the thresholds are computed as percentiles of the observed G distribution for the current run (60th and 30th percentile), not fixed constants.

### 8.4 Epistemic Status Labels

Each code receives not just a `groundedness_status` but an `epistemic_status` label drawn from the score pattern:

| Pattern | Label | Meaning |
|---|---|---|
| High E, Low C, High S | `grounded` | Well-supported, unchallenged, corpus-wide |
| High E, High C, High S | `contested` | Well-supported but challenged — tension present |
| High E, Low C, Low S | `isolated` | Locally supported, not corpus-wide |
| Low E, Low C | `speculative` | Weak evidence, not challenged but not supported |
| Low E, High C | `contradicted` | Actively contradicted by corpus evidence |

These labels are stored in the `codes` table and are surfaced in the cluster memos and research outputs. The `contested` and `contradicted` categories are especially valuable for ISR — they reveal theoretical tension in the literature that the multi-agent system can surface but a human reviewer might miss.

### 8.5 Dynamic Threshold Derivation

All thresholds (the G cutoffs for verified/contested/rejected) are computed from the empirical distribution of the current run. The pipeline first computes all three scores (S, E, C) and the composite G for all codes before making any classification decision. The verified/contested boundary is set at the 60th percentile of G scores; the contested/rejected boundary at the 30th percentile. This means the classification is always relative to the current corpus and run — not to an arbitrary absolute prior.

This is scientifically more defensible than fixed thresholds and can be reported in an ISR paper as: "codes were classified as verified if their composite groundedness score exceeded the 60th percentile of the run-specific score distribution."

### 8.6 Research Grounding

The three-level framework draws directly from the scientific claim verification literature: SCIFACT (Wadden et al., 2020) and FEVER (Thorne et al., 2018) both frame scientific groundedness as a combination of evidence retrieval and NLI-based entailment classification. The addition of contradicting evidence retrieval is analogous to the negative case analysis methodology in qualitative research (Lincoln & Guba, 1985; Charmaz, 2006). The formula G = αS + βE − γC is an original formalisation proposed for this system.

### 8.7 Limitations

The NLI model (`cross-encoder/nli-deberta-v3-base`) is trained on general-domain NLI datasets (MNLI, SNLI). Academic text entailment relationships may differ from the training distribution — e.g., academic hedging ("this may suggest...") produces softer entailment signals than the clean premise-hypothesis pairs in NLI benchmarks. This will produce systematically lower E scores for hedged academic writing and should be reported as a limitation in the research paper.

Contradiction search using bottom-of-similarity-distribution passages is a heuristic. True contradicting evidence may exist in passages that are moderately similar to the code (same topic, opposing argument) rather than dissimilar. This is a known limitation of retrieval-based NLI frameworks that the field has not fully resolved.

---

## 9. Stage 6 — Knowledge Graph Construction

### 9.1 Purpose

Build a Neo4j knowledge graph where nodes are clusters (BERTopic topics with LLM-refined labels) and edges represent named inter-cluster relationships. The graph represents the relational structure of the emerging GT categories.

### 9.2 Changes from v1

The graph construction logic is unchanged: cross-cluster cosine similarity and shared-paper co-occurrence as edge candidacy criteria; LLM calls to label edge relationships. The change is that nodes now carry richer epistemic metadata from the groundedness framework — each node's properties include not just its label and coherence score but its distribution of epistemic statuses (what proportion of its member codes are grounded vs contested vs isolated). This makes the KG a richer analytical artefact.

Additionally, edges between clusters where both clusters have a high proportion of `contested` codes are flagged as `theoretical_tension` edges — these represent areas where the literature itself is in disagreement, a finding of direct relevance to IS theory development.

### 9.3 LLM Calls

As in v1, LLM calls are used to label edge relationships. For 8–12 clusters with ~15–25 candidate edge pairs, this is 15–25 edge labelling calls. However, these calls are structurally different from v1: they receive the epistemic status distribution of each cluster in the prompt, allowing the LLM to produce richer relational labels that reflect not just topical proximity but epistemic structure (e.g., "cluster A challenges assumptions underlying cluster B" when cluster A has high contradiction scores against cluster B's territory).

Total LLM calls for Stage 6: approximately 8–12 (cluster memos, Stage 4) + 4 (relational labels for most distinct cluster pairs, since most pairs will be resolved by similarity threshold rather than LLM labelling) = approximately 12–16 total across stages 4 and 6.

### 9.4 Limitations

Same as v1: Phase 1 RelationalAgent does not perform token-level relation extraction. Edge relationships are derived from cluster-level semantics, not from explicit relational statements in the text. Full NER + RE is Phase 2.

---

## 10. Updated LangGraph Pipeline Wiring

```
START
  │
  ▼
QueryExpansionAgent           [1 LLM call]
  │
  ▼
IngestAgent
  │
  ├── [relevance_flagged_count > 0] → HumanReview-1 (researcher confirms corpus)
  │
  ▼
SensingAgent                  [0 LLM calls — SPECTER2 batch embedding]
  │
  ▼
SalienceFilterAgent           [0 LLM calls — TF-IDF + keyword density, fully deterministic]
  │
  ▼
BERTopicCodingAgent           [n_clusters LLM calls — one per cluster for labelling]
  │
  ▼
GroundednessAgent             [0 LLM calls — DeBERTa NLI + FAISS retrieval, fully deterministic]
  │
  ├── [contested_count > 0] → HumanReview-2 (contested codes presented to researcher)
  │
  ▼
ClusteringAgent               [minimal — BERTopic already clustered; this node computes
  │                            final coherence scores and generates final cluster table]
  │
  ▼
RelationalAgent               [~5-10 LLM calls — edge labelling for distinct cluster pairs]
  │
  ▼
EvaluationAgent               [0 LLM calls — all metric computation is deterministic]
  │
  ▼
END
```

There are no cycles in Phase 1. The pipeline is linear and checkpointable via LangGraph `MemorySaver`.

---

## 11. Updated Configuration — New Parameters

The following parameters are added to `config/settings.py` relative to v1. All v1 parameters remain.

```
# Query Expansion
QUERY_EXPANSION_ENABLED = True
QUERY_EXPANSION_MAX_INCLUDE_TERMS = 8
QUERY_EXPANSION_MAX_EXCLUDE_TERMS = 10

# Relevance Pre-Filtering
RELEVANCE_FILTER_ENABLED = True
RELEVANCE_THRESHOLD_SIGMA = 0.75   # mean - 0.75*std threshold

# Salience Pre-Filtering
SALIENCE_TOP_FRACTION = 0.35       # keep top 35% salient chunks
SALIENCE_TFIDF_WEIGHT = 0.5
SALIENCE_KEYWORD_WEIGHT = 0.5
METHODOLOGICAL_INDICATORS = [...]  # defined in settings.py

# BERTopic
BERTOPIC_NR_TOPICS = "auto"        # let HDBSCAN determine
BERTOPIC_TOP_N_WORDS = 10
BERTOPIC_OUTLIER_MIN_PROBABILITY = 0.20
KEYBERT_NGRAM_RANGE = (2, 4)
KEYBERT_TOP_N = 5
KEYBERT_NR_CANDIDATES = 20

# Groundedness
NLI_MODEL = "cross-encoder/nli-deberta-v3-base"
GROUNDEDNESS_ALPHA = 0.25          # semantic support weight
GROUNDEDNESS_BETA = 0.55           # entailment weight
GROUNDEDNESS_GAMMA = 0.20          # contradiction penalty weight
GROUNDEDNESS_VERIFIED_PERCENTILE = 60
GROUNDEDNESS_REJECTED_PERCENTILE = 30
CONTRADICTION_RETRIEVAL_K = 5
CONTRADICTION_SIM_LOWER = 0.30
CONTRADICTION_SIM_UPPER = 0.50
```

---

## 12. Updated Supabase Schema Additions

The following columns and tables are added relative to v1. All v1 tables remain.

**`codes` table — new columns:**
- `semantic_support_score float` — Level 1 groundedness
- `entailment_score float` — Level 2 groundedness
- `contradiction_score float` — Level 3 groundedness
- `groundedness_score float` — composite G
- `epistemic_status text` — 'grounded', 'contested', 'isolated', 'speculative', 'contradicted'
- `candidate_codes jsonb` — KeyBERT candidates before LLM refinement

**`clusters` table — new columns:**
- `epistemic_distribution jsonb` — `{grounded: n, contested: n, isolated: n, speculative: n, contradicted: n}`
- `bertopic_top_words text[]` — c-TF-IDF top words from BERTopic

**`kg_edges` table — new columns:**
- `is_tension_edge boolean` — true if both clusters have high contested proportions
- `epistemic_note text` — LLM-generated note on epistemic relationship

**`salience_scores` table (new):**
- `passage_id text`, `tfidf_score float`, `keyword_density_score float`, `composite_salience float`, `included boolean`, `run_id text`

**`query_expansions` table (new):**
- `run_id text`, `original_query text`, `include_terms text[]`, `exclude_terms text[]`, `adjacent_domains text[]`, `constructed_query text`, `created_at timestamptz`

---

## 13. Evaluation Module — Updated

The evaluation module retains all v1 metrics and adds two new ones:

**Metric 6 — Epistemic Calibration Score:** The proportion of verified codes where the epistemic status label matches a human annotator's assessment of whether the code is contested or uncontested in the source passage. Computed on the 30-sample spot check. This is the metric that directly validates the novelty of the groundedness framework.

**Metric 7 — Contradiction Recall:** Of the codes flagged as `contested` or `contradicted` by the system, what proportion does the human annotator agree represent genuinely contested territory? This validates the novel Level 3 component specifically.

These two metrics, combined with the existing spot-check accuracy, provide a direct empirical test of the ISR claim: that the multi-level groundedness framework produces more epistemically calibrated analysis than baselines.

---

## 14. ISR Alignment Analysis

The ISR Special Issue requires that GenAI be "constitutive" of the research contribution and that papers document GenAI use with transparency, verification, and limitation analysis. This architecture is designed with those requirements as first-class constraints, not afterthoughts.

**GenAI is constitutive:** The system uses LLM calls not as a convenience but as the interpretive layer that would otherwise require a human analyst. The BERTopic + KeyBERT pipeline produces candidate codes automatically; the LLM refines and contextualises them within GT epistemology. Without the LLM, the output is topics and keywords — useful but not theoretically grounded qualitative codes.

**Transparency:** Every LLM call has a documented purpose, input schema, and output schema. The number of calls is finite and knowable before the run. The system produces a `query_expansions` log, a `salience_scores` table, a `groundedness_log` table, and a `runs` metadata table — all of which constitute the GenAI Use Appendix required by ISR, generated automatically by pipeline execution.

**Verification:** The multi-level groundedness framework is the verification layer. It is structurally separated from the generative layer (BERTopic coding). The LLM generates; the NLI model verifies. The two functions are never conflated.

**Human oversight:** Two mandatory human intervention points. The corpus is human-confirmed before analysis. Contested codes are human-reviewed before finalisation. The human spot-check is part of the evaluation protocol. The system produces human-reviewable artefacts at every stage.

**Limitation documentation:** This document names limitations for each stage. The limitations section of the ISR submission is pre-populated by the design documentation here.

---

## 15. Advantages of v2 over v1

| Dimension | v1 | v2 |
|---|---|---|
| LLM calls per run | ~104 | ~12–18 |
| Corpus contamination | No filter | Query expansion + SPECTER2 relevance filter |
| Groundedness verification | Binary LLM NLI | 3-level scored NLI (DeBERTa, no API) |
| Contradiction handling | None | Active contradiction retrieval + C score |
| Thresholds | Fixed constants | Adaptive percentile-based |
| Epistemic labelling | verified / rejected | 5-level epistemic status |
| Code generation | LLM per chunk | BERTopic + KeyBERT → LLM per cluster |
| Reproducibility | Moderate (LLM variability per chunk) | High (deterministic up to Stage 4, fixed seed) |
| Rate-limit exposure | High (104 Groq calls) | Low (12–18 Groq calls; NLI fully local) |
| ISR appendix | Manual | Auto-generated from pipeline logs |

---

## 16. Limitations of v2

**Minimum corpus size dependency:** BERTopic with HDBSCAN requires sufficient data density to form clusters. For corpora below ~20 salience-filtered chunks, the clustering step may produce few or single clusters. The `min_cluster_size` floor must be set carefully. The system warns if filtered chunk count falls below 25.

**NLI model domain gap:** DeBERTa-v3 is trained on general-domain NLI. Academic hedging, passive constructions, and nominalisations common in IS literature will produce less reliable entailment scores than the training distribution. This is a known limitation of all NLI-based verification systems on scientific text and must be reported as such.

**KeyBERT extractive constraint:** Candidate codes are n-grams extracted from the text. In-vivo codes in the strict GT sense (codes using the data's own language) are well-served by this. But some important analytical codes require abstraction above the text — labelling a pattern, not extracting a phrase. The LLM refinement step is intended to supply this capacity, but extractive constraints on the candidates may anchor the LLM toward surface vocabulary. The `in_vivo` flag in the codes table tracks this.

**Single-query corpus:** v2, like v1, processes one research query per run. Multi-query corpus synthesis is Phase 2. This limits the depth of the GT analysis achievable — rich GT typically involves iterative theoretical sampling across multiple queries.

**Contradiction retrieval heuristic:** The use of similarity dissimilarity as a proxy for contrastive content is an approximation. True rhetorical contradiction in academic text does not always manifest as semantic dissimilarity in embedding space. A paper that directly debates another's claims may have high cosine similarity to it while still contradicting it. Full contradiction detection requires argument-level analysis (Stab & Gurevych, 2017), which is beyond Phase 1 scope.

**Adaptive thresholds are run-specific:** Because thresholds are set from the empirical distribution of each run, they are not directly comparable across runs with different corpora. Cross-run comparisons must use absolute score values, not the percentile-based classifications.

---

## 17. Phase 2 Extensions (Unchanged from v1, with Additions)

All Phase 2 items from v1 remain. Two new Phase 2 items are defined:

**AdvancedGroundednessAgent:** Full argument-level contradiction detection using argumentative zoning (Teufel & Moens, 2002) and structured argumentation graphs. This would replace the heuristic contradiction search in Stage 5, Level 3.

**CalibrationAgent:** Platt scaling calibration of the NLI model's probability outputs using a small domain-specific labelled set (produced by the human spot-check). After the first full run, the 30-sample spot check provides calibration data that can be used to fine-tune the thresholds for subsequent runs on the same domain.

---

## 18. Research References

Bowman, S. R., Angeli, G., Potts, C., & Manning, C. D. (2015). A large annotated corpus for learning natural language inference. *EMNLP 2015*.

Breunig, M. M., Kriegel, H. P., Ng, R. T., & Sander, J. (2000). LOF: identifying density-based local outliers. *ACM SIGMOD 2000*.

Charmaz, K. (2006). *Constructing grounded theory: A practical guide through qualitative analysis*. Sage.

Egger, R., & Yu, J. (2022). A topic modeling comparison between LDA, NMF, Top2Vec, and BERTopic to demystify Twitter posts. *Frontiers in Sociology*.

Glaser, B. G., & Strauss, A. L. (1967). *The discovery of grounded theory*. Aldine.

Grootendorst, M. (2020). KeyBERT: Minimal keyword extraction with BERT. *Zenodo*. https://doi.org/10.5281/zenodo.4461265

Grootendorst, M. (2022). BERTopic: Neural topic modeling with a class-based TF-IDF procedure. *arXiv:2203.05794*.

He, P., Liu, X., Gao, J., & Chen, W. (2021). DeBERTa: Decoding-enhanced BERT with disentangled attention. *ICLR 2021*.

Higgins, J. P. T., Thomas, J., Chandler, J., Cumpston, M., Li, T., Page, M. J., & Welch, V. A. (Eds.) (2019). *Cochrane handbook for systematic reviews of interventions* (6th ed.). Cochrane.

Johnson, J., Douze, M., & Jégou, H. (2019). Billion-scale similarity search with GPUs. *IEEE Transactions on Big Data*.

Kadavath, S., Conerly, T., Askell, A., Henighan, T., Drain, D., Perez, E., ... & Kaplan, J. (2022). Language models (mostly) know what they know. *arXiv:2207.05221*.

Laban, P., Schneider, T., Wu, C. S., & Hearst, M. A. (2022). SummaC: Re-visiting NLI-based models for inconsistency detection in summarization. *TACL*.

Lincoln, Y. S., & Guba, E. G. (1985). *Naturalistic inquiry*. Sage.

Lo, K., Wang, L. L., Neumann, M., Kinney, R., & Weld, D. S. (2020). SPECTER: Document-level representation learning using citation-informed transformers. *ACL 2020*.

Marshall, I. J., & Wallace, B. C. (2019). Toward systematic review automation. *Systematic Reviews*.

Nelson, L. K. (2020). Computational grounded theory: A methodological framework. *Sociological Methods & Research, 49*(1), 3–42.

Platt, J. (1999). Probabilistic outputs for support vector machines. *Advances in Large Margin Classifiers*.

Reimers, N., & Gurevych, I. (2019). Sentence-BERT: Sentence embeddings using Siamese BERT-networks. *EMNLP 2019*.

Rocchio, J. J. (1971). Relevance feedback in information retrieval. In *The SMART retrieval system*. Prentice-Hall.

Singh, M., D'Arcy, M., Cohan, A., Feldman, S., & Lo, K. (2022). SPECTER2: Ultra-light but accurate scientific document embedding. *arXiv:2211.13308*.

Sparck Jones, K. (1972). A statistical interpretation of term specificity and its application in retrieval. *Journal of Documentation, 28*(1), 11–21.

Stab, C., & Gurevych, I. (2017). Parsing argumentation structures in persuasive essays. *Computational Linguistics, 43*(3).

Strauss, A., & Corbin, J. (1990). *Basics of qualitative research*. Sage.

Templier, M., & Paré, G. (2015). A framework for guiding and evaluating literature reviews. *Communications of the Association for Information Systems, 37*(1).

Teufel, S., & Moens, M. (2002). Summarizing scientific articles: Experiments with relevance and rhetorical status. *Computational Linguistics, 28*(4).

Thorne, J., Vlachos, A., Christodoulopoulos, C., & Mittal, A. (2018). FEVER: A large-scale dataset for fact extraction and verification. *NAACL 2018*.

Visser, M., van Eck, N. J., & Waltman, L. (2021). Large-scale comparison of bibliographic data sources. *Quantitative Science Studies*.

Wadden, D., Lin, S., Lo, K., Wang, L. L., van Zuylen, M., Cohan, A., & Hajishirzi, H. (2020). Fact or fiction: Verifying scientific claims. *EMNLP 2020*.

Waltman, L. (2016). A review of the literature on citation impact indicators. *Journal of Informetrics, 10*(2).

Williams, A., Nangia, N., & Bowman, S. R. (2018). A broad-coverage challenge corpus for sentence understanding through inference. *NAACL 2018*.

Zadrozny, B., & Elkan, C. (2002). Transforming classifier scores into accurate multiclass probability estimates. *KDD 2002*.

---

*This document supersedes v1 for all implementation purposes. All v1 agent implementations that conflict with this plan must be updated. All parameters introduced here must be implemented in `config/settings.py` before agent code is written. The references section is a required component of this plan — every method named in the architecture has a citation, and every citation is checkable.*