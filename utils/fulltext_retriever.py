"""
fulltext_retriever.py — Reusable multi-source academic full-text PDF retriever.
"""

import os
import httpx
from typing import Dict, Optional, Tuple
from config import settings
from utils.logging_utils import get_logger

logger = get_logger("fulltext_retriever")

def download_pdf(url: str, doi: str) -> Optional[str]:
    """Downloads a PDF from a given URL and saves it locally."""
    if not url:
        return None
    # Sanitise DOI to safe filename format (replace / and : with _)
    sanitised_doi = doi.replace("/", "_").replace(":", "_").replace("https://doi.org/", "")
    fulltext_dir = getattr(settings, 'FULLTEXT_DIR', 'data/fulltext')
    os.makedirs(fulltext_dir, exist_ok=True)
    pdf_path = os.path.join(fulltext_dir, f"{sanitised_doi}.pdf")
    
    # Return local path if file already exists
    if os.path.exists(pdf_path):
        logger.info(f"Full-text PDF for DOI {doi} already exists locally.")
        return pdf_path

    try:
        # User-agent header to ensure download succeeds and prevents blocking
        headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
        pdf_resp = httpx.get(url, timeout=30, follow_redirects=True, headers=headers)
        if pdf_resp.status_code == 200:
            content_type = pdf_resp.headers.get("content-type", "").lower()
            if "pdf" in content_type or url.lower().endswith(".pdf"):
                with open(pdf_path, "wb") as f:
                    f.write(pdf_resp.content)
                logger.info(f"Saved full-text PDF to: {pdf_path}")
                return pdf_path
            else:
                logger.warning(f"Download URL {url} returned invalid content-type: {content_type}")
    except Exception as e:
        logger.warning(f"Failed to download PDF from {url}: {e}")
    return None

def fetch_doaj_fulltext(doi: str) -> Optional[str]:
    """Checks the DOAJ API for the given DOI to retrieve an open-access full-text PDF URL."""
    if not doi:
        return None
    url = f"https://doaj.org/api/search/articles/doi:{doi}"
    try:
        response = httpx.get(url, timeout=15)
        if response.status_code != 200:
            return None
            
        data = response.json()
        results = data.get("results", [])
        if not results:
            return None

        for res in results:
            bib = res.get("bibjson", {})
            links = bib.get("link", [])
            for link in links:
                if link.get("type") == "fulltext" or "pdf" in str(link.get("url", "")).lower():
                    return link.get("url")
    except Exception as e:
        logger.warning(f"Failed to query DOAJ articles: {e}")
    return None

def attempt_fulltext(paper: Dict, doi: str) -> Tuple[Optional[str], str]:
    """
    Attempts full-text PDF retrieval by sequentially trying:
    1. DOAJ
    2. Unpaywall (Stubbed out/bypassed as requested by USER)
    3. Direct Open Access URL from paper metadata
    Returns (local_pdf_path_or_None, source_label).
    """
    if not doi:
        return None, "abstract_only"
        
    sources = getattr(settings, "FULLTEXT_SOURCES", ["doaj", "unpaywall", "oa_url"])
    
    for source in sources:
        if source == "doaj":
            pdf_url = fetch_doaj_fulltext(doi)
            if pdf_url:
                local_path = download_pdf(pdf_url, doi)
                if local_path:
                    return local_path, "doaj"
                    
        elif source == "unpaywall":
            # Stubbed out/bypassed completely per user directive
            logger.info("Unpaywall API is on hold. Skipping Unpaywall.")
            continue
            
        elif source == "oa_url":
            pdf_url = paper.get("oa_url")
            if pdf_url:
                local_path = download_pdf(pdf_url, doi)
                if local_path:
                    return local_path, "oa_url"
                    
    return None, "abstract_only"
