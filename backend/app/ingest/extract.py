"""Document extraction: PDF, DOCX, TXT/MD."""

from __future__ import annotations

import io
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, BinaryIO

import fitz  # PyMuPDF
from docx import Document as DocxDocument


@dataclass
class Section:
    """Document section with heading, text, and page."""

    id: str
    heading: str
    text: str
    page: int


def _slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def _split_into_chunks(text: str, max_chars: int = 800) -> list[str]:
    """Split text into ~max_chars chunks at sentence boundaries."""
    if len(text) <= max_chars:
        return [text]
    chunks = []
    # Try sentence split first
    sentences = re.split(r"(?<=[.!?])\s+", text)
    if len(sentences) <= 1:
        # No sentence boundaries, hard split
        for i in range(0, len(text), max_chars):
            chunks.append(text[i : i + max_chars])
        return chunks

    current = ""
    for sent in sentences:
        if len(current) + len(sent) + 1 <= max_chars:
            current += (" " if current else "") + sent
        else:
            if current:
                chunks.append(current)
            current = sent
    if current:
        chunks.append(current)
    return chunks


def extract_pdf(file: BinaryIO | bytes | Path) -> list[Section]:
    """Extract sections from PDF using PyMuPDF."""
    stream = None
    if isinstance(file, Path):
        doc = fitz.open(file)
    else:
        if isinstance(file, (bytes, bytearray)):
            stream = io.BytesIO(file)
        else:
            stream = file
        doc = fitz.open(stream=stream, filetype="pdf")

    sections: list[Section] = []
    try:
        for page_num, page in enumerate(doc, 1):
            text = page.get_text()
            if not text.strip():
                continue
            # Try to find headings (larger font, bold)
            blocks = page.get_text("dict")["blocks"]
            headings = []
            for block in blocks:
                if "lines" not in block:
                    continue
                for line in block["lines"]:
                    for span in line["spans"]:
                        if span["size"] > 12 and (span["flags"] & 16):  # bold
                            headings.append(span["text"].strip())

            if headings:
                # Split by headings
                current_heading = "Document"
                current_text = ""
                for line in text.split("\n"):
                    stripped = line.strip()
                    if stripped in headings:
                        if current_text:
                            for chunk in _split_into_chunks(current_text):
                                sections.append(
                                    Section(
                                        id=f"p{page_num}-{_slugify(current_heading)}-{len(sections)}",
                                        heading=current_heading,
                                        text=chunk,
                                        page=page_num,
                                    )
                                )
                        current_heading = stripped
                        current_text = ""
                    else:
                        current_text += line + "\n"
                if current_text:
                    for chunk in _split_into_chunks(current_text):
                        sections.append(
                            Section(
                                id=f"p{page_num}-{_slugify(current_heading)}-{len(sections)}",
                                heading=current_heading,
                                text=chunk,
                                page=page_num,
                            )
                        )
            else:
                # No headings found, chunk the whole page
                for chunk in _split_into_chunks(text):
                    sections.append(
                        Section(
                            id=f"p{page_num}-chunk-{len(sections)}",
                            heading=f"Page {page_num}",
                            text=chunk,
                            page=page_num,
                        )
                    )
    finally:
        if stream is not None:
            stream.close()
    return sections


def extract_docx(file: BinaryIO | bytes | Path) -> list[Section]:
    """Extract sections from DOCX using python-docx."""
    if isinstance(file, (bytes, bytearray)):
        stream = io.BytesIO(file)
    elif isinstance(file, Path):
        stream = file
    else:
        stream = file

    sections: list[Section] = []
    doc = DocxDocument(stream)
    current_heading = "Document"
    current_text = ""
    page_estimate = 1
    chars_per_page = 3000

    for para in doc.paragraphs:
        style = para.style.name.lower() if para.style else ""
        text = para.text.strip()
        if not text:
            continue

        if style.startswith("heading"):
            if current_text:
                for chunk in _split_into_chunks(current_text):
                    sections.append(
                        Section(
                            id=f"p{page_estimate}-{_slugify(current_heading)}-{len(sections)}",
                            heading=current_heading,
                            text=chunk,
                            page=page_estimate,
                        )
                    )
            current_heading = text
            current_text = ""
        else:
            current_text += text + "\n"
            if len(current_text) > chars_per_page:
                page_estimate += 1

    if current_text:
        for chunk in _split_into_chunks(current_text):
            sections.append(
                Section(
                    id=f"p{page_estimate}-{_slugify(current_heading)}-{len(sections)}",
                    heading=current_heading,
                    text=chunk,
                    page=page_estimate,
                )
            )

    return sections


def extract_text(file: BinaryIO | bytes | Path) -> list[Section]:
    """Extract sections from plain text/markdown."""
    if isinstance(file, (bytes, bytearray)):
        text = file.decode("utf-8", errors="replace")
    elif isinstance(file, Path):
        text = file.read_text(encoding="utf-8", errors="replace")
    else:
        text = file.read().decode("utf-8", errors="replace")

    sections: list[Section] = []
    current_heading = "Document"
    current_text = ""
    page_estimate = 1
    chars_per_page = 3000

    for line in text.split("\n"):
        stripped = line.strip()
        # Markdown heading
        if stripped.startswith("#"):
            if current_text:
                for chunk in _split_into_chunks(current_text):
                    sections.append(
                        Section(
                            id=f"p{page_estimate}-{_slugify(current_heading)}-{len(sections)}",
                            heading=current_heading,
                            text=chunk,
                            page=page_estimate,
                        )
                    )
            current_heading = stripped.lstrip("#").strip()
            current_text = ""
        else:
            current_text += line + "\n"
            if len(current_text) > chars_per_page:
                page_estimate += 1

    if current_text:
        for chunk in _split_into_chunks(current_text):
            sections.append(
                Section(
                    id=f"p{page_estimate}-{_slugify(current_heading)}-{len(sections)}",
                    heading=current_heading,
                    text=chunk,
                    page=page_estimate,
                )
            )

    return sections


def extract_document(
    content: bytes,
    filename: str,
    content_type: Optional[str] = None,
) -> list[Section]:
    """Dispatch to appropriate extractor based on file extension/type."""
    ext = Path(filename).suffix.lower()

    if ext == ".pdf" or content_type == "application/pdf":
        return extract_pdf(content)
    elif ext in (".docx",) or content_type in (
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ):
        return extract_docx(content)
    elif ext in (".txt", ".md", ".markdown"):
        return extract_text(content)
    else:
        # Default to text extraction
        return extract_text(content)


__all__ = ["Section", "extract_document", "extract_pdf", "extract_docx", "extract_text"]