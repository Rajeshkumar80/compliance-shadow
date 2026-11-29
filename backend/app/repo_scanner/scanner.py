"""Repository scan orchestrator.

``run_scan`` validates the URL against the SSRF allowlist, fetches the file
inventory (real GitHub API or seeded offline fallback), runs every detector,
and assembles ``RepositoryFinding`` + ``FindingEvidence`` rows with the full
finding shape from API_DESIGN.md (severity, confidence, status, file_path,
line_range, check_id/rule_id, summary, applicability rationale, evidence,
recommended_action, requires_human_review).

The scanner is strictly static: it NEVER executes repository code, and it
only ever issues read-only GET requests.
"""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Any, Optional

from app.config import get_settings
from app.db.local_store import DEFAULT_ORG_ID
from app.repository.repository import Repository
from app.repo_scanner.detectors import ALL_DETECTORS
from app.repo_scanner.github_client import GitHubClient
from app.repo_scanner.local_scan import external_scanner_status
from app.repo_scanner.url_validator import validate_repo_url

logger = logging.getLogger(__name__)

SCANNER_VERSIONS = {
    "scanner": "0.2.0",
    "dependencies": "0.1.0",
    "secrets": "0.1.0",
    "personal_data": "0.1.0",
    "assets": "0.1.0",
    "behavior": "0.1.0",
    **external_scanner_status(),
}


def run_scan(
    url: str,
    jurisdiction: Optional[str] = None,
    policy_profile: Optional[str] = None,
    repository: Optional[Repository] = None,
    organisation_id: Optional[str] = None,
    client: Optional[GitHubClient] = None,
) -> dict[str, Any]:
    """Run a static scan of a GitHub repository; returns the scan result.

    When ``repository`` is provided, the scan + findings + evidence are
    persisted; otherwise only the in-memory result is returned.
    """
    parsed = validate_repo_url(url)

    org = organisation_id or DEFAULT_ORG_ID
    github = client or GitHubClient(token=get_settings().github_token)
    inventory = github.get_inventory(parsed["owner"], parsed["repo"], parsed["branch"])

    findings: list[dict[str, Any]] = []
    for detector in ALL_DETECTORS:
        detector_findings = detector.run(inventory)
        findings.extend(detector_findings)

    # Applicability rationale (why this scan ran for this org/profile).
    applicability = (
        f"Scanned {parsed['owner']}/{parsed['repo']} (branch "
        f"{parsed['branch']}) under jurisdiction {jurisdiction or 'default'} "
        f"with policy profile {policy_profile or 'default'}; "
        f"{len(inventory)} files inventoried, {len(findings)} findings raised."
    )

    scan_id: Optional[str] = None
    if repository is not None:
        scan = repository.create_repository_scan(
            org,
            {
                "repository_url": parsed["url"],
                "commit_hash": github.last_commit,
                "scan_time": datetime.utcnow(),
                "selected_profile": policy_profile or "default",
                "scanner_versions": dict(SCANNER_VERSIONS),
                "status": "completed",
            },
        )
        scan_id = scan.scan_id

        for finding in findings:
            row = repository.create_repository_finding(
                org,
                scan_id,
                {
                    "check_id": finding["check_id"],
                    "rule_id": finding["rule_id"],
                    "severity": finding["severity"],
                    "confidence": finding["confidence"],
                    "status": "candidate",
                    "file_path": finding["file_path"],
                    "line_range": finding["line_range"],
                    "summary": finding["summary"],
                    "recommended_action": finding["recommended_action"],
                    "requires_human_review": finding["requires_human_review"],
                },
            )
            for evidence in finding["evidence"]:
                repository.create_finding_evidence(
                    org,
                    row.finding_id,
                    {
                        "excerpt": evidence["excerpt"],
                        "source_reference": evidence["source_reference"],
                        "rule_version": evidence["rule_version"],
                        "explanation": evidence["explanation"],
                    },
                )

    logger.info("scan of %s complete: %d findings", parsed["url"], len(findings))

    return {
        "scan_id": scan_id,
        "repository_url": parsed["url"],
        "commit_hash": github.last_commit,
        "applicability": applicability,
        "findings": findings,
    }
