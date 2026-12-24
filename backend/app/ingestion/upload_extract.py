"""Extract and security-validate text from uploaded documents (.txt, .md, .csv, .pdf, .docx).

Enforces extension allowlist, size limits, magic-byte/header validation,
ZIP-bomb/XXE/macro guards on DOCX archives, and active-script checks on PDFs.
"""

from __future__ import annotations

import io
import re
import zipfile
from pathlib import PurePosixPath
from typing import Any
from xml.etree import ElementTree

from app.extraction.extractor import extract

MAX_UPLOAD_BYTES = 10 * 1024 * 1024
MAX_DOCX_UNCOMPRESSED_BYTES = 50 * 1024 * 1024
MAX_DOCX_ENTRIES = 500
TEXT_SUFFIXES = {".txt", ".md", ".csv", ".json", ".log"}

_PDF_DANGEROUS_RE = re.compile(rb"/(?:JavaScript|Launch|OpenAction)\b")


class UnsupportedFileType(ValueError):
    """Uploaded file extension is not supported."""


class FileTooLarge(ValueError):
    """Uploaded file exceeds ``MAX_UPLOAD_BYTES``."""


class UnsafeUploadContent(ValueError):
    """Uploaded file failed magic-byte, zip-bomb, or active-payload screening."""


def _scan_text_bytes(content: bytes) -> None:
    if b"\x00" in content or content.startswith((b"MZ", b"\x7fELF")):
        raise UnsafeUploadContent("binary or executable content is not permitted in text uploads")


def _scan_pdf_bytes(content: bytes) -> None:
    head = content.lstrip()[:16]
    if not head.startswith(b"%PDF-"):
        raise UnsafeUploadContent("file content does not match PDF signature (%PDF-)")
    if _PDF_DANGEROUS_RE.search(content):
        raise UnsafeUploadContent("PDF contains active JavaScript/Launch/OpenAction payload")


def _docx_text(content: bytes) -> str:
    if not content.startswith(b"PK\x03\x04"):
        raise UnsafeUploadContent("file content does not match DOCX ZIP signature")
    try:
        with zipfile.ZipFile(io.BytesIO(content)) as archive:
            infos = archive.infolist()
            if len(infos) > MAX_DOCX_ENTRIES:
                raise UnsafeUploadContent("DOCX archive exceeds maximum entry limit")
            total_uncompressed = sum(info.file_size for info in infos)
            if total_uncompressed > MAX_DOCX_UNCOMPRESSED_BYTES:
                raise UnsafeUploadContent("DOCX uncompressed content exceeds safe threshold")
            if any("vbaproject.bin" in info.filename.lower() for info in infos):
                raise UnsafeUploadContent("DOCX files with embedded VBA macros are rejected")
            xml = archive.read("word/document.xml")
            if b"<!ENTITY" in xml.upper() or b"<!DOCTYPE" in xml.upper():
                raise UnsafeUploadContent("DOCX XML contains disallowed DOCTYPE/ENTITY declarations")
        root = ElementTree.fromstring(xml)
    except UnsafeUploadContent:
        raise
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
    """Validate and extract ``{text, source_format, pages, uncertainty, security_scan}``."""
    name = PurePosixPath((filename or "").replace("\\", "/")).name
    suffix = PurePosixPath(name).suffix.lower()

    if not content:
        raise ValueError("file is empty")
    if len(content) > MAX_UPLOAD_BYTES:
        raise FileTooLarge(
            f"file is larger than {MAX_UPLOAD_BYTES // (1024 * 1024)} MB"
        )

    scan_meta = {
        "status": "clean",
        "checks": ["size_limit", "extension", "signature", "active_payload"],
    }

    if suffix in TEXT_SUFFIXES:
        _scan_text_bytes(content)
        return {
            "text": _decode_text(content),
            "source_format": suffix.lstrip("."),
            "pages": [],
            "uncertainty": None,
            "security_scan": scan_meta,
        }

    if suffix == ".pdf":
        _scan_pdf_bytes(content)
        try:
            result = extract(content, content_type="application/pdf")
        except Exception as exc:  # noqa: BLE001 - parsed bytes decide validity
            raise ValueError("could not read PDF file") from exc
        return {
            "text": result.get("text", ""),
            "source_format": "pdf",
            "pages": result.get("pages", []),
            "uncertainty": result.get("uncertainty"),
            "security_scan": scan_meta,
        }

    if suffix == ".docx":
        return {
            "text": _docx_text(content),
            "source_format": "docx",
            "pages": [],
            "uncertainty": None,
            "security_scan": scan_meta,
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
    "UnsafeUploadContent",
    "UnsupportedFileType",
    "extract_upload",
]
