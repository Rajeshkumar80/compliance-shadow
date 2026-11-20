"""Repository Analysis Agent node.

Input: repository URL, selected jurisdiction and policy profile.
Responsibility: select the appropriate scanners, run the read-only scan,
and collect scan evidence for downstream agents.

Safety boundary (README §7): the agent **cannot** execute untrusted
repository code and **cannot** write to the user's GitHub repository. The
scan tool is statically analysed, SSRF-allowlisted to github.com, and only
ever issues read-only GET requests.
"""

from __future__ import annotations

from typing import Any, Optional

from app.agents.schemas import EvidenceItem, RepoAnalysisResult
from app.agents.state import AgentState
from app.agents.tools import Tool

SCANNERS = [
    "dependencies",
    "secrets",
    "personal_data",
    "assets",
    "behavior",
]


def _scan_tool(tools: list[Tool]) -> Optional[Tool]:
    for tool in tools:
        if tool.name == "run_repo_scan":
            return tool
    return None


def repository_analysis_node(tools: list[Tool]) -> Any:
    """Build the LangGraph node callable."""

    def node(state: AgentState) -> dict[str, Any]:
        repo_url = state.get("repo_url")
        if not repo_url:
            result = RepoAnalysisResult(
                repository_url=None,
                selected_scanners=[],
                files_scanned=0,
                findings_raised=0,
                evidence=[],
                confidence=0.0,
            )
            return {
                "repo_evidence": [],
                "repo_analysis": result.model_dump(mode="json"),
            }

        scan_tool = _scan_tool(tools)
        if scan_tool is None:
            raise RuntimeError(
                "repository_analysis node requires the run_repo_scan tool"
            )

        scan = scan_tool.fn(
            repo_url,
            jurisdiction=state.get("jurisdiction"),
            policy_profile=state.get("policy_profile"),
            organisation_id=state.get("organisation_id", "ORG001"),
        )

        findings = scan.get("findings") or []
        # Repo evidence: the scanner findings, annotated with the repo URL
        # so every downstream citation has a source.
        repo_evidence = []
        for finding in findings:
            item = dict(finding)
            item["repository_url"] = scan.get("repository_url")
            item["commit_hash"] = scan.get("commit_hash")
            repo_evidence.append(item)

        evidence = [
            EvidenceItem(
                source_url=scan.get("repository_url"),
                rule_version=entry.get("rule_version", "v1")
                if isinstance(entry, dict)
                else "v1",
                file_path=(
                    entry.get("source_reference")
                    if isinstance(entry, dict)
                    else None
                ),
                excerpt=(
                    entry.get("excerpt") if isinstance(entry, dict) else None
                ),
            )
            for finding in findings[:5]
            for entry in (finding.get("evidence") or [])
        ]

        result = RepoAnalysisResult(
            repository_url=scan.get("repository_url"),
            selected_scanners=list(SCANNERS),
            files_scanned=max(len({f.get("file_path") for f in findings}), 0)
            or 0,
            findings_raised=len(findings),
            evidence=evidence,
            confidence=0.9 if findings else 0.2,
        )

        return {
            "repo_evidence": repo_evidence,
            "repo_analysis": result.model_dump(mode="json"),
        }

    return node
