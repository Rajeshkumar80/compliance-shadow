"""Code analyst agent (deterministic).

Turns static scan findings into a prioritised, evidence-backed review queue.
It groups observations by ``check_id``, attaches the documented code rule, and
keeps the safety boundary: observations only, never a legal determination.
"""

from __future__ import annotations

from typing import Any

from app.repo_scanner.rule_set import get_code_rule

_SEVERITY_ORDER = {"critical": 0, "high": 1, "medium": 2, "low": 3, "info": 4}


def analyse_scan(findings: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Group raw findings by check and return an ordered analysis."""
    grouped: dict[str, dict[str, Any]] = {}
    for finding in findings:
        check_id = finding.get("check_id") or "UNKNOWN"
        entry = grouped.setdefault(
            check_id,
            {
                "check_id": check_id,
                "severity": finding.get("severity", "medium"),
                "files": [],
                "evidence": [],
                "occurrences": 0,
            },
        )
        entry["occurrences"] += 1
        path = finding.get("file_path")
        if path and path not in entry["files"]:
            entry["files"].append(path)
        for item in finding.get("evidence", []):
            if item.get("excerpt"):
                entry["evidence"].append(
                    {
                        "file_path": path,
                        "line_range": finding.get("line_range"),
                        "excerpt": item["excerpt"],
                    }
                )

    analysis: list[dict[str, Any]] = []
    for check_id, entry in grouped.items():
        rule = get_code_rule(check_id) or {}
        analysis.append(
            {
                **entry,
                "title": rule.get("title", check_id),
                "category": rule.get("category", "general"),
                "explanation": (
                    f"{entry['occurrences']} static observation(s) of "
                    f"'{rule.get('title', check_id)}' in "
                    f"{len(entry['files'])} file(s). A human reviewer must "
                    "decide whether the pattern is in scope and remediated."
                ),
                "remediation": rule.get("remediation"),
                "requires_human_review": True,
                "classification": "detected_pattern",
            }
        )

    return sorted(
        analysis,
        key=lambda item: (
            _SEVERITY_ORDER.get(item["severity"].lower(), 9),
            item["check_id"],
        ),
    )


__all__ = ["analyse_scan"]
