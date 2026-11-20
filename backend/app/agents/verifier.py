"""Independent Verifier node.

Input: ALL findings produced anywhere in the graph.
Responsibility: check that every finding has a **source**, an **evidence
location**, a **rule version**, and a **confidence** label; flag (and drop)
incomplete findings for human review.

Safety boundary (README §7): the verifier prevents LLM-generated
explanations from being treated as proof — only the structured evidence
fields (source_url, document_version / page / clause_reference /
file_path, rule_version) count; the finding's ``summary`` text is never
accepted as evidence.
"""

from __future__ import annotations

from typing import Any, Optional

from app.agents.schemas import VerifierVerdict
from app.agents.state import AgentState
from app.agents.tools import Tool


def _has_evidence_location(item: dict[str, Any]) -> bool:
    """An evidence item must locate its proof somewhere concrete."""
    return any(
        item.get(field)
        for field in (
            "clause_reference",
            "page",
            "file_path",
            "document_version",
        )
    )


def verify_finding(finding: dict[str, Any]) -> tuple[bool, list[str]]:
    """Validate one finding; returns (is_complete, reasons)."""
    reasons: list[str] = []

    if not finding.get("source_url"):
        reasons.append("missing source (source_url)")

    evidence = finding.get("evidence") or []
    located = [item for item in evidence if _has_evidence_location(item)]
    if not evidence:
        reasons.append("missing evidence list")
    elif not located:
        reasons.append("no evidence item carries a location (clause/page/file)")

    if not finding.get("rule_version"):
        reasons.append("missing rule_version")

    confidence = finding.get("confidence")
    if not isinstance(confidence, (int, float)) or isinstance(confidence, bool):
        reasons.append("missing confidence label")
    elif not 0.0 <= float(confidence) <= 1.0:
        reasons.append("confidence out of range [0, 1]")

    return (not reasons), reasons


def verifier_node(tools: list[Tool], repository: Any = None) -> Any:
    """Build the LangGraph node callable."""

    def node(state: AgentState) -> dict[str, Any]:
        findings = state.get("raw_findings", [])
        verified: list[dict[str, Any]] = []
        flagged: list[dict[str, Any]] = []
        reasons: list[str] = []

        for finding in findings:
            complete, why = verify_finding(finding)
            if complete:
                # Verified findings still require human review: the
                # graph never makes the final legal call.
                entry = dict(finding)
                entry["requires_human_review"] = True
                verified.append(entry)
            else:
                entry = dict(finding)
                entry["verifier_reasons"] = why
                entry["requires_human_review"] = True
                flagged.append(entry)
                reasons.append(
                    f"{finding.get('finding_id', '?')}: {'; '.join(why)}"
                )

        verdict = VerifierVerdict(
            total_findings=len(findings),
            verified_count=len(verified),
            flagged_count=len(flagged),
            reasons=reasons,
            human_review_required=True,
        )

        return {
            "verified_findings": verified,
            "flagged_findings": flagged,
            "verifier_verdict": verdict.model_dump(mode="json"),
            "human_review_required": True,
        }

    return node
