"""FEAT-004 verification: the FastAPI v1 API layer.

Runs against the isolated temp SQLite DB from ``conftest.py`` with no cloud
keys. The GitHub client is stubbed to the seeded offline inventory so the
repo-scan job never touches the network.
"""

from __future__ import annotations

from app.db.local_store import DEFAULT_ORG_ID


def test_create_and_get_organisation(client):
    response = client.post(
        "/api/v1/organisations",
        json={"name": "Test Exports", "jurisdiction": "IN", "policy_profile": "default"},
    )
    assert response.status_code == 201, response.text
    created = response.json()
    assert created["name"] == "Test Exports"
    assert created["access_token"]

    fetched = client.get(f"/api/v1/organisations/{created['organisation_id']}")
    assert fetched.status_code == 200
    assert fetched.json()["organisation_id"] == created["organisation_id"]


def test_get_organisation_404_is_structured(client):
    response = client.get("/api/v1/organisations/NOPE")
    assert response.status_code == 404
    body = response.json()
    assert body["error_code"] == "NOT_FOUND"
    assert body["request_id"]
    assert "Traceback" not in response.text


def test_lists_are_paginated(client):
    for path in ("/api/v1/sources", "/api/v1/findings", "/api/v1/regulatory-changes"):
        response = client.get(path)
        assert response.status_code == 200, (path, response.text)
        body = response.json()
        assert set(body) >= {"items", "total", "limit", "offset"}
        assert body["limit"] == 20

    changes = client.get("/api/v1/regulatory-changes").json()
    assert any(c["change_id"] == "CHANGE001" for c in changes["items"])


def test_impact_assessment_on_seeded_change(client):
    response = client.post(
        "/api/v1/impact-assessments",
        json={
            "organisation_id": DEFAULT_ORG_ID,
            "regulatory_change_id": "CHANGE001",
            "record_scope": {"shipment_ids": ["SHIP001"]},
        },
    )
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["affected_records"] == ["SHIP001"]
    assert body["findings"]
    assert all(f["requires_human_review"] for f in body["findings"])


def test_repo_scan_job_and_findings(client, monkeypatch):
    from app.repo_scanner.github_client import GitHubClient, seeded_inventory

    monkeypatch.setattr(
        GitHubClient, "get_inventory", lambda self, *a, **k: seeded_inventory()
    )

    response = client.post(
        "/api/v1/repo-scans",
        json={
            "url": "https://github.com/example-org/storefront",
            "jurisdiction": "IN",
            "policy_profile": "default",
        },
    )
    assert response.status_code == 202, response.text
    job_id = response.json()["job_id"]

    status = client.get(f"/api/v1/repo-scans/{job_id}")
    assert status.status_code == 200, status.text
    body = status.json()
    assert body["status"] == "completed"
    assert body["findings"], "seeded inventory should raise findings"
    finding = body["findings"][0]
    for key in (
        "finding_id",
        "check_id",
        "severity",
        "confidence",
        "summary",
        "evidence",
        "recommended_action",
        "requires_human_review",
    ):
        assert key in finding
    assert finding["evidence"]


def test_finding_review_updates_status(client, monkeypatch):
    from app.repo_scanner.github_client import GitHubClient, seeded_inventory

    monkeypatch.setattr(
        GitHubClient, "get_inventory", lambda self, *a, **k: seeded_inventory()
    )
    job_id = client.post(
        "/api/v1/repo-scans", json={"url": "https://github.com/example-org/storefront"}
    ).json()["job_id"]
    findings = client.get(f"/api/v1/repo-scans/{job_id}").json()["findings"]
    finding_id = findings[0]["finding_id"]

    reviewed = client.post(
        f"/api/v1/findings/{finding_id}/review",
        json={"decision": "approve", "reviewer_note": "Evidence checked."},
    )
    assert reviewed.status_code == 200, reviewed.text
    assert reviewed.json()["status"] == "approved"

    detail = client.get(f"/api/v1/findings/{finding_id}").json()
    assert detail["status"] == "approved"


def test_non_github_url_rejected_before_fetch(client):
    response = client.post(
        "/api/v1/repo-scans", json={"url": "https://evil.example.com/x/y"}
    )
    assert response.status_code == 400
    body = response.json()
    assert body["error_code"] == "BAD_REQUEST"
    assert body["request_id"]
    assert "SSRF" in body["message"]


def test_validation_error_is_structured(client):
    response = client.post("/api/v1/organisations", json={})
    assert response.status_code == 422
    body = response.json()
    assert body["error_code"] == "VALIDATION_ERROR"
    assert body["request_id"]
    assert body["details"]


def test_regulatory_rules_library_lists_all_jurisdictions(client):
    response = client.get("/api/v1/regulatory-rules")
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["total"] >= 7
    jurisdictions = {item["jurisdiction"] for item in body["items"]}
    assert {"IN", "EU", "US"} <= jurisdictions
    assert all(item["evidence"] for item in body["items"])

    india = client.get(
        "/api/v1/regulatory-rules", params={"jurisdiction": "IN"}
    )
    assert india.status_code == 200
    india_body = india.json()
    assert india_body["total"] >= 3
    assert {item["jurisdiction"] for item in india_body["items"]} == {"IN"}


def test_report_for_scan(client, monkeypatch):
    from app.repo_scanner.github_client import GitHubClient, seeded_inventory
    from app.repository.local_repository import LocalRepository
    from app.db import local_store

    monkeypatch.setattr(
        GitHubClient, "get_inventory", lambda self, *a, **k: seeded_inventory()
    )
    job_id = client.post(
        "/api/v1/repo-scans", json={"url": "https://github.com/example-org/storefront"}
    ).json()["job_id"]
    scan_id = client.get(f"/api/v1/repo-scans/{job_id}").json()["scan_id"]

    report = client.get(f"/api/v1/reports/{scan_id}")
    assert report.status_code == 200, report.text
    body = report.json()
    assert body["content"]["findings"]
    assert body["content"]["scanner_versions"]
