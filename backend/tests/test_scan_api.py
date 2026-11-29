"""T26: scan API exposes job status, findings, and analyst view."""

from __future__ import annotations


def _start_scan(client, monkeypatch):
    from app.repo_scanner.github_client import GitHubClient, seeded_inventory

    monkeypatch.setattr(
        GitHubClient, "get_inventory", lambda self, *a, **k: seeded_inventory()
    )
    response = client.post(
        "/api/v1/repo-scans",
        json={
            "url": "https://github.com/example-org/storefront",
            "jurisdiction": "IN",
            "policy_profile": "ecommerce",
        },
    )
    assert response.status_code == 202, response.text
    return response.json()["job_id"]


def test_scan_job_returns_findings_and_analysis(client, monkeypatch):
    job_id = _start_scan(client, monkeypatch)

    status = client.get(f"/api/v1/repo-scans/{job_id}")
    assert status.status_code == 200, status.text
    assert status.json()["status"] == "completed"
    assert status.json()["findings"]

    analysis = client.get(f"/api/v1/repo-scans/{job_id}/analysis")
    assert analysis.status_code == 200, analysis.text
    body = analysis.json()
    assert body["status"] == "completed"
    assert body["analysis"]
    first = body["analysis"][0]
    assert first["check_id"]
    assert first["title"]
    assert first["requires_human_review"] is True
    assert first["evidence"]


def test_unknown_scan_job_is_404(client):
    assert client.get("/api/v1/repo-scans/JOB-does-not-exist").status_code == 404
    assert (
        client.get("/api/v1/repo-scans/JOB-does-not-exist/analysis").status_code
        == 404
    )
