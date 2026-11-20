"""Tests for the repo scanner: SSRF allowlist, offline scan, detectors."""

import httpx
import pytest

from app.repo_scanner.github_client import GitHubClient, seeded_inventory
from app.repo_scanner.scanner import run_scan
from app.repo_scanner.url_validator import InvalidRepoUrlError, validate_repo_url


# ----------------------------------------------------------------------
# URL validator (SSRF allowlist)
# ----------------------------------------------------------------------


def test_url_validator_accepts_github_com():
    parsed = validate_repo_url("https://github.com/foo/bar")
    assert parsed == {
        "owner": "foo",
        "repo": "bar",
        "branch": "main",
        "url": "https://github.com/foo/bar",
    }


def test_url_validator_parses_branch_and_strips_git():
    parsed = validate_repo_url("https://github.com/foo/bar.git/tree/dev")
    assert parsed["owner"] == "foo"
    assert parsed["repo"] == "bar"
    assert parsed["branch"] == "dev"


@pytest.mark.parametrize(
    "url",
    [
        "https://evil.com/foo/bar",
        "https://gitlab.com/foo/bar",
        "http://github.com/foo/bar",  # not https
        "https://user:token@github.com/foo/bar",  # userinfo
        "https://192.168.0.1/foo/bar",  # IP literal
        "https://github.com/foo",  # missing repo
        "https://github.com/",  # missing owner+repo
        "not a url",
        "",
    ],
)
def test_url_validator_rejects_non_github_or_malformed(url):
    with pytest.raises(InvalidRepoUrlError):
        validate_repo_url(url)


# ----------------------------------------------------------------------
# Seeded inventory + offline scan
# ----------------------------------------------------------------------


def offline_github_client() -> GitHubClient:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("offline")

    return GitHubClient(transport=httpx.MockTransport(handler))


def test_seeded_inventory_is_deterministic():
    assert seeded_inventory() == seeded_inventory()


def test_seeded_inventory_covers_detector_inputs():
    paths = {f.path for f in seeded_inventory()}
    assert {"package.json", "requirements.txt", ".env", "src/config.py",
            "src/analytics.js", "src/routes.py", "assets/logo.svg"} <= paths


def test_run_scan_offline_produces_findings_without_network(repo):
    result = run_scan(
        "https://github.com/acme/storefront",
        jurisdiction="IN",
        policy_profile="default",
        repository=repo,
        organisation_id="ORG001",
        client=offline_github_client(),
    )
    checks = {f["check_id"] for f in result["findings"]}
    assert "SEC-001" in checks  # secrets
    assert "DEP-001" in checks  # missing license
    assert "DEP-002" in checks  # copyleft combo
    assert "PD-002" in checks  # geolocation
    assert "PD-003" in checks  # analytics
    assert "AST-001" in checks  # assets
    assert "BHV-004" in checks  # missing privacy reference

    # findings carry the full shape
    for finding in result["findings"]:
        assert finding["severity"] in ("low", "medium", "high", "critical")
        assert 0.0 <= finding["confidence"] <= 1.0
        assert finding["file_path"]
        assert finding["line_range"]
        assert finding["evidence"]
        assert finding["recommended_action"]
        assert isinstance(finding["requires_human_review"], bool)


def test_run_scan_redacts_secret_values_everywhere(repo):
    result = run_scan(
        "https://github.com/acme/storefront",
        jurisdiction="IN",
        policy_profile="default",
        repository=repo,
        organisation_id="ORG001",
        client=offline_github_client(),
    )
    blob = repr(result)
    assert "AKIAIOSFODNN7EXAMPLE" not in blob
    assert "wJalrXUtnFEMI" not in blob
    assert "ghp_16CharToken" not in blob
    assert "sk_live_51Abcdef" not in blob
    assert "s3cr3tPassw0rd123" not in blob
    assert "***REDACTED***" in blob


def test_run_scan_persists_findings_and_evidence(repo):
    result = run_scan(
        "https://github.com/acme/storefront",
        jurisdiction="IN",
        policy_profile="default",
        repository=repo,
        organisation_id="ORG001",
        client=offline_github_client(),
    )
    assert result["scan_id"]
    rows, total = repo.list_repository_findings("ORG001")
    assert total == len(result["findings"])
    for row in rows:
        evidence, etotal = repo.list_finding_evidence(row.finding_id, "ORG001")
        assert etotal >= 1
        assert evidence[0].rule_version
        if row.check_id == "SEC-001":
            assert "***REDACTED***" in evidence[0].excerpt
    scans, stotal = repo.list_repository_scans("ORG001")
    assert stotal == 1
    assert scans[0].status == "completed"


def test_run_scan_rejects_non_github_url(repo):
    with pytest.raises(InvalidRepoUrlError):
        run_scan(
            "https://evil.com/acme/storefront",
            repository=repo,
            organisation_id="ORG001",
        )
