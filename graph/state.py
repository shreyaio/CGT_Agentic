"""
State definition for the CGT Multi-Agent Pipeline.
Enforces the shared TypedDict schema across all agent nodes and transition edges.
"""

from typing import TypedDict, List, Dict, Optional, Any

class PipelineState(TypedDict):
    # Input
    query: str                        # Research query string
    query_tag: str                    # Short label for this run (used in DB)
    
    # Ingest stage
    papers: List[Dict]                # List of paper metadata dicts from OpenAlex/DOAJ
    paper_ids: List[str]              # Supabase paper IDs after insertion
    
    # Sensing stage
    chunks_embedded: bool             # Flag: embeddings stored in Supabase
    chunk_count: int                  # Total chunks processed
    
    # Coding stage
    codes: List[Dict]                 # List of code dicts: {passage_id, code, quote, reasoning, confidence}
    coding_complete: bool
    
    # Groundedness stage
    verified_codes: List[Dict]        # Codes that passed groundedness check
    rejected_codes: List[Dict]        # Codes that failed — logged, not discarded entirely
    groundedness_complete: bool
    
    # Clustering stage
    clusters: List[Dict]              # Cluster dicts: {cluster_id, label, members, coherence, memo}
    noise_codes: List[Dict]           # Codes HDBSCAN assigned to noise (-1)
    clustering_complete: bool
    
    # Relational stage
    kg_nodes: List[str]               # Cluster IDs written to Neo4j
    kg_edges: List[Dict]              # Edges written: {source, target, relation, confidence}
    relational_complete: bool
    
    # Human review queue
    human_review_queue: List[Dict]    # Items needing human attention
    
    # Pipeline control
    current_stage: str                # For logging and resume
    errors: List[str]                 # Non-fatal errors logged here
    run_id: str                       # Unique ID for this pipeline run
    total_elapsed_seconds: float      # For timing statistics (added for Phase 8 compatibility)
