"""Extraction subsystem: PDF / HTML text extraction + dispatcher with OCR fallback."""

from app.extraction.extractor import extract
from app.extraction.html import extract_html
from app.extraction.pdf import extract_pdf

__all__ = ["extract", "extract_html", "extract_pdf"]
