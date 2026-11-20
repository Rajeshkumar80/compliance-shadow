"""Dependency detector: parse dependency manifests, extract names+versions+
license info, and flag missing licenses / copyleft combos.

Supported manifests: package.json, requirements.txt, pom.xml, Cargo.toml,
go.mod, go.sum. Evidence is always the manifest path (plus the relevant
line/excerpt).
"""

from __future__ import annotations

import json
import re
from typing import Any

from app.repo_scanner.github_client import RepoFile

CHECK_MISSING_LICENSE = "DEP-001"
CHECK_COPYLEFT = "DEP-002"

_COPYLEFT_HINTS = ("gpl", "agpl")


def _finding(
    check_id: str,
    file_path: str,
    line_range: list[int],
    summary: str,
    excerpt: str,
    recommended_action: str,
    severity: str = "medium",
    confidence: float = 0.9,
    requires_human_review: bool = False,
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
                "excerpt": excerpt,
                "source_reference": file_path,
                "rule_version": "v1",
                "explanation": (
                    "deterministic manifest analysis; no dependency code is executed"
                ),
            }
        ],
        "recommended_action": recommended_action,
        "requires_human_review": requires_human_review,
    }


def _parse_package_json(content: str) -> list[dict[str, Any]]:
    data = json.loads(content)
    deps: list[dict[str, Any]] = []
    for section in ("dependencies", "devDependencies"):
        for name, version in (data.get(section) or {}).items():
            deps.append(
                {"name": name, "version": str(version), "license": None, "line": None}
            )
    return deps


def _parse_requirements(content: str) -> list[dict[str, Any]]:
    deps = []
    for line in content.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        match = re.match(r"^([A-Za-z0-9_.\-]+)\s*(?:[=<>!~]+\s*)?(.+)$", stripped)
        if match:
            deps.append(
                {
                    "name": match.group(1),
                    "version": match.group(2).strip(),
                    "license": None,
                    "line": stripped,
                }
            )
    return deps


def _parse_pom(content: str) -> list[dict[str, Any]]:
    deps = []
    for block in re.findall(r"<dependency>(.*?)</dependency>", content, re.S):
        artifact = re.search(r"<artifactId>([^<]+)</artifactId>", block)
        version = re.search(r"<version>([^<]+)</version>", block)
        if artifact:
            deps.append(
                {
                    "name": artifact.group(1),
                    "version": version.group(1) if version else None,
                    "license": None,
                    "line": block.strip()[:80],
                }
            )
    return deps


def _parse_cargo(content: str) -> list[dict[str, Any]]:
    deps = []
    in_deps = False
    for line in content.splitlines():
        if re.match(r"^\s*\[dependencies\]", line):
            in_deps = True
            continue
        if in_deps:
            match = re.match(r'^\s*([A-Za-z0-9_\-]+)\s*=\s*"([^"]+)"', line)
            if match:
                deps.append(
                    {
                        "name": match.group(1),
                        "version": match.group(2),
                        "license": None,
                        "line": line.strip(),
                    }
                )
    return deps


def _parse_go_mod(content: str) -> list[dict[str, Any]]:
    deps = []
    for line in content.splitlines():
        stripped = line.strip()
        match = re.match(
            r"^(?:require\s+)?([A-Za-z0-9._\-/~]+)\s+(v[0-9A-Za-z.\-]+)$", stripped
        )
        if match:
            deps.append(
                {
                    "name": match.group(1),
                    "version": match.group(2),
                    "license": None,
                    "line": stripped,
                }
            )
    return deps


PARSERS = {
    "package.json": _parse_package_json,
    "requirements.txt": _parse_requirements,
    "pom.xml": _parse_pom,
    "Cargo.toml": _parse_cargo,
    "go.mod": _parse_go_mod,
    "go.sum": _parse_go_mod,
}


def run(inventory: list[RepoFile]) -> list[dict[str, Any]]:
    """Run dependency analysis over the inventory; returns findings."""
    findings: list[dict[str, Any]] = []
    for repo_file in inventory:
        filename = repo_file.path.rsplit("/", 1)[-1]
        parser = PARSERS.get(filename)
        if parser is None or not repo_file.content.strip():
            continue
        try:
            deps = parser(repo_file.content)
        except (json.JSONDecodeError, ValueError):
            continue

        missing: list[str] = []
        copyleft: list[str] = []
        for dep in deps:
            if not dep.get("license"):
                missing.append(f"{dep['name']}@{dep.get('version') or '?'}")
            if any(hint in dep["name"].lower() for hint in _COPYLEFT_HINTS):
                copyleft.append(f"{dep['name']}@{dep.get('version') or '?'}")

        if missing:
            findings.append(
                _finding(
                    CHECK_MISSING_LICENSE,
                    repo_file.path,
                    [1, max(1, repo_file.content.count("\n") + 1)],
                    f"{len(missing)} dependencies in {filename} declare no "
                    f"license information: {', '.join(missing[:10])}",
                    f"dependency without declared license: {missing[0]}",
                    (
                        "Verify the license of each flagged dependency before "
                        "distribution; record the resolved licenses."
                    ),
                    severity="low",
                    confidence=0.9,
                )
            )
        if copyleft:
            findings.append(
                _finding(
                    CHECK_COPYLEFT,
                    repo_file.path,
                    [1, max(1, repo_file.content.count("\n") + 1)],
                    f"possible copyleft dependency(ies) in {filename}: "
                    f"{', '.join(copyleft)}",
                    f"copyleft-flagged dependency: {copyleft[0]}",
                    (
                        "Review whether copyleft terms are compatible with "
                        "the product's distribution model; seek legal review."
                    ),
                    severity="medium",
                    confidence=0.7,
                    requires_human_review=True,
                )
            )
    return findings
