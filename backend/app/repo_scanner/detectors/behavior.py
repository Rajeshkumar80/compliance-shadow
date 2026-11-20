"""Behavior detector: routes, forms, tracking/telemetry, cookies, and
privacy-policy references. Purely static analysis — no code execution."""

from __future__ import annotations

import re
from typing import Any

from app.repo_scanner.github_client import RepoFile

ROUTE_PATTERN = re.compile(
    r"(?:app|router|api)\.(?:get|post|put|delete|patch|head)\(\s*[\"']([^\"']+)[\"']"
    r"|<Route\s+[^>]*path=[\"']([^\"']+)[\"']"
)
FORM_PATTERN = re.compile(r"<form|Form\b|wtforms|django\.forms")
TRACKING_PATTERN = re.compile(
    r"set_cookie|document\.cookie|gtag\(|dataLayer|telemetry|sentry|"
    r"posthog|track\("
)
PRIVACY_REFERENCE = re.compile(r"privacy[ _-]?(policy|notice|statement)", re.I)


def _lines_of(content: str, pattern: re.Pattern) -> list[tuple[int, str]]:
    hits = []
    for line_number, line in enumerate(content.splitlines(), start=1):
        if pattern.search(line):
            hits.append((line_number, line))
    return hits


def run(inventory: list[RepoFile]) -> list[dict[str, Any]]:
    """Inventory routes/forms/tracking/cookies; flag missing privacy reference."""
    findings: list[dict[str, Any]] = []
    text_files = [f for f in inventory if not f.binary and f.content]

    routes: list[str] = []
    forms: list[str] = []
    tracking: list[str] = []

    for repo_file in text_files:
        for line_number, line in enumerate(repo_file.content.splitlines(), 1):
            match = ROUTE_PATTERN.search(line)
            if match:
                route = match.group(1) or match.group(2)
                routes.append(f"{repo_file.path}:{route} (line {line_number})")
            if FORM_PATTERN.search(line):
                forms.append(f"{repo_file.path} (line {line_number})")
            if TRACKING_PATTERN.search(line):
                tracking.append(f"{repo_file.path} (line {line_number})")

    if routes:
        findings.append(
            _behavior_finding(
                "BHV-001",
                "low",
                0.9,
                "routes.py",
                [1, 1],
                f"{len(routes)} HTTP route(s) detected in the repository",
                "; ".join(routes[:5]),
                "Confirm the route inventory matches the data-processing "
                "register.",
                False,
            )
        )
    if forms:
        findings.append(
            _behavior_finding(
                "BHV-002",
                "low",
                0.8,
                forms[0].split(" ")[0],
                [1, 1],
                f"{len(forms)} form-handling location(s) detected",
                "; ".join(forms[:5]),
                "Ensure every collecting form shows a consent notice and "
                "links the privacy policy.",
                True,
            )
        )
    if tracking:
        findings.append(
            _behavior_finding(
                "BHV-003",
                "medium",
                0.8,
                tracking[0].split(" ")[0],
                [1, 1],
                f"{len(tracking)} tracking/telemetry/cookie usage(s) detected",
                "; ".join(tracking[:5]),
                "Disclose tracking in the privacy notice; gate on consent and "
                "set an explicit expiry.",
                True,
            )
        )

    has_privacy_reference = any(
        PRIVACY_REFERENCE.search(f.content) for f in text_files
    )
    if not has_privacy_reference:
        findings.append(
            _behavior_finding(
                "BHV-004",
                "medium",
                0.7,
                (text_files[0].path if text_files else "repository"),
                [1, 1],
                "no privacy-policy reference found anywhere in the scanned text",
                "no file in the scanned inventory mentions a privacy policy",
                "Publish a privacy policy and link it from the application "
                "(footer, signup, forms).",
                True,
            )
        )

    return findings


def _behavior_finding(
    check_id: str,
    severity: str,
    confidence: float,
    file_path: str,
    line_range: list[int],
    summary: str,
    excerpt: str,
    recommended_action: str,
    requires_human_review: bool,
) -> dict[str, Any]:
    return {
        "check_id": check_id,
        "rule_id": f"REPO-{check_id}",
        "severity": severity,
        "confidence": confidence,
        "file_path": file_path,
        "line_range": line_range,
        "summary": summary,
        "evidence": [
            {
                "excerpt": excerpt[:300],
                "source_reference": file_path,
                "rule_version": "v1",
                "explanation": "static pattern analysis; no code executed",
            }
        ],
        "recommended_action": recommended_action,
        "requires_human_review": requires_human_review,
    }
