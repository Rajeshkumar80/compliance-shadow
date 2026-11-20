"""Tests for the extraction subsystem (PDF, HTML, dispatcher, OCR guard)."""

import pymupdf
import pytest

from app.extraction.extractor import extract
from app.extraction.html import extract_html
from app.extraction.pdf import extract_pdf


def _sample_pdf(text: str = "Export documentation requirements under DGFT circular 12/2024.") -> bytes:
    document = pymupdf.open()
    page = document.new_page()
    page.insert_text((72, 72), text)
    data = document.tobytes()
    document.close()
    return data


# ----------------------------------------------------------------------
# PDF
# ----------------------------------------------------------------------


def test_extract_pdf_returns_text_and_pages():
    data = _sample_pdf()
    result = extract_pdf(data)
    assert result["page_count"] == 1
    assert "DGFT" in result["text"]
    assert len(result["pages"]) == 1
    assert "DGFT" in result["pages"][0]


def test_extract_pdf_never_infers_effective_date():
    result = extract_pdf(_sample_pdf("Notification dated 01.03.2024."))
    assert result.get("effective_date") is None


# ----------------------------------------------------------------------
# HTML
# ----------------------------------------------------------------------


def test_extract_html_title_text_sections():
    html = (
        "<html><head><title>CBIC Circular 04/2024</title></head><body>"
        "<h1>Levy of Surcharge</h1><p>Body of the circular.</p>"
        "<h2>Scope</h2><p>Applies to all imports.</p>"
        "</body></html>"
    )
    result = extract_html(html)
    assert result["title"] == "CBIC Circular 04/2024"
    assert "Body of the circular." in result["text"]
    headings = [s["heading"] for s in result["sections"] if s["heading"]]
    assert "Levy of Surcharge" in headings
    assert "Scope" in headings


def test_extract_html_drops_scripts():
    html = "<html><body><p>visible</p><script>var x=1;</script></body></html>"
    result = extract_html(html)
    assert "var x" not in result["text"]
    assert "visible" in result["text"]


# ----------------------------------------------------------------------
# Dispatcher
# ----------------------------------------------------------------------


def test_extract_dispatches_pdf_by_content_type_and_magic_bytes():
    data = _sample_pdf()
    by_type = extract(data, content_type="application/pdf")
    assert by_type["page_count"] == 1
    by_magic = extract(data, content_type=None, url=None)
    assert by_magic["page_count"] == 1


def test_extract_dispatches_pdf_by_url_extension():
    data = _sample_pdf()
    result = extract(data, content_type=None, url="https://x.gov.in/doc.pdf")
    assert result["page_count"] == 1


def test_extract_dispatches_html_by_content_type():
    result = extract(
        b"<html><body><p>hello</p></body></html>", content_type="text/html"
    )
    assert result["text"] == "hello"


def test_extract_image_only_pdf_marks_uncertainty_when_ocr_missing():
    document = pymupdf.open()
    document.new_page()  # no text inserted
    data = document.tobytes()
    document.close()

    result = extract(data, content_type="application/pdf")
    assert not result["text"].strip()
    if not result.get("ocr_used"):
        assert result.get("uncertainty")
        assert "OCR" in result["uncertainty"] or "image-only" in result["uncertainty"]
    else:
        assert result.get("uncertainty")  # OCR ran: uncertainty must be marked
