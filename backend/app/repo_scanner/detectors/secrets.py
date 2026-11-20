"""Secrets detector: regex patterns for keys/tokens/private keys.

All matched values are REDACTED in every finding output (the excerpt never
contains the secret). Recommended action is always rotation; severity high;
human review required.
"""

from __future__ import annotations

import re
from typing import Any

from app.repo_scanner.github_client import RepoFile

CHECK_ID = "SEC-001"

PATTERNS: list[tuple[str, re.Pattern]] = [
    ("AWS access key id", re.compile(r"AKIA[0-9A-Z]{16}")),
    ("GitHub token", re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}")),
    ("Stripe secret key", re.compile(r"sk_live_[A-Za-z0-9]{10,}")),
    (
        "private key block",
        re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    ),
    (
        "hardcoded credential assignment",
        re.compile(
            r"(?i)\b((?:api|access|secret|db|aws|stripe|client|auth|session)[_-]*"
            r"(?:key|token|secret|password|passwd|credentials?)[a-z0-9_-]*)"
            r"(\s*[=:]\s*)['\"]?[A-Za-z0-9_\-/+=.]{8,}['\"]?"
        ),
    ),
]

# Redaction applied to the excerpt before it leaves this module.
_REDACT = re.compile(r"(AKIA[0-9A-Z]{16}|gh[pousr]_[A-Za-z0-9]{20,}|sk_live_[A-Za-z0-9]{10,})")


def redact_line(line: str) -> str:
    """Redact well-known secret shapes from a single line of output."""
    redacted = _REDACT.sub("***REDACTED***", line)
    redacted = re.sub(
        r"(?i)\b((?:api|access|secret|db|aws|stripe|client|auth|session)[_-]*"
        r"(?:key|token|secret|password|passwd|credentials?)[a-z0-9_-]*)"
        r"(\s*[=:]\s*)['\"]?[A-Za-z0-9_\-/+=.]{8,}['\"]?",
        lambda m: f"{m.group(1)}{m.group(2)}***REDACTED***",
        redacted,
    )
    redacted = re.sub(
        r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*",
        "-----BEGIN PRIVATE KEY----- ***REDACTED***",
        redacted,
    )
    return redacted


def run(inventory: list[RepoFile]) -> list[dict[str, Any]]:
    """Scan text files for secret patterns; return redacted findings."""
    findings: list[dict[str, Any]] = []
    for repo_file in inventory:
        if repo_file.binary or not repo_file.content:
            continue
        for line_number, line in enumerate(repo_file.content.splitlines(), start=1):
            for label, pattern in PATTERNS:
                if not pattern.search(line):
                    continue
                findings.append(
                    {
                        "check_id": CHECK_ID,
                        "rule_id": f"REPO-{CHECK_ID}",
                        "severity": "high",
                        "confidence": 0.9,
                        "file_path": repo_file.path,
                        "line_range": [line_number, line_number],
                        "summary": (
                            f"possible {label} committed in {repo_file.path} "
                            f"(line {line_number})"
                        ),
                        "evidence": [
                            {
                                "excerpt": redact_line(line.strip()),
                                "source_reference": repo_file.path,
                                "rule_version": "v1",
                                "explanation": (
                                    "regex match; secret value redacted, "
                                    "rotation recommended"
                                ),
                            }
                        ],
                        "recommended_action": (
                            f"Rotate the exposed {label} immediately, remove "
                            "it from the repository and history, and move the "
                            "value to a secret manager."
                        ),
                        "requires_human_review": True,
                    }
                )
    return findings
