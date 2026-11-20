"""PDF text extraction via PyMuPDF (``pymupdf`` / legacy ``fitz`` import).

PyMuPDF ships prebuilt wheels and is a required backend dependency, so the
import here is expected to succeed; both import names are supported because
newer releases deprecate ``fitz``.
"""

from __future__ import annotations

from typing import Any

try:  # PyMuPDF >= 1.24 recommends the new module name.
    import pymupdf as fitz
except ImportError:  # pragma: no cover - older installs
    import fitz  # type: ignore[no-redef]


def extract_pdf(data: bytes) -> dict[str, Any]:
    """Extract text, page count, and per-page text from PDF bytes.

    Returns ``{"title": None, "text": str, "page_count": int, "pages": [str]}``.
    No effective date is ever inferred here; that determination belongs to the
    rules engine and only from dates the source actually states.
    """
    with fitz.open(stream=data, filetype="pdf") as document:
        pages = [page.get_text("text") for page in document]
        metadata = document.metadata or {}
    return {
        "title": (metadata.get("title") or None),
        "text": "\n".join(pages),
        "page_count": len(pages),
        "pages": pages,
    }
