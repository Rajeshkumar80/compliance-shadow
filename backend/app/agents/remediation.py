"""Remediation Agent node.

Input: reviewed finding and its evidence.
Responsibility: draft a checklist, code patch, or pull-request
description, including tests where possible.

Safety boundary (README §7): the agent only drafts — ``requires_human_approval``
is always ``True`` and no consequential external action (commit, PR, issue)
is ever taken by the agent.
"""

from __future__ import annotations

from typing import Any, Optional

from app.agents.llm_gateway import LiteLLMClient
from app.agents.schemas import RemediationProposalModel
from app.agents.state import AgentState
from app.agents.tools import Tool
from app.agents.tracing import Tracer

PROMPT_VERSION = "remediation-v1"


def _mock_for_finding(finding: dict[str, Any]) -> dict[str, Any]:
    rule = finding.get("rule_id", "unknown")
    version = finding.get("rule_version", "v1")
    action = finding.get("recommended_action") or finding.get("summary") or ""
    classification = finding.get("classification", "detected_pattern")
    return {
        "finding_id": finding.get("finding_id", ""),
        "checklist": [
            f"Confirm the finding against rule {rule} version {version} with a human reviewer.",
            f"Complete: {action}",
            "Re-run the repository scan to confirm the pattern is resolved.",
        ],
        "patch": None,
        "pr_description": (
            f"Remediate {classification} for rule {rule} (version {version}): "
            f"{action}"
        ),
        "tests": [
            "Add a regression test asserting the flagged pattern no longer occurs.",
        ],
        "requires_human_approval": True,
        "confidence": 0.5,
    }


def remediation_node(
    gateway: LiteLLMClient,
    tracer: Tracer,
    tools: list[Tool],
    repository: Any = None,
) -> Any:
    """Build the LangGraph node callable."""

    def node(state: AgentState) -> dict[str, Any]:
        organisation_id = state.get("organisation_id", "ORG001")
        findings = state.get("raw_findings", [])

        proposals = []
        for finding in findings:
            prompt = (
                f"Draft remediation for finding {finding.get('finding_id')} "
                f"(rule {finding.get('rule_id')} version "
                f"{finding.get('rule_version')}, classification "
                f"{finding.get('classification')}): "
                f"{finding.get('summary', '')}. "
                "Produce a checklist, optional patch, PR description and "
                "tests. Human approval is required before execution."
            )
            mock = _mock_for_finding(finding)
            with tracer.span("remediation") as meta:
                proposal = gateway.complete(
                    prompt,
                    RemediationProposalModel,
                    mock=mock,
                    prompt_version=PROMPT_VERSION,
                )
                if not gateway.using_mock:
                    meta["model_id"] = "litellm"
            tracer.record_run(
                repository,
                organisation_id,
                agent="remediation",
                model_id="mock-llm" if gateway.using_mock else "litellm",
                prompt_version=PROMPT_VERSION,
                latency_ms=meta["latency_ms"],
                token_cost=meta["token_cost"],
            )
            # Safety boundary: drafting only.
            proposal.requires_human_approval = True
            proposals.append(proposal.model_dump(mode="json"))

        return {"remediation_proposals": proposals}

    return node
