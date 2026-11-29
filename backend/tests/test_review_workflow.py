"""T21: human review changes finding status and is permanently audited."""

from __future__ import annotations

import pytest

import app.db.local_store as store
from app.db.local_store import DEFAULT_ORG_ID
from app.repository.local_repository import LocalRepository

POLICY = (
    "Data Protection Policy. The company does not notify the Data Protection "
    "Board of any personal data breach. Records are retained for 30 days only. "
    "Consent is obtained from data principals before processing personal data."
)


def _upload_and_get_finding(client) -> dict:
    uploaded = client.post(
        "/api/v1/document-checks",
        files={"file": ("policy.txt", POLICY.encode("utf-8"), "text/plain")},
        data={"jurisdiction": "IN"},
    )
    assert uploaded.status_code == 200, uploaded.text
    findings = client.get("/api/v1/findings?limit=100").json()["items"]
    assert findings
    return findings[0]


@pytest.mark.parametrize(
    ("decision", "expected_status"),
    [("approve", "approved"), ("reject", "rejected"), ("amend", "amended")],
)
def test_review_updates_status_and_records_audit(client, decision, expected_status):
    finding = _upload_and_get_finding(client)

    response = client.post(
        f"/api/v1/findings/{finding['finding_id']}/review",
        json={"decision": decision, "reviewer_note": f"{decision} after reading evidence"},
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["status"] == expected_status
    assert body["decision"] == decision

    stored = client.get(f"/api/v1/findings/{finding['finding_id']}").json()
    assert stored["status"] == expected_status

    session = store.SessionLocal()
    try:
        decisions, total = LocalRepository(session).list_review_decisions(
            finding["finding_id"], DEFAULT_ORG_ID
        )
    finally:
        session.close()
    assert total == 1
    assert decisions[0].decision == decision
    assert decisions[0].reviewer_note == f"{decision} after reading evidence"
    assert decisions[0].created_at is not None


def test_unknown_finding_cannot_be_reviewed(client):
    response = client.post(
        "/api/v1/findings/FND-does-not-exist/review",
        json={"decision": "approve"},
    )
    assert response.status_code == 404


def test_review_rejects_unknown_decision(client):
    finding = _upload_and_get_finding(client)
    response = client.post(
        f"/api/v1/findings/{finding['finding_id']}/review",
        json={"decision": "publish"},
    )
    assert response.status_code == 422
    stored = client.get(f"/api/v1/findings/{finding['finding_id']}").json()
    assert stored["status"] != "published"
