"""
Inspection and UMAP visualization script for ClusteringAgent categories.
"""

import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns
import numpy as np
from scipy.cluster.hierarchy import linkage, dendrogram
from sklearn.metrics.pairwise import cosine_similarity
from db.supabase_client import get_client
from utils.logging_utils import get_logger
from config import settings

logger = get_logger("test_clustering")

def run_clustering_inspection(run_id: str = "audit_run_phase2"):
    """
    Retrieves clusters and codes, prints a summary report,
    generates a 2D UMAP scatter plot, a coherence bar chart, and a centroid dendrogram.
    """
    logger.info(f"Starting Clustering Agent inspection for run_id: '{run_id}'...")
    
    supabase = get_client()
    try:
        # Fetch clusters
        clusters_resp = supabase.table("clusters").select("*").eq("run_id", run_id).execute()
        clusters = clusters_resp.data

        # Fetch codes
        codes_resp = supabase.table("codes").select("*").eq("run_id", run_id).execute()
        codes = codes_resp.data
    except Exception as e:
        logger.error(f"Failed to query Supabase tables: {str(e)}")
        return False

    if not clusters:
        logger.warning("No categories found in Supabase clusters table for this run.")
        return False

    logger.info(f"Retrieved {len(clusters)} categories and {len(codes)} codes.")

    # 1. Print console summary table
    logger.info("--- Category Summary Table ---")
    for cl in sorted(clusters, key=lambda x: x.get("coherence_score", 0.0), reverse=True):
        memo = cl.get("memo", {})
        print(f"» Category '{cl['cluster_label']}' (Index: {cl['cluster_index']})")
        print(f"  Size: {cl['member_count']} codes | Coherence: {cl['coherence_score']:.3f} | Flagged Review: {cl['flagged_for_review']}")
        print(f"  Representative Code: '{cl['representative_code']}'")
        print(f"  Key Themes: {cl['key_themes']}")
        print(f"  Purpose: {memo.get('purpose', '')}\n")

    # 2. Map coordinates and colors for UMAP scatter plot
    # Verified codes that are not noise should have 2D coordinates
    # Let's extract passage embeddings for UMAP 2D if not already saved, or perform a quick 2D projection
    passage_ids = [c["passage_id"] for c in codes if c.get("groundedness_status") == "verified"]
    if not passage_ids:
        logger.warning("No verified codes available for plotting.")
        return False

    try:
        chunks_resp = supabase.table("chunks").select("passage_id, embedding").in_("passage_id", passage_ids).execute()
        embedding_map = {}
        for ch in chunks_resp.data:
            emb = ch.get("embedding")
            if emb:
                if isinstance(emb, str):
                    emb = [float(x) for x in emb.strip("[]").split(",")]
                embedding_map[ch["passage_id"]] = emb
    except Exception as e:
        logger.error(f"Could not load chunk embeddings for plotting: {str(e)}")
        return False

    plot_codes = []
    plot_embs = []
    for c in codes:
        if c.get("groundedness_status") == "verified" and c["passage_id"] in embedding_map:
            c["embedding"] = embedding_map[c["passage_id"]]
            plot_codes.append(c)
            plot_embs.append(c["embedding"])

    if len(plot_codes) < 3:
        logger.warning("Too few codes to generate meaningful UMAP or dendrogram plots.")
        return True

    plot_embs_arr = np.array(plot_embs)
    
    # Run UMAP to project to 2D
    import umap
    reducer = umap.UMAP(n_components=2, metric='cosine', random_state=42, n_neighbors=min(5, len(plot_codes)-1))
    coords_2d = reducer.fit_transform(plot_embs_arr)

    # 3. Plot 2D UMAP Scatter Plot
    os.makedirs(settings.EXPORT_DIR, exist_ok=True)
    umap_path = os.path.join(settings.EXPORT_DIR, f"clustering_umap_2d_{run_id}.png")

    plt.figure(figsize=(10, 8))
    # Construct category mappings for coloring
    cluster_labels = {c["id"]: c["cluster_label"] for c in clusters}
    
    unique_categories = list(set(cluster_labels.values()))
    palette = sns.color_palette("husl", len(unique_categories))
    color_map = {cat: palette[i] for i, cat in enumerate(unique_categories)}

    for idx, c in enumerate(plot_codes):
        c_id = c.get("cluster_id")
        cat_label = cluster_labels.get(c_id) if c_id else "Noise / Unassigned"
        color = color_map.get(cat_label, "#9e9e9e")
        
        plt.scatter(
            coords_2d[idx, 0], 
            coords_2d[idx, 1], 
            color=color, 
            label=cat_label if cat_label not in plt.gca().get_legend_handles_labels()[1] else "",
            s=80, 
            alpha=0.8,
            edgecolors="black",
            linewidths=0.5
        )
        # Add labels to scatter points
        plt.annotate(
            c["code"], 
            (coords_2d[idx, 0], coords_2d[idx, 1]), 
            fontsize=8, 
            weight="bold", 
            xytext=(3, 3), 
            textcoords="offset points"
        )

    plt.title(f"Qualitative Category Spaces - 2D UMAP ({run_id})", fontsize=14, weight="bold")
    plt.xlabel("UMAP Coordinate 1")
    plt.ylabel("UMAP Coordinate 2")
    plt.legend(bbox_to_anchor=(1.05, 1), loc='upper left')
    plt.grid(True, linestyle="--", alpha=0.3)
    
    plt.savefig(umap_path, dpi=300, bbox_inches="tight")
    plt.close()
    logger.info(f"Saved UMAP scatter plot to: {umap_path}")

    # 4. Plot Coherence Scores Bar Chart
    coherence_path = os.path.join(settings.EXPORT_DIR, f"clustering_coherence_{run_id}.png")
    
    cl_names = [cl["cluster_label"] for cl in clusters]
    cl_scores = [cl["coherence_score"] for cl in clusters]

    plt.figure(figsize=(8, 5))
    sns.barplot(x=cl_scores, y=cl_names, palette="viridis", hue=cl_names, legend=False)
    plt.axvline(x=0.45, color="red", linestyle="--", alpha=0.7, label="Coherence Warning Threshold (0.45)")
    plt.title("Qualitative Category Coherence Comparison", fontsize=14, weight="bold")
    plt.xlabel("Mean Cosine Similarity Coherence Score")
    plt.ylabel("Category Label")
    plt.legend(loc="lower right")
    plt.grid(True, linestyle="--", alpha=0.3)

    plt.savefig(coherence_path, dpi=300, bbox_inches="tight")
    plt.close()
    logger.info(f"Saved Coherence bar chart to: {coherence_path}")

    # 5. Plot Centroid Dendrogram
    dendrogram_path = os.path.join(settings.EXPORT_DIR, f"clustering_dendrogram_{run_id}.png")
    
    centroids = []
    valid_names = []
    
    for cl in clusters:
        cl_id = cl["id"]
        member_embs = [c["embedding"] for c in plot_codes if c.get("cluster_id") == cl_id]
        if member_embs:
            centroids.append(np.mean(member_embs, axis=0))
            valid_names.append(cl["cluster_label"])

    if len(centroids) >= 2:
        centroids_arr = np.array(centroids)
        # Compute hierarchical linkage
        link_matrix = linkage(centroids_arr, method="ward", metric="euclidean")
        
        plt.figure(figsize=(8, 5))
        dendrogram(
            link_matrix,
            labels=valid_names,
            orientation="left",
            leaf_font_size=10
        )
        plt.title("Hierarchical Clustering of Category Centroids", fontsize=14, weight="bold")
        plt.xlabel("Euclidean Distance between Centroids")
        plt.ylabel("Category Label")
        plt.grid(True, linestyle="--", alpha=0.3)

        plt.savefig(dendrogram_path, dpi=300, bbox_inches="tight")
        plt.close()
        logger.info(f"Saved centroid hierarchical dendrogram to: {dendrogram_path}")

    return True

if __name__ == "__main__":
    run_clustering_inspection()
