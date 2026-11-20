"""Extraction dispatcher: choose PDF vs HTML by content-type / extension /
magic bytes, with an import-guarded OCR fallback for image-only PDFs.

OCR (pytesseract + Pillow) is optional and never required: when unavailable,
the result is explicitly marked with an uncertainty note instead of guessing.
The extractor never infers an effective date the source does not state.
"""

from __future__ import annotations

from typing import Any, Optional

from app.extraction.html import extract_html
from app.extraction.pdf import extract_pdf


def _is_pdf(content: bytes, content_type: Optional[str], url: Optional[str]) -> bool:
    if content_type and "pdf" in content_type.lower():
        return True
    if url and url.lower().split("?")[0].endswith(".pdf"):
        return True
    return content[:5] == b"%PDF-"


def _ocr_available() -> bool:
    """True only when both pytesseract and PIL import successfully."""
    try:
        import PIL  # noqa: F401
        import pytesseract  # noqa: F401
    except ImportError:
        return False
    return True


def _ocr_fallback(data: bytes) -> Optional[dict[str, Any]]:
    """Attempt OCR of an image-only PDF; return None when OCR is unavailable."""
    if not _ocr_available():
        return None
    import io

    import pymupdf as fitz
    from PIL import Image
    import pytesseract

    try:
        pages_text: list[str] = []
        with fitz.open(stream=data, filetype="pdf") as document:
            for page in document:
                pixmap = page.get_pixmap(dpi=200)
                image = Image.open(io.BytesIO(pixmap.tobytes("png")))
                pages_text.append(pytesseract.image_to_string(image))
    except Exception:
        return None
    return {
        "text": "\n".join(pages_text),
        "pages": pages_text,
        "ocr_used": True,
        "uncertainty": (
            "text recovered via OCR; OCR output may contain errors and must "
            "be verified against the original document"
        ),
    }


def extract(
    content: bytes,
    content_type: Optional[str] = None,
    url: Optional[str] = None,
) -> dict[str, Any]:
    """Dispatch to the PDF or HTML extractor for ``content``.

    For PDFs with no text layer, OCR is attempted only when the optional
    OCR stack is installed; otherwise the result carries an explicit
    ``uncertainty`` note. ``effective_date`` is always ``None`` — dates are
    only ever taken from text the source states, never inferred here.
    """
    if not content:
        return {
            "title": None,
            "text": "",
            "page_count": 0,
            "pages": [],
            "uncertainty": "empty content",
            "effective_date": None,
        }

    if _is_pdf(content, content_type, url):
        result = extract_pdf(content)
        if not result["text"].strip():
            ocr = _ocr_fallback(content)
            if ocr is not None:
                result.update(ocr)
            else:
                result["uncertainty"] = (
                    "PDF has no text layer and OCR is unavailable; content "
                    "may be image-only and unverifiable"
                )
                result["ocr_used"] = False
        result["effective_date"] = None
        return result

    result = extract_html(content)
    result["effective_date"] = None
    return result
