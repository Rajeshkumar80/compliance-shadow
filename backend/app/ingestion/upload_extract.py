"""Extract text from uploaded documents (.txt, .md, .csv, .pdf, .docx).

Everything runs locally: PDF text uses the existing extractor, DOCX is read
with the standard library (``zipfile`` + XML), so no extra dependency or cloud
service is required. Legacy binary ``.doc`` is not parsed.
"""

from __future__ import annotations

import io
import zipfile
from pathlib import PurePosixPath
from typing import Any
from xml.etree import ElementTree

from app.extraction.extractor import extract

MAX_UPLOAD_BYTES = 10 * 1024 * 1024
TEXT_SUFFIXES = {".txt", ".md", ".csv", ".json", ".log"}


class UnsupportedFileType(ValueError):
    """Uploaded file extension is not supported."""


class FileTooLarge(ValueError):
    """Uploaded file exceeds ``MAX_UPLOAD_BYTES``."""


def _docx_text(content: bytes) -> str:
    try:
        with zipfile.ZipFile(io.BytesIO(content)) as archive:
            xml = archive.read("word/document.xml")
        root = ElementTree.fromstring(xml)
    except (zipfile.BadZipFile, KeyError, ElementTree.ParseError) as exc:
        raise ValueError("could not read .docx file; is it a valid Word document?") from exc

    paragraphs: list[str] = []
    for paragraph in root.iter():
        if not paragraph.tag.endswith("}p"):
            continue
        text = "".join(
            node.text or "" for node in paragraph.iter() if node.tag.endswith("}t")
        )
        if text.strip():
            paragraphs.append(text)
    return "\n".join(paragraphs)


def _decode_text(content: bytes) -> str:
    return content.decode("utf-8", errors="replace")


def extract_upload(filename: str, content: bytes) -> dict[str, Any]:
    """Return ``{text, source_format, pages, uncertainty}`` for an upload."""
    name = PurePosixPath((filename or "").replace("\\", "/")).name
    suffix = PurePosixPath(name).suffix.lower()

    if not content:
        raise ValueError("file is empty")
    if len(content) > MAX_UPLOAD_BYTES:
        raise FileTooLarge(
            f"file is larger than {MAX_UPLOAD_BYTES // (1024 * 1024)} MB"
        )

    if suffix in TEXT_SUFFIXES:
        return {
            "text": _decode_text(content),
            "source_format": suffix.lstrip("."),
            "pages": [],
            "uncertainty": None,
        }

    if suffix == ".pdf":
        try:
            result = extract(content, content_type="application/pdf")
        except Exception as exc:  # noqa: BLE001 - parsed bytes decide validity
            raise ValueError("could not read PDF file") from exc
        return {
            "text": result.get("text", ""),
            "source_format": "pdf",
            "pages": result.get("pages", []),
            "uncertainty": result.get("uncertainty"),
        }

    if suffix == ".docx":
        return {
            "text": _docx_text(content),
            "source_format": "docx",
            "pages": [],
            "uncertainty": None,
        }

    if suffix == ".doc":
        raise UnsupportedFileType(
            "legacy .doc is not supported; save the document as .docx and retry"
        )
    raise UnsupportedFileType(
        "unsupported file type; upload .pdf, .docx, .txt, or .md"
    )


__all__ = [
    "FileTooLarge",
    "MAX_UPLOAD_BYTES",
    "UnsupportedFileType",
    "extract_upload",
]
