"""
Human-in-the-loop CLI interface for CGT Multi-Agent Pipeline.
Provides console-based review panels for the researcher to inspect and adjudicate corpus, codes, and clusters.
"""

from typing import List, Dict, Set
from utils.logging_utils import get_logger

logger = get_logger(__name__)

def show_corpus_summary(papers: List[Dict], auto_accept: bool = False) -> List[Dict]:
    """
    Displays a formatted table of fetched papers to the researcher.
    Allows the researcher to exclude specific papers by number.
    Returns the filtered list of papers.
    """
    if not papers:
        print("\n[WARNING] No papers fetched to review.")
        return []

    if auto_accept:
        logger.info("Auto-accepting corpus summary (non-interactive mode).")
        return papers

    print("\n" + "="*80)
    print("📋 H.O.T.L. INTERVENTION POINT 1: CORPUS REVIEW PANEL")
    print("="*80)
    print(f"Total Papers Fetched: {len(papers)}")
    print("-"*80)
    print(f"{'#':<4} {'Title (truncated)':<60} {'Year':<6} {'Citations':<10} {'Fulltext':<12} {'Journal'}")
    print("-"*80)

    for idx, paper in enumerate(papers, start=1):
        title = paper.get("title") or paper.get("display_name") or "Untitled"
        if len(title) > 57:
            title = title[:57] + "..."
        
        year = paper.get("publication_year") or paper.get("year") or "N/A"
        citations = paper.get("cited_by_count") or paper.get("citation_count") or 0
        ft_status = paper.get("fulltext_status") or "abstract_only"
        
        # Determine journal name
        journal = "N/A"
        primary_loc = paper.get("primary_location")
        if primary_loc and isinstance(primary_loc, dict):
            source = primary_loc.get("source")
            if source and isinstance(source, dict):
                journal = source.get("display_name") or source.get("name") or "N/A"
        else:
            journal = paper.get("journal") or "N/A"
            
        if len(journal) > 20:
            journal = journal[:17] + "..."

        print(f"{idx:<4} {title:<60} {year:<6} {citations:<10} {ft_status:<12} {journal}")
    
    print("-"*80)
    print("Options:")
    print("  - Press [Enter] or type 'y' to ACCEPT the corpus and proceed.")
    print("  - Enter paper indices to EXCLUDE (e.g. '2, 5, 8') and press [Enter].")
    print("="*80)

    try:
        user_input = input("Adjudication Choice: ").strip().lower()
    except (KeyboardInterrupt, EOFError):
        print("\nExiting review. Proceeding with all papers by default.")
        user_input = ""

    if not user_input or user_input == 'y' or user_input == 'yes':
        logger.info("Corpus accepted by researcher without exclusions.")
        return papers

    # Process exclusions
    excluded_indices: Set[int] = set()
    parts = user_input.split(",")
    for part in parts:
        try:
            val = int(part.strip())
            if 1 <= val <= len(papers):
                excluded_indices.add(val - 1)
            else:
                print(f"[WARNING] Invalid index '{val}'. Out of bounds (1-{len(papers)}).")
        except ValueError:
            print(f"[WARNING] Could not parse index '{part.strip()}'. Skipping.")

    if not excluded_indices:
        logger.info("No valid exclusions entered. Proceeding with full corpus.")
        return papers

    filtered_papers = []
    print("\n--- CORPUS EXCLUSION SUMMARY ---")
    for idx, paper in enumerate(papers):
        title = paper.get("title") or "Untitled"
        if idx in excluded_indices:
            print(f"❌ EXCLUDED: {title}")
            logger.info(f"Researcher manually excluded paper: {title} (OpenAlex ID: {paper.get('openalex_id')})")
        else:
            filtered_papers.append(paper)
            
    print(f"Remaining Papers: {len(filtered_papers)}")
    print("="*80 + "\n")
    return filtered_papers
