"""Upload extraction + document screening tests (no network, no cloud keys)."""

from __future__ import annotations

import io
import zipfile

import pytest

from app.ingestion.upload_extract import (
    UnsupportedFileType,
    extract_upload,
)


def _docx_bytes(lines: list[str]) -> bytes:
    body = "".join(
        f"<w:p><w:r><w:t>{line}</w:t></w:r></w:p>" for line in lines
    )
    xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        f"<w:body>{body}</w:body></w:document>"
    )
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("word/document.xml", xml)
    return buffer.getvalue()


def test_extract_upload_txt_and_docx():
    txt = extract_upload("policy.txt", b"Retain records for 6 years.")
    assert txt["source_format"] == "txt"
    assert "6 years" in txt["text"]

    docx = extract_upload("policy.docx", _docx_bytes(["Policy A", "Retain 6 years."]))
    assert docx["source_format"] == "docx"
    assert "Policy A" in docx["text"]
    assert "Retain 6 years." in docx["text"]


def test_extract_upload_rejects_unsupported_and_empty():
    with pytest.raises(UnsupportedFileType):
        extract_upload("sheet.xlsx", b"data")
    with pytest.raises(UnsupportedFileType):
        extract_upload("legacy.doc", b"data")
    with pytest.raises(ValueError):
        extract_upload("empty.txt", b"")


def test_document_check_flags_shorter_retention(client):
    text = b"Export records are retained for 3 years from the date of export."
    response = client.post(
        "/api/v1/document-checks",
        files={"file": ("policy.txt", text, "text/plain")},
        data={"jurisdiction": "IN"},
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["requires_human_review"] is True
    assert body["filename"] == "policy.txt"
    breaches = [f for f in body["findings"] if f["finding_type"] == "limit_breach"]
    assert any(f["rule_id"] == "RULE005" for f in breaches), body["findings"]
    assert all(f["requires_human_review"] for f in body["findings"])


def test_document_check_flags_late_refund_application(client):
    text = (
        b"Refund applications for zero-rated supplies are filed within "
        b"5 years from the relevant date."
    )
    response = client.post(
        "/api/v1/document-checks",
        files={"file": ("refunds.docx", _docx_bytes([text.decode()]), "text/plain")},
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["source_format"] == "docx"
    breaches = [f for f in body["findings"] if f["finding_type"] == "limit_breach"]
    assert any(f["rule_id"] == "RULE004" for f in breaches), body["findings"]


def test_document_check_accepts_compliant_limit_without_breach(client):
    text = b"Refund applications are filed within 1 year from the relevant date."
    response = client.post(
        "/api/v1/document-checks",
        files={"file": ("refunds.txt", text, "text/plain")},
        data={"jurisdiction": "IN"},
    )
    assert response.status_code == 200, response.text
    body = response.json()
    breaches = [f for f in body["findings"] if f["finding_type"] == "limit_breach"]
    assert not any(f["rule_id"] == "RULE004" for f in breaches), body["findings"]


def test_document_check_rejects_bad_upload(client):
    response = client.post(
        "/api/v1/document-checks",
        files={"file": ("sheet.xlsx", b"data", "application/octet-stream")},
    )
    assert response.status_code == 400
