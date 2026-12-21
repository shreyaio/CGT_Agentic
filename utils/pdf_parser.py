"""
PDF text extraction utility using PyMuPDF (fitz).
Provides clean text extraction, removing page numbers, headers/footers,
and truncating the references section.
"""

import os
import re
import fitz  # PyMuPDF
from utils.logging_utils import get_logger

logger = get_logger(__name__)

def extract_text_from_pdf(pdf_path: str) -> str:
    """
    Extracts text from all pages of the PDF.
    Applies heuristics to remove page numbers, headers, footers,
    and truncates the references section.
    """
    if not pdf_path or not os.path.exists(pdf_path):
        logger.warning(f"PDF path '{pdf_path}' does not exist.")
        return ""

    logger.info(f"Extracting text from PDF: {pdf_path}...")
    try:
        doc = fitz.open(pdf_path)
        all_pages_text = []

        for page_num in range(len(doc)):
            page = doc[page_num]
            page_text = page.get_text("text")
            if not page_text:
                continue

            lines = page_text.split("\n")
            cleaned_lines = []
            
            for i, line in enumerate(lines):
                line_strip = line.strip()
                
                # 1. Remove purely numeric lines (page numbers)
                if line_strip.isdigit():
                    continue
                
                # 2. Remove headers/footers: lines < 20 chars at top or bottom of a page
                # We inspect the first 3 and last 3 lines on each page
                if (i < 3 or i >= len(lines) - 3) and len(line_strip) < 20:
                    continue
                
                cleaned_lines.append(line)
            
            all_pages_text.append("\n".join(cleaned_lines))

        full_text = "\n\n".join(all_pages_text)

        # 3. Detect and truncate references section
        # Find the last occurrence of a line matching '^references$' (case-insensitive)
        text_lines = full_text.split("\n")
        ref_index = -1
        ref_pattern = re.compile(r'^\s*references\s*$', re.IGNORECASE)
        
        for idx in range(len(text_lines) - 1, -1, -1):
            if ref_pattern.match(text_lines[idx]):
                ref_index = idx
                break

        if ref_index != -1:
            logger.info(f"Detected References section at line {ref_index}. Truncating references...")
            text_lines = text_lines[:ref_index]
            full_text = "\n".join(text_lines)

        # Remove null characters to prevent DB serialization errors
        full_text = full_text.replace("\x00", "").replace("\u0000", "")

        logger.info(f"Successfully extracted {len(full_text)} characters from {pdf_path}.")
        return full_text.strip()

    except Exception as e:
        logger.error(f"Failed to extract text from PDF '{pdf_path}': {str(e)}")
        return ""
