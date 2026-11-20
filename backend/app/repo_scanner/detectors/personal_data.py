"""Personal-data detector: emails, location access, analytics/trackers,
identifiers, and form collection. Evidence is always the code path + excerpt."""

from __future__ import annotations

import re
from typing import Any

from app.repo_scanner.github_client import RepoFile

CHECKS: list[tuple[str, str, re.Pattern, str, str, float]] = [
    (
        "PD-001",
        "email address collection",
        re.compile(
            r"input[^>]*type=[\"']email[\"']|name=[\"']email[\"']|"
            r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"
        ),
        "low",
        "Disclose the collection purpose and obtain consent where required.",
        0.7,
    ),
    (
        "PD-002",
        "device geolocation access",
        re.compile(r"navigator\.geolocation|getCurrentPosition|watchPosition"),
        "medium",
        "Confirm a lawful basis and prominent consent flow before location access.",
        0.9,
    ),
    (
        "PD-003",
        "analytics/tracking integration",
        re.compile(
            r"google-analytics|gtag\(|mixpanel|segment\.com|segment\.io|"
            r"amplitude|hotjar|dataLayer"
        ),
        "low",
        "Disclose analytics in the privacy notice and gate on consent.",
        0.8,
    ),
    (
        "PD-004",
        "personal identifier collection",
        re.compile(
            r"advertisingId|deviceId|device_id|fingerprint|ipAddress|"
            r"ip_address|userAgent"
        ),
        "low",
        "Minimise identifier collection and document retention limits.",
        0.7,
    ),
]


def run(inventory: list[RepoFile]) -> list[dict[str, Any]]:
    """Scan for personal-data collection; returns findings with code-path evidence."""
    findings: list[dict[str, Any]] = []
    for repo_file in inventory:
        if repo_file.binary or not repo_file.content:
            continue
        lines = repo_file.content.splitlines()
        for check_id, label, pattern, severity, action, confidence in CHECKS:
            for line_number, line in enumerate(lines, start=1):
                match = pattern.search(line)
                if not match:
                    continue
                findings.append(
                    {
                        "check_id": check_id,
                        "rule_id": f"REPO-{check_id}",
                        "severity": severity,
                        "confidence": confidence,
                        "file_path": repo_file.path,
                        "line_range": [line_number, line_number],
                        "summary": (
                            f"possible {label} in {repo_file.path} "
                            f"(line {line_number})"
                        ),
                        "evidence": [
                            {
                                "excerpt": line.strip()[:200],
                                "source_reference": repo_file.path,
                                "rule_version": "v1",
                                "explanation": (
                                    "static pattern match on source line; "
                                    "no code executed"
                                ),
                            }
                        ],
                        "recommended_action": action,
                        "requires_human_review": True,
                    }
                )
    return findings
