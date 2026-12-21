# CGT Multi-Agent Pipeline — v2 Fixes Patch
## Targeted Improvements to `implementation-plan-v2.md`

**Author:** Shreya Shah, SPIT — May 2026
**References:** `implementation-plan-v2.md` (the document these fixes patch), `architecture-workflow-plan-v2.md` (SSOT)
**Purpose:** Surgical fixes to specific sections of the v2 implementation plan. These are applied on top of the fully implemented v2 pipeline — no new agents, no new files, zero additional API calls.
**Scope:** 6 targeted changes across Phases 3, 6, 7, 8, and 10.

---

## How to Apply These Fixes

Each fix below references the exact Phase and Section from `implementation-plan-v2.md` that it modifies. Read the fix, locate the corresponding section in the implementation plan, and apply the specified delta. Where a fix modifies `config/settings.py`, append the new constant to the existing v2 settings block for that section. Do not touch anything not mentioned.

---

## Fix 1 — Phase 3, Section 3.2: Relevance Threshold Formula

**File:** `agents/ingest_agent.py`  
**Problem:** The formula `mean - 0.75 * std` assumes a symmetric score distribution. SPECTER2 cosine similarity distributions on academic corpora are left-skewed — the tail of irrelevant papers pulls the mean down, making the threshold either too aggressive or too lenient depending on corpus composition. The current formula will behave inconsistently across different queries.

**Change:** Replace the adaptive threshold line inside `score_relevance` with a percentile-based cut.

**Delta — replace this line in `score_relevance`:**
```python
# OLD
threshold = scores.mean() - RELEVANCE_THRESHOLD_SIGMA * scores.std()
```
```python
# NEW
threshold = np.percentile(scores, RELEVANCE_FILTER_PERCENTILE)
```

**Delta — replace this constant in `config/settings.py` (v2 RELEVANCE PRE-FILTERING block):**
```python
# OLD
RELEVANCE_THRESHOLD_SIGMA = 0.75  # papers below mean - sigma*std are flagged

# NEW
RELEVANCE_FILTER_PERCENTILE = 20  # papers below the 20th percentile of corpus relevance scores are flagged
```

**Why this is better:** Distribution-agnostic. Consistently flags the bottom 20% of papers regardless of corpus shape. Directly parallels how groundedness thresholds are handled in Stage 5 — percentile-based classification is already the established pattern in this codebase. More defensible in an ISR methods section: *"papers scoring below the 20th percentile of corpus-level semantic relevance were flagged for human review."*

**Also change:** The observability output in `stage_complete` for Stage 2. Update the metric label from `"relevance_threshold"` to `"relevance_percentile_cutoff"` and report the computed threshold value alongside the percentile. No schema changes required — `specter2_relevance_score` and `relevance_flagged` columns are unchanged.

---

**Audit delta** (append to Phase 3 audit checks):

8. `relevance_flagged` papers consistently represent the lowest-scoring 20% of the corpus — verify by sorting `papers` by `specter2_relevance_score` and confirming all flagged papers are in the bottom quintile — PASS/FAIL

**Gate remains:** 5/6 original checks, plus this check is informational.

---

## Fix 2 — Phase 6, Section 6.2: KeyBERT Diversity Mode Conditional on Cluster Coherence

**File:** `agents/bertopic_coding_agent.py`  
**Problem:** Step 4c unconditionally uses `use_maxsum=True` for all clusters. MaxSum selects keyphrases that are jointly as diverse as possible — correct for diffuse clusters where the concept space is broad and you want full coverage, but wrong for tight, coherent clusters where the top phrases should be the most *representative*, not the most mutually different. On tight clusters, MaxSum produces candidate codes that span the cluster's periphery rather than its centre, which anchors the LLM labelling prompt toward outlier vocabulary.

**Change:** Make the KeyBERT diversity mode conditional on each cluster's coherence. Coherence per cluster is available immediately after BERTopic runs — it is the mean pairwise cosine similarity of member embeddings, computed inline.

**Delta — replace the KeyBERT extraction block in Step 4c:**
```python
# OLD
keyphrases = kw_model.extract_keywords(
    cluster_text,
    keyphrase_ngram_range=KEYBERT_NGRAM_RANGE,
    use_maxsum=True,
    nr_candidates=KEYBERT_NR_CANDIDATES,
    top_n=KEYBERT_TOP_N
)
```
```python
# NEW
cluster_embeddings = embeddings[cluster_member_indices]
pairwise_sims = cosine_similarity(cluster_embeddings)
np.fill_diagonal(pairwise_sims, 0)
coherence = float(pairwise_sims.mean())

if coherence >= KEYBERT_HIGH_COHERENCE_THRESHOLD:
    # Tight cluster: prioritise the most representative phrases
    keyphrases = kw_model.extract_keywords(
        cluster_text,
        keyphrase_ngram_range=KEYBERT_NGRAM_RANGE,
        use_mmr=True, diversity=0.3,
        nr_candidates=KEYBERT_NR_CANDIDATES,
        top_n=KEYBERT_TOP_N
    )
else:
    # Diffuse cluster: maximise coverage across the concept space
    keyphrases = kw_model.extract_keywords(
        cluster_text,
        keyphrase_ngram_range=KEYBERT_NGRAM_RANGE,
        use_maxsum=True,
        nr_candidates=KEYBERT_NR_CANDIDATES,
        top_n=KEYBERT_TOP_N
    )
```

**Delta — add to `config/settings.py` (v2 BERTOPIC + KEYBERT block):**
```python
KEYBERT_HIGH_COHERENCE_THRESHOLD = 0.60  # above this, use MMR (representative); below, use MaxSum (diverse)
```

**Note:** `cluster_member_indices` is already available in the cluster iteration loop — it is the list of chunk indices belonging to the current BERTopic topic. `cosine_similarity` is already imported via sklearn for the relevance scoring step. No new imports required.

**Why this is better:** Tight clusters get candidate codes that sit at their semantic centre — the LLM receives a prompt grounded in the cluster's core vocabulary, producing more precise and defensible codes. Diffuse clusters get broad coverage, preserving the existing behaviour. The coherence value computed here is also available for Step 4f — pass it directly into the `clusters` table write so the `_finalise_clusters` step in Phase 8 does not need to recompute it.

---

**Audit delta** (append to Phase 6 audit checks):

7. Clusters with coherence ≥ 0.60 used MMR; clusters below used MaxSum — verify by logging `coherence` and `keybert_mode` per cluster in `stage_complete` metrics — PASS/FAIL (informational, not blocking)

---

## Fix 3 — Phase 7, Section 7.1: Contradiction Relevance Gate

**File:** `agents/groundedness_agent_v2.py`  
**Problem:** Step 5c runs the DeBERTa cross-encoder on every passage retrieved by `search_in_sim_range`. Some of these passages are topically adjacent but semantically unengaged with the hypothesis — they have nothing to say for or against the code, they are simply from a nearby region of the embedding space. Running NLI on them produces mostly Neutral scores, but their contradiction probability (however small) still influences `C = max(contradiction scores)`. Even a noise-level contradiction score of 0.15–0.20 on an unrelated passage can unnecessarily penalise a genuinely grounded code.

**Change:** Add a relevance gate before accepting a candidate passage's contradiction score. Only count passages where the NLI model is actually *engaged* with the hypothesis — defined as the neutral probability being below a threshold. A passage that is overwhelmingly neutral has nothing to contribute to the contradiction score.

**Delta — replace the contradiction score computation in Step 5c:**
```python
# OLD
for candidate_text in candidate_passages:
    nli_result = score_entailment(candidate_text, code)
    contradiction_scores.append(nli_result["contradiction"])
C = max(contradiction_scores) if contradiction_scores else 0.0
```
```python
# NEW
engaged_contradiction_scores = []
for candidate_text in candidate_passages:
    nli_result = score_entailment(candidate_text, code)
    # Only count this passage if the model is engaged — i.e., not predominantly neutral
    if nli_result["neutral"] < CONTRADICTION_NEUTRAL_GATE:
        engaged_contradiction_scores.append(nli_result["contradiction"])
C = max(engaged_contradiction_scores) if engaged_contradiction_scores else 0.0
```

**Delta — add to `config/settings.py` (v2 GROUNDEDNESS block):**
```python
CONTRADICTION_NEUTRAL_GATE = 0.50  # passages where neutral probability >= this are excluded from contradiction scoring
```

**Why this is better:** A passage where the NLI model assigns neutral ≥ 0.50 is a passage about which the model cannot decide whether it supports or contradicts the hypothesis — it is essentially uninformative. Excluding such passages from `C` ensures that the Contradiction Score reflects *genuine* semantic opposition, not retrieval noise. This directly reduces false-positive `contested` and `contradicted` epistemic labels, making those labels more meaningful when they do appear — which is the core claim of the novel Level 3 contribution.

**Note:** The gate does not prevent legitimate contradiction from being detected. A passage that genuinely contradicts a code will have a low neutral probability (the model's probability mass will be on the contradiction class), so it passes the gate. Only passages that are semantically indifferent to the hypothesis are excluded.

---

## Fix 4 — Phase 7, Section 7.1: Composite Groundedness Formula

**File:** `agents/groundedness_agent_v2.py`  
**Problem:** The formula `G = α·S + β·E − γ·C` (Step 5c, composite) treats semantic support and entailment as fully independent additive terms. A code can have high S (appears broadly across the corpus) while having low E (the NLI model does not find the specific hypothesis entailed by the source passage). The additive formula assigns such a code `G ≈ α·high`, which can push it above the verified threshold on semantic support alone — even though the direct textual evidence for the code is weak. This is epistemically incorrect: broad corpus presence without direct entailment support is not groundedness.

**Change:** Replace the additive formula with one that requires *both* support and entailment to be strong for G to be high.

**Delta — replace the composite formula line in Step 5c:**
```python
# OLD
G = GROUNDEDNESS_ALPHA * S + GROUNDEDNESS_BETA * E - GROUNDEDNESS_GAMMA * C
```
```python
# NEW
G = GROUNDEDNESS_ALPHA * (S * E) + GROUNDEDNESS_BETA * E - GROUNDEDNESS_GAMMA * C
```

**Delta — update constants in `config/settings.py` (v2 GROUNDEDNESS block):**
```python
# OLD
GROUNDEDNESS_ALPHA = 0.25   # semantic support weight
GROUNDEDNESS_BETA  = 0.55   # entailment weight
GROUNDEDNESS_GAMMA = 0.20   # contradiction penalty weight

# NEW
GROUNDEDNESS_ALPHA = 0.30   # joint support-entailment weight (S × E product)
GROUNDEDNESS_BETA  = 0.45   # direct entailment weight
GROUNDEDNESS_GAMMA = 0.25   # contradiction penalty weight
```

**Delta — add startup validation in `config/settings.py` (append after the groundedness constants):**
```python
# Groundedness weight validation — catches misconfiguration before a run starts
assert GROUNDEDNESS_ALPHA + GROUNDEDNESS_BETA <= 1.0, \
    "GROUNDEDNESS_ALPHA + GROUNDEDNESS_BETA must be ≤ 1.0 to keep G in a bounded range"
assert GROUNDEDNESS_GAMMA <= GROUNDEDNESS_BETA, \
    "GROUNDEDNESS_GAMMA should not exceed GROUNDEDNESS_BETA — contradiction penalty should not outweigh direct evidence"
```

**Why this is better:** The product `S × E` is only high when *both* corpus-wide support and direct passage-level entailment are present simultaneously — the correct epistemological condition for a well-grounded code. A code that is topically widespread but weakly entailed (e.g. a keyphrase that appears frequently but the NLI model finds only loosely related to the specific code claim) gets `S × E ≈ high × low ≈ low`, deflating its G appropriately. The weights are rebalanced to keep the formula's total contribution to G well-bounded across the [0,1] range.

**Example impact:** A code with S=0.8, E=0.4, C=0.1:
- Old formula: `G = 0.25·0.8 + 0.55·0.4 − 0.20·0.1 = 0.20 + 0.22 − 0.02 = 0.40` → borderline contested
- New formula: `G = 0.30·(0.8×0.4) + 0.45·0.4 − 0.25·0.1 = 0.096 + 0.18 − 0.025 = 0.251` → correctly rejected

**No schema changes required.** `groundedness_score` still stores the composite G value; only the computation changes.

---

**Audit delta** (replace Phase 7 audit check 1):

1. All codes in `codes` table have `groundedness_score` populated, and scores are in [0.0, 1.0] range — verify `min(groundedness_score) >= 0` and `max(groundedness_score) <= 1.0` — PASS/FAIL

---

## Fix 5 — Phase 8, Section 8.2: Closed KG Relationship Taxonomy

**File:** `prompts/relational_prompts.py`  
**Problem:** The edge-labelling prompt currently allows the LLM to generate free-text relationship labels. Across different runs and different LLM temperature samples, this produces semantically equivalent but lexically inconsistent labels — "extends", "builds on", "draws from", "is grounded in" all mean the same thing but are stored as different edge types in Neo4j. The graph becomes un-queryable for relationship patterns across runs. The `is_tension_edge` logic is also harder to validate when relationship labels are free-form.

**Change:** Provide a closed taxonomy in the edge-labelling prompt. The LLM must select from this list. Add the taxonomy to `settings.py` so it is a documented, researcher-adjustable parameter.

**Delta — add to `config/settings.py` (append a new block after the v2 GROUNDEDNESS block):**
```python
# ─── V2: KNOWLEDGE GRAPH ─────────────────────────────────────────────
KG_RELATION_TYPES = [
    "SUPPORTS",           # cluster A provides evidence supporting cluster B's claims
    "CHALLENGES",         # cluster A questions or contradicts cluster B's assumptions
    "EXTENDS",            # cluster A builds incrementally on cluster B's framework
    "INSTANTIATES",       # cluster A is a specific case or application of cluster B
    "CONTRASTS_WITH",     # cluster A and B address the same phenomenon from opposing perspectives
    "ENABLES",            # cluster A is a prerequisite or methodological foundation for cluster B
    "THEORETICAL_TENSION" # cluster A and B represent an unresolved debate in the literature
]
```

**Delta — modify the edge-labelling prompt in `prompts/relational_prompts.py`:**

In the existing edge-labelling `ChatPromptTemplate`, replace the free-form relationship instruction with:

```
You must select the relationship type from this fixed list:
{relation_types}

Select the single best-fitting type. If none fit precisely, select the closest and note the mismatch in 'relation_note'.
```

And update the expected output schema to:
```json
{
  "relationship": "<one of the types from the list above>",
  "relation_note": "one sentence explaining why this type was chosen, or noting any mismatch",
  "strength": 0.0–1.0,
  "tension_note": "<only present if is_tension_edge is true>"
}
```

**Delta — in `agents/relational_agent.py` (Section 8.2 modification):**

When building the prompt context for each cluster pair, format `KG_RELATION_TYPES` as a newline-separated string and pass it as `relation_types` to the prompt template. The `relationship` field from the LLM response is validated against `KG_RELATION_TYPES` before writing to Neo4j — if the LLM returns something outside the list (rare, but possible), default to `"EXTENDS"` and log a warning.

```python
from config.settings import KG_RELATION_TYPES

# Validate LLM response before Neo4j write
relationship = parsed_response.get("relationship", "EXTENDS")
if relationship not in KG_RELATION_TYPES:
    logger.warning(f"LLM returned out-of-taxonomy relationship '{relationship}' — defaulting to EXTENDS")
    relationship = "EXTENDS"
```

**Why this is better:** Neo4j graph queries become consistent and reusable. `MATCH (a)-[:THEORETICAL_TENSION]->(b)` now reliably finds all tension edges across any run. The `THEORETICAL_TENSION` type directly maps to `is_tension_edge=True` — the two can be kept in sync trivially. No additional LLM calls; the existing edge-labelling call now produces structured output.

---

**Audit delta** (append to Phase 8 audit checks):

6. All Neo4j edges have a `relationship` type from `KG_RELATION_TYPES` — query `MATCH ()-[r]->() RETURN DISTINCT type(r)` and verify all types are in the taxonomy — PASS/FAIL

**Gate update:** 5/6 original checks remain; this is the 6th check. Gate becomes 5/6.

---

## Fix 6 — Phase 10, Section 10.1: Low-Cluster Recovery Edge in LangGraph

**File:** `graph/pipeline.py`  
**Problem:** The current pipeline graph has a single edge from `bertopic_coding` to `groundedness_v2`. If BERTopic produces fewer than 3 clusters (which can happen on small or homogeneous corpora after salience filtering), the pipeline proceeds silently with inadequate cluster structure. Stage 5 and Stage 6 receive thin input and produce thin output with no indication to the researcher that the analysis is structurally limited. The error only surfaces in the final cluster report.

**Change:** Add a conditional edge after `bertopic_coding` that detects a low-cluster condition and routes to a salience threshold relaxation before retrying. The recovery logic is a state mutation — it loosens the salience cutoff and re-runs `salience_filter_agent` and `sensing_agent` once. No new agent. If the second pass still yields < 3 clusters, proceed anyway with a `LOW_CLUSTER_WARNING` flag in state.

**Delta — add to `graph/state.py` (PipelineState v2 additions block):**
```python
low_cluster_warning: bool    # set True if BERTopic produced < MIN_CLUSTER_COUNT clusters
salience_retry_attempted: bool  # set True after one relaxation attempt — prevents infinite loop
```

**Delta — add to `config/settings.py` (v2 BERTOPIC + KEYBERT block):**
```python
MIN_CLUSTER_COUNT = 3        # below this, attempt salience threshold relaxation
```

**Delta — add a router function and conditional edge in `graph/pipeline.py`:**

```python
def _cluster_count_router(state: PipelineState) -> str:
    """Route to recovery if BERTopic yielded too few clusters and no retry has been attempted."""
    n_clusters = len(set(t["topic_id"] for t in state.get("bertopic_clusters", [])) - {-1})
    if n_clusters < MIN_CLUSTER_COUNT and not state.get("salience_retry_attempted", False):
        return "salience_retry"
    if n_clusters < MIN_CLUSTER_COUNT:
        # Second pass also failed — flag and continue
        state["low_cluster_warning"] = True
    return "groundedness_v2"
```

**Delta — add a minimal salience retry node in `graph/pipeline.py` (not a new file — inline node):**

```python
def _salience_retry_node(state: PipelineState) -> PipelineState:
    """
    Relaxes the salience cutoff by shifting the threshold from mean+0.2*std to mean-0.1*std,
    then re-runs salience filtering and sensing. One attempt only.
    """
    import config.settings as s
    s.SALIENCE_TOP_FRACTION = s.SALIENCE_TOP_FRACTION + 0.15  # expand retained fraction
    state["salience_retry_attempted"] = True
    logger.info("Low cluster count detected — relaxing salience threshold and retrying.")
    state = salience_filter_agent(state)
    state = sensing_agent(state)
    return state
```

**Delta — wire into the graph (replace the direct edge from `bertopic_coding` to `groundedness_v2`):**

```python
# OLD
workflow.add_edge("bertopic_coding", "groundedness_v2")

# NEW
workflow.add_node("salience_retry", _salience_retry_node)
workflow.add_conditional_edges(
    "bertopic_coding",
    _cluster_count_router,
    {
        "salience_retry": "salience_retry",
        "groundedness_v2": "groundedness_v2"
    }
)
workflow.add_edge("salience_retry", "bertopic_coding")
```

**Delta — in `utils/observability.py`, add a warning banner displayed at pipeline end when `low_cluster_warning` is True:**

```python
def warn_low_clusters(n_clusters: int, run_id: str):
    """Print a visible warning when cluster count is below MIN_CLUSTER_COUNT."""
    from rich.panel import Panel
    from rich.console import Console
    Console().print(Panel(
        f"[bold yellow]⚠ LOW CLUSTER WARNING[/bold yellow]\n"
        f"BERTopic produced only {n_clusters} cluster(s) after salience relaxation.\n"
        f"Analysis may lack structural depth. Consider expanding corpus or adjusting query.",
        border_style="yellow"
    ))
```

Call `warn_low_clusters` in `isr_export_node` if `state.get("low_cluster_warning")` is True. Also write it to `outputs/{run_id}/logs/pipeline_{run_id}.log`.

**Why this is better:** Small corpora are a real constraint for abstract-only runs. Instead of silently producing a degenerate analysis, the pipeline makes one principled recovery attempt (expanding the retained chunk set) and transparently reports the outcome either way. The researcher sees the warning before the results are used. The loop is bounded — `salience_retry_attempted` prevents more than one retry. No new agent file, no new API calls.

---

**Audit delta** (add to Phase 10 final audit):

9. With `--max-papers 3 --auto-accept`, verify either: (a) recovery routing fires and `salience_retry_attempted=True` in state, or (b) `low_cluster_warning=True` is set and warning banner appears in terminal — PASS/FAIL

**Gate update:** Phase 10 gate becomes 8/9 (adds this check; prior gate was 7/8).

---

## Summary of Fixes

| Fix | Phase | File(s) | Impact | API calls added |
|---|---|---|---|---|
| 1 — Percentile relevance threshold | 3 | `ingest_agent.py`, `settings.py` | Stable relevance filtering across corpus shapes | 0 |
| 2 — KeyBERT coherence-conditional diversity | 6 | `bertopic_coding_agent.py`, `settings.py` | Better candidate codes for tight clusters | 0 |
| 3 — Contradiction relevance gate | 7 | `groundedness_agent_v2.py`, `settings.py` | Removes false-positive contradiction signals | 0 |
| 4 — Multiplicative groundedness formula | 7 | `groundedness_agent_v2.py`, `settings.py` | Correctly penalises high-support/low-entailment codes | 0 |
| 5 — Closed KG relationship taxonomy | 8 | `relational_agent.py`, `relational_prompts.py`, `settings.py` | Consistent, queryable graph edges across runs | 0 |
| 6 — Low-cluster recovery edge | 10 | `pipeline.py`, `observability.py`, `state.py`, `settings.py` | Prevents silent degenerate analysis on small corpora | 0 |

**Apply in order.** Fixes 3 and 4 both modify `groundedness_agent_v2.py` — apply Fix 3 first (contradiction retrieval loop), then Fix 4 (composite formula). All other fixes are in independent files and can be applied in any order.

---

*This patch document references `implementation-plan-v2.md` section numbering throughout. All architectural justifications remain in `architecture-workflow-plan-v2.md`. No agent is added. No phase is added. All six fixes are zero-cost in terms of API calls and are backward-compatible with the existing v2 schema and state structure.*