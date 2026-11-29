"""T25: code analyst groups scan findings with evidence and documented rules."""

from __future__ import annotations

from app.agents.code_analyst import analyse_scan
from app.repo_scanner.detectors import ALL_DETECTORS
from app.repo_scanner.github_client import seeded_inventory


def test_analysis_is_prioritised_and_evidence_backed():
    findings = []
    for detector in ALL_DETECTORS:
        findings.extend(detector.run(seeded_inventory()))

    analysis = analyse_scan(findings)

    assert analysis
    severities = [item["severity"] for item in analysis]
    order = {"critical": 0, "high": 1, "medium": 2, "low": 3, "info": 4}
    assert severities == sorted(severities, key=lambda value: order.get(value, 9))

    secret = next(item for item in analysis if item["check_id"] == "SEC-001")
    assert secret["severity"] == "high"
    assert secret["requires_human_review"] is True
    assert secret["classification"] == "detected_pattern"
    assert secret["files"]
    assert secret["evidence"]
    assert secret["remediation"]
    assert "***REDACTED***" in secret["evidence"][0]["excerpt"]


def test_empty_scan_returns_empty_analysis():
    assert analyse_scan([]) == []
