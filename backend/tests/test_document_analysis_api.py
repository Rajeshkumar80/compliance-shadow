"""Document upload -> analysis -> persisted findings (T17)."""

from __future__ import annotations

POLICY = (
    "Data Protection Policy. The company does not notify the Data Protection "
    "Board of any personal data breach. Records are retained for 30 days only. "
    "Consent is obtained from data principals before processing personal data. "
    "This policy uses reasonable effort to protect personal data."
)


def test_upload_policy_returns_findings(client):
    response = client.post(
        "/api/v1/document-checks",
        files={"file": ("policy.txt", POLICY.encode("utf-8"), "text/plain")},
        data={"jurisdiction": "IN"},
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["filename"] == "policy.txt"
    assert body["character_count"] == len(POLICY)
    assert body["requires_human_review"] is True
    assert body["disclaimer"]
    assert body["findings"], "policy should match at least one seeded rule"
    for finding in body["findings"]:
        assert finding["rule_id"]
        assert finding["explanation"]
        assert finding["requires_human_review"] is True


def test_uploaded_findings_are_persisted_for_review(client):
    client.post(
        "/api/v1/document-checks",
        files={"file": ("policy.txt", POLICY.encode("utf-8"), "text/plain")},
        data={"jurisdiction": "IN"},
    )
    response = client.get("/api/v1/findings?limit=100")
    assert response.status_code == 200
    items = response.json()["items"]
    assert any(item["file_path"] == "policy.txt" for item in items)


def test_upload_rejects_empty_text(client):
    response = client.post(
        "/api/v1/document-checks",
        files={"file": ("empty.txt", b"   ", "text/plain")},
    )
    assert response.status_code == 422


def _pdf_bytes(text: str) -> bytes:
    import pymupdf

    document = pymupdf.open()
    page = document.new_page()
    page.insert_text((72, 72), text, fontsize=9)
    data = document.tobytes()
    document.close()
    return data


def _docx_bytes(text: str) -> bytes:
    import io
    import zipfile

    document_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        f"<w:body><w:p><w:r><w:t>{text}</w:t></w:r></w:p></w:body></w:document>"
    )
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("word/document.xml", document_xml)
    return buffer.getvalue()


def test_upload_pdf_is_analysed(client):
    response = client.post(
        "/api/v1/document-checks",
        files={"file": ("policy.pdf", _pdf_bytes(POLICY), "application/pdf")},
    )
    assert response.status_code == 200, response.text
    assert response.json()["findings"]


def test_upload_docx_is_analysed(client):
    response = client.post(
        "/api/v1/document-checks",
        files={
            "file": (
                "policy.docx",
                _docx_bytes(POLICY),
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
    )
    assert response.status_code == 200, response.text
    assert response.json()["findings"]
