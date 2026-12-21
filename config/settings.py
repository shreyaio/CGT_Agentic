"""
Settings and configuration parameters for CGT Multi-Agent Pipeline.
Centralized location for all thresholds, model names, batch sizes, and paths.
"""

# Corpus Ingest
MAX_PAPERS_PER_QUERY = 40
MIN_PAPERS_TO_PROCEED = 10
PAPER_SELECTION_CITATION_WEIGHT = 0.6
PAPER_SELECTION_RECENCY_WEIGHT = 0.4

# Chunking Strategy
CHUNK_SIZE_TOKENS = 400
CHUNK_OVERLAP_TOKENS = 80
MAX_CHUNKS_PER_PAPER = 15  # For full-text papers; all abstract chunks are included

# Embeddings Configuration
# SPECTER2 is citation-trained for academic literature
EMBEDDING_MODEL = "allenai/specter2"
EMBEDDING_FALLBACK_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
EMBEDDING_BATCH_SIZE = 16
EMBEDDING_DIM = 768

# Toggle local vs. HuggingFace Inference API for SPECTER2
# True: loads model locally via sentence-transformers (good for local reproducibility)
# False: calls HuggingFace Inference API (good for saving local memory/compute)
SPECTER2_USE_LOCAL = True

# LLM Configuration (Groq API)
LLM_MODEL = "llama-3.3-70b-versatile"
LLM_FALLBACK_MODELS = ["llama-3.1-70b-versatile", "mixtral-8x7b-32768"]
LLM_TEMPERATURE_CODING = 0.3
LLM_TEMPERATURE_VARIATION = [0.3, 0.5, 0.7]  # Used in self-consistency checks
LLM_MAX_TOKENS = 512
CODING_BATCH_SIZE = 10
CODING_BATCH_DELAY_SECONDS = 65

# Coding Thresholds
CODING_CONFIDENCE_HIGH = 0.7       # Accept code on first call if confidence is >= this
CODING_CONFIDENCE_MEDIUM_LOW = 0.4  # Run self-consistency if confidence is in [0.4, 0.7)
CODING_CONFIDENCE_REJECT = 0.4     # Flag for human review if confidence is < this

# Groundedness Check thresholds
GROUNDEDNESS_QUOTE_FUZZY_THRESHOLD = 0.85
GROUNDEDNESS_ENTAILMENT_THRESHOLD = 0.65
GROUNDEDNESS_PASS_RATE_WARNING = 0.60  # Warn the researcher if pass rate drops below this

# Clustering settings (UMAP + HDBSCAN + GMM)
UMAP_N_NEIGHBORS = 10
UMAP_MIN_DIST = 0.1
UMAP_HIGH_DIM = 20
UMAP_LOW_DIM = 2
HDBSCAN_MIN_CLUSTER_SIZE_FRACTION = 0.04  # Minimum cluster size as a fraction of total codes
HDBSCAN_MIN_CLUSTER_SIZE_FLOOR = 3
HDBSCAN_MIN_SAMPLES = 2
CLUSTER_COHERENCE_WARNING_THRESHOLD = 0.45
MAX_CLUSTER_SIZE_FRACTION = 0.35  # Trigger sub-clustering split if a single cluster contains > 35% of codes
NOISE_RATE_WARNING = 0.30         # Warn if > 30% of codes are assigned to noise (-1)

# Knowledge Graph settings (Neo4j AuraDB)
KG_EDGE_CROSS_SIMILARITY_THRESHOLD = 0.35
KG_EDGE_CONFIDENCE_WARNING = 0.50
KG_SHARED_PAPER_EDGE_MIN = 2

# Human Loop configuration
HUMAN_QUEUE_PAUSE_THRESHOLD = 10  # Pause the pipeline if the queue length exceeds this value

# Environment & Logging
LOG_LEVEL = "INFO"
EXPORT_DIR = "data/exports"
FULLTEXT_DIR = "data/fulltext"

# ─── V2: QUERY EXPANSION ─────────────────────────────────────────────
QUERY_EXPANSION_ENABLED = True
QUERY_EXPANSION_MAX_INCLUDE_TERMS = 8
QUERY_EXPANSION_MAX_EXCLUDE_TERMS = 10

# ─── V2: RELEVANCE PRE-FILTERING ─────────────────────────────────────
RELEVANCE_FILTER_ENABLED = True
RELEVANCE_FILTER_PERCENTILE = 20  # papers below the 20th percentile of corpus relevance scores are flagged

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
KEYBERT_HIGH_COHERENCE_THRESHOLD = 0.60  # above this, use MMR (representative); below, use MaxSum (diverse)
MIN_CLUSTER_COUNT = 3        # below this, attempt salience threshold relaxation

# ─── V2: GROUNDEDNESS (NLI-BASED) ────────────────────────────────────
NLI_MODEL = "cross-encoder/nli-deberta-v3-base"
NLI_MODEL_LOCAL_CACHE = True
GROUNDEDNESS_ALPHA = 0.30   # joint support-entailment weight (S × E product)
GROUNDEDNESS_BETA  = 0.45   # direct entailment weight
GROUNDEDNESS_GAMMA = 0.25   # contradiction penalty weight
GROUNDEDNESS_VERIFIED_PERCENTILE = 60
GROUNDEDNESS_REJECTED_PERCENTILE = 30
CONTRADICTION_RETRIEVAL_K = 5
CONTRADICTION_SIM_LOWER = 0.30
CONTRADICTION_SIM_UPPER = 0.50
CONTRADICTION_NEUTRAL_GATE = 0.50  # passages where neutral probability >= this are excluded from contradiction scoring

# Groundedness weight validation — catches misconfiguration before a run starts
assert GROUNDEDNESS_ALPHA + GROUNDEDNESS_BETA <= 1.0, \
    "GROUNDEDNESS_ALPHA + GROUNDEDNESS_BETA must be ≤ 1.0 to keep G in a bounded range"
assert GROUNDEDNESS_GAMMA <= GROUNDEDNESS_BETA, \
    "GROUNDEDNESS_GAMMA should not exceed GROUNDEDNESS_BETA — contradiction penalty should not outweigh direct evidence"

# ─── V2: KNOWLEDGE GRAPH ─────────────────────────────────────────────
KG_RELATION_TYPES = [
    "SUPPORTS",           # cluster A provides evidence supporting cluster B's claims
    "CHALLENGES",         # cluster A questions or contradicts cluster B's assumptions
    "EXTENDS",            # cluster A builds incrementally on cluster B's framework
    "INSTANTIATES",       # cluster A is a specific case or application of cluster B
    "ENABLES",            # cluster A is a prerequisite or methodological foundation for cluster B
]

# ─── V2: OUTPUTS + FULLTEXT ──────────────────────────────────────────
OUTPUTS_DIR = "outputs"
FULLTEXT_SOURCES = ["doaj", "unpaywall", "oa_url"]

# ─── V2: OBSERVABILITY ───────────────────────────────────────────────
LIVE_PROGRESS = True  # set False to disable rich live display in CI/batch runs
