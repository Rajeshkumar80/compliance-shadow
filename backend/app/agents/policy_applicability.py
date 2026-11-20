"""Policy Applicability Agent node.

Input: jurisdiction, application context, policy profile, scan evidence.
Responsibility: select the relevant rules, classify each finding as a
``detected_pattern`` (something a scanner observed) versus a
``confirmed_violation`` (a deterministic rule match), and flag missing
facts.

Safety boundary (README §7): the agent **cannot** make legal determinations
without explicit human review — every classification it produces is a
pattern observation; confirmed-violation classifications only come from the
deterministic rules engine (Impact agent), and the result always carries
``human_review_required=True``.
"""

from __future__ import annotations

import uuid
from typing import Any, Optional

from app.agents.llm_gateway import LiteLLMClient
from app.agents.schemas import (
    EvidenceItem,
    FindingDraft,
    PolicyApplicabilityResult,
    SelectedRule,
)
from app.agents.state import AgentState
from app.agents.tools import Tool
from app.agents.tracing import Tracer

PROMPT_VERSION = "policy-applicability-v1"

_MISSING_FACTS = [
    "confirmed violation requires explicit human review",
    "business context (products, shipments) not yet linked to the pattern",
]


def _tool(tools: list[Tool], name: str) -> Optional[Tool]:
    for tool in tools:
        if tool.name == name:
            return tool
    return None


def _draft_from_repo_finding(
    finding: dict[str, Any], repo_url: Optional[str]
) -> FindingDraft:
    """Turn one scanner finding into an agent finding draft.

    Classification is always ``detected_pattern``: the scanner observed a
    pattern; only a deterministic rule match (Impact agent) can raise a
    ``confirmed_violation``.
    """
    evidence_entries = finding.get("evidence") or []
    evidence = [
        EvidenceItem(
            source_url=repo_url,
            document_version=None,
            page=None,
            clause_reference=None,
            rule_version=entry.get("rule_version") or "v1",
            file_path=entry.get("source_reference"),
            excerpt=entry.get("excerpt"),
        )
        for entry in evidence_entries
    ]
    if not evidence:
        # Every finding must still carry a located piece of evidence.
        evidence = [
            EvidenceItem(
                source_url=repo_url,
                rule_version="v1",
                file_path=finding.get("file_path"),
            )
        ]

    return FindingDraft(
        finding_id=f"AGT-{uuid.uuid4()}",
        rule_id=finding.get("rule_id") or "REPO-UNKNOWN",
        rule_version=(evidence_entries[0].get("rule_version") if evidence_entries else "v1") or "v1",
        check_id=finding.get("check_id"),
        severity=finding.get("severity") or "medium",
        confidence=float(finding.get("confidence") or 0.6),
        summary=(
            f"Detected pattern ({finding.get('check_id', 'unknown')}) at "
            f"{finding.get('file_path', 'unknown')}: {finding.get('summary', '')}"
        ),
        classification="detected_pattern",
        source_url=repo_url,
        evidence=evidence,
        recommended_action=finding.get("recommended_action"),
        requires_human_review=True,
    )


def policy_applicability_node(
    gateway: LiteLLMClient,
    tracer: Tracer,
    tools: list[Tool],
    repository: Any = None,
) -> Any:
    """Build the LangGraph node callable."""

    def node(state: AgentState) -> dict[str, Any]:
        organisation_id = state.get("organisation_id", "ORG001")
        candidate = state.get("candidate_change") or {}
        proposal = state.get("regulation_proposal") or {}
        repo_analysis = state.get("repo_analysis") or {}
        repo_url = repo_analysis.get("repository_url") or state.get("repo_url")

        retrieve = _tool(tools, "retrieve_policy_clauses")
        list_rules = _tool(tools, "list_regulatory_rules")

        clauses = []
        if retrieve is not None:
            query = f"{candidate.get('title', '')} {state.get('policy_profile', '')}"
            clauses = retrieve.fn(query, top_k=5, organisation_id=organisation_id)

        rules, _total = list_rules.fn(organisation_id=organisation_id) if list_rules else ([], 0)

        # Rule selection: jurisdiction match (None = no restriction).
        jurisdiction = state.get("jurisdiction")
        selected: list[SelectedRule] = []
        for rule in rules:
            rule_jurisdiction = getattr(rule, "jurisdiction", None)
            if rule_jurisdiction and jurisdiction and rule_jurisdiction != jurisdiction:
                continue
            selected.append(
                SelectedRule(
                    rule_id=rule.rule_id,
                    rule_version=getattr(rule, "version_label", None) or "v1",
                    title=getattr(rule, "title", None),
                    reason=(
                        f"rule jurisdiction "
                        f"{rule_jurisdiction or 'unrestricted'} matches "
                        f"context {jurisdiction or 'unrestricted'}"
                    ),
                )
            )

        # Findings from repo scan evidence — patterns only.
        drafts = [
            _draft_from_repo_finding(f, repo_url)
            for f in state.get("repo_evidence", [])
        ]

        prompt = (
            f"Jurisdiction: {jurisdiction}. Policy profile: "
            f"{state.get('policy_profile')}. Candidate change: "
            f"{proposal.get('title') or candidate.get('title')}. Repo scan "
            f"raised {len(state.get('repo_evidence', []))} patterns. "
            "Classify patterns and list missing facts. Do not make legal "
            "determinations; human review is required."
        )
        mock = {
            "selected_rules": [s.model_dump() for s in selected] or [],
            "classifications": ["detected_pattern"] * len(drafts),
            "missing_facts": list(_MISSING_FACTS),
            "human_review_required": True,
            "confidence": 0.6 if drafts else 0.3,
        }

        with tracer.span("policy_applicability") as meta:
            result = gateway.complete(
                prompt,
                PolicyApplicabilityResult,
                mock=mock,
                prompt_version=PROMPT_VERSION,
            )
            if not gateway.using_mock:
                meta["model_id"] = "litellm"
        tracer.record_run(
            repository,
            organisation_id,
            agent="policy_applicability",
            model_id="mock-llm" if gateway.using_mock else "litellm",
            prompt_version=PROMPT_VERSION,
            latency_ms=meta["latency_ms"],
            token_cost=meta["token_cost"],
        )

        return {
            "retrieved_clauses": clauses,
            "applicability": result.model_dump(mode="json"),
            "raw_findings": [d.model_dump(mode="json") for d in drafts],
        }

    return node
