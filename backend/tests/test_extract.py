"""Document extraction tests with programmatically created fixtures."""

from __future__ import annotations

import io
import tempfile
from pathlib import Path

import fitz  # PyMuPDF
from docx import Document as DocxDocument

from app.ingest.extract import extract_document, extract_pdf, extract_docx, extract_text


def _make_pdf_bytes(text: str) -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), text, fontsize=11)
    return doc.tobytes()


def _make_docx_bytes(paragraphs: list[tuple[str, str]]) -> bytes:
    """paragraphs: list of (style, text)"""
    doc = DocxDocument()
    for style, text in paragraphs:
        p = doc.add_paragraph(text)
        if style:
            p.style = doc.styles[style]
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def test_extract_pdf_with_headings():
    """PDF with bold headings splits into sections."""
    text = "GST Invoice Requirements\n\nEvery registered person shall issue a tax invoice."
    pdf_bytes = _make_pdf_bytes(text)
    sections = extract_pdf(pdf_bytes)
    assert len(sections) >= 1
    assert any("tax invoice" in s.text.lower() for s in sections)


def test_extract_pdf_multiple_pages():
    """Multi-page PDF produces sections with page numbers."""
    doc = fitz.open()
    for i in range(3):
        page = doc.new_page()
        page.insert_text((72, 72), f"Page {i+1} content " + "x" * 100, fontsize=11)
    pdf_bytes = doc.tobytes()

    sections = extract_pdf(pdf_bytes)
    pages = {s.page for s in sections}
    assert pages == {1, 2, 3}


def test_extract_docx_with_headings():
    """DOCX with heading styles splits into sections."""
    paragraphs = [
        ("Heading 1", "GST Compliance"),
        ("Normal", "Every registered person must file returns."),
        ("Heading 2", "Due Dates"),
        ("Normal", "Monthly returns due by 20th of following month."),
    ]
    docx_bytes = _make_docx_bytes(paragraphs)
    sections = extract_docx(docx_bytes)
    assert len(sections) >= 2
    headings = {s.heading for s in sections}
    assert "GST Compliance" in headings or "Due Dates" in headings


def test_extract_text_markdown():
    """Markdown headings split into sections."""
    md = """# GST Rules\n\nAll suppliers must register.\n\n## Thresholds\n\nTurnover above 20 lakh."""
    sections = extract_text(md.encode())
    assert len(sections) >= 2
    headings = {s.heading for s in sections}
    assert "GST Rules" in headings
    assert "Thresholds" in headings


def test_extract_text_plain():
    """Plain text chunks into ~800 char sections."""
    text = "A" * 2000
    sections = extract_text(text.encode())
    assert len(sections) == 3  # 2000 / 800 ≈ 2.5 → 3 chunks


def test_extract_document_dispatch():
    """extract_document dispatches by extension."""
    pdf_bytes = _make_pdf_bytes("Test PDF content")
    sections = extract_document(pdf_bytes, "test.pdf")
    assert len(sections) >= 1

    md = "# Title\n\nContent"
    sections = extract_document(md.encode(), "test.md")
    assert len(sections) >= 1
    assert sections[0].heading == "Title"


def test_extract_pdf_from_path(tmp_path: Path):
    """extract_pdf accepts Path."""
    pdf_bytes = _make_pdf_bytes("Content from path")
    pdf_file = tmp_path / "test.pdf"
    pdf_file.write_bytes(pdf_bytes)
    sections = extract_pdf(pdf_file)
    assert len(sections) >= 1


def test_extract_docx_from_path(tmp_path: Path):
    """extract_docx accepts Path."""
    docx_bytes = _make_docx_bytes([("Normal", "Content from path")])
    docx_file = tmp_path / "test.docx"
    docx_file.write_bytes(docx_bytes)
    sections = extract_docx(docx_file)
    assert len(sections) >= 1


__all__ = []