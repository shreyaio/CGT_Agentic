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
