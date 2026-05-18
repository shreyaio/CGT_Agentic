"""
Inspection and UMAP dimensionality reduction visualization script for SensingAgent outputs.
Queries chunks from Supabase, reduces high-dimensional embeddings to 2D using UMAP,
and saves a stunning academic scatter plot to data/exports/.
"""

import os
import sys
import numpy as np
import matplotlib
matplotlib.use('Agg')  # Force non-interactive Agg backend to avoid Tcl/Tk errors
import matplotlib.pyplot as plt
import seaborn as sns
import umap

# Add root folder to sys.path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from dotenv import load_dotenv
load_dotenv()

from db.supabase_client import get_client
from utils.logging_utils import get_logger
from config import settings

logger = get_logger("test_sensing")

# Reconfigure stdout to support UTF-8 on Windows terminal and prevent charmap encoding crashes
if hasattr(sys.stdout, 'reconfigure'):
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass

def visualize_sensing(run_id: str) -> dict:
    """
    Queries chunks for run_id, applies UMAP 2D reduction,
    and saves a scatter plot of chunk embeddings.
    """
    logger.info(f"Starting Sensing UMAP visualization for run_id: '{run_id}'...")
    
    supabase = get_client()
    try:
        # Fetch chunk details along with the corresponding paper title
        # In Supabase JS or Python, we can do joins or select fields
        response = supabase.table("chunks").select("passage_id, embedding, embedding_model, paper_id").eq("run_id", run_id).execute()
        chunks = response.data
    except Exception as e:
        logger.error(f"Failed to query chunks from Supabase: {str(e)}")
        return {"success": False, "error": str(e)}

    if not chunks:
        logger.warning(f"No chunks found in Supabase for run_id: '{run_id}'")
        return {"success": False, "error": "No chunks found"}

    logger.info(f"Retrieved {len(chunks)} chunks from database.")

    # Parse embeddings and metadata
    embeddings = []
    paper_ids = []
    models = []
    
    for c in chunks:
        emb = c.get("embedding")
        if emb:
            # Parse vector representation
            if isinstance(emb, str):
                # Sometimes pgvector returns string '[0.1, 0.2, ...]'
                emb = [float(x) for x in emb.replace("[", "").replace("]", "").split(",")]
            embeddings.append(emb)
            paper_ids.append(c.get("paper_id", "unknown"))
            models.append(c.get("embedding_model", "specter2"))

    if not embeddings:
        logger.warning("No valid embeddings found in the retrieved chunks.")
        return {"success": False, "error": "No embeddings found"}

    embeddings_arr = np.array(embeddings)
    logger.info(f"Embeddings matrix shape: {embeddings_arr.shape}")

    # Set UMAP parameters from settings
    n_neighbors = getattr(settings, 'UMAP_N_NEIGHBORS', 10)
    min_dist = getattr(settings, 'UMAP_MIN_DIST', 0.1)
    
    # Adjust n_neighbors if total chunks is too small
    if len(embeddings_arr) <= n_neighbors:
        n_neighbors = max(2, len(embeddings_arr) - 1)
        logger.info(f"Adjusted UMAP n_neighbors to {n_neighbors} due to small dataset size.")

    # 1. Apply UMAP Dimensionality Reduction to 2D
    logger.info("Applying UMAP dimensionality reduction...")
    try:
        reducer = umap.UMAP(
            n_neighbors=n_neighbors,
            min_dist=min_dist,
            n_components=2,
            random_state=42
        )
        umap_coords = reducer.fit_transform(embeddings_arr)
        logger.info("UMAP reduction completed successfully.")
    except Exception as e:
        logger.error(f"UMAP dimensionality reduction failed: {str(e)}")
        return {"success": False, "error": str(e)}

    # 2. Plotting (Seaborn & Matplotlib)
    logger.info("Generating UMAP scatter plot...")
    plt.figure(figsize=(10, 8))
    sns.set_theme(style="whitegrid")

    # Map paper IDs to unique colors for visualization
    unique_papers = list(set(paper_ids))
    paper_labels = [f"Paper {unique_papers.index(pid) + 1}" for pid in paper_ids]
    
    # Color mapping
    sns.scatterplot(
        x=umap_coords[:, 0],
        y=umap_coords[:, 1],
        hue=paper_labels,
        style=models,
        palette="tab20",
        alpha=0.8,
        edgecolor="w",
        s=80
    )

    plt.title(f"Sensing Stage: UMAP 2D Projection of Chunk Embeddings\nRun: {run_id}", fontsize=14, fontweight="bold", pad=15)
    plt.xlabel("UMAP Dimension 1", fontsize=12)
    plt.ylabel("UMAP Dimension 2", fontsize=12)
    plt.legend(bbox_to_anchor=(1.05, 1), loc='upper left', borderaxespad=0., ncol=2 if len(unique_papers) > 10 else 1)
    plt.tight_layout()

    # Create export directory
    export_dir = getattr(settings, 'EXPORT_DIR', 'data/exports')
    os.makedirs(export_dir, exist_ok=True)
    plot_path = os.path.join(export_dir, f"sensing_umap_{run_id}.png")
    
    plt.savefig(plot_path, dpi=150, bbox_inches='tight')
    plt.close()
    
    logger.info(f"Saved UMAP visualization to: {plot_path}")
    return {
        "success": True,
        "saved_plot_path": plot_path,
        "total_chunks": len(chunks),
        "unique_papers": len(unique_papers),
        "fallback_count": sum(1 for m in models if m == "fallback_minilm")
    }

if __name__ == "__main__":
    visualize_sensing(run_id="audit_run_phase1")
