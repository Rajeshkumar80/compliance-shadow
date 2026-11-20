"""Impact Agent node.

Input: validated regulatory changes, business profile and records.
Responsibility: map validated changes onto products / shipments / records
using the deterministic rules engine (dates, jurisdiction, profile,
thresholds), and report the evidence behind every result.

Safety boundary (README §7): the mapping is deterministic — the LLM is only
used to phrase the rationale, never to decide applicability. Every finding
carries the matched record, the rule version, the rule-engine reason, and
clause evidence; a ``confirmed_violation`` classification is only ever the
result of a deterministic rule match.
"""

from __future__ import annotations

import uuid
from datetime import date
from typing import Any, Optional

from app.agents.llm_gateway import LiteLLMClient
from app.agents.schemas import EvidenceItem, FindingDraft, ImpactResult
from app.agents.state import AgentState
from app.agents.tools import Tool
from app.agents.tracing import Tracer

PROMPT_VERSION = "impact-v1"


def _tool(tools: list[Tool], name: str) -> Optional[Tool]:
    for tool in tools:
        if tool.name == name:
            return tool
    return None


def _as_of(state: AgentState) -> date:
    raw = (state.get("candidate_change") or {}).get("effective_date")
    try:
        return date.fromisoformat(str(raw)[:10])
    except (TypeError, ValueError):
        return date.today()


def impact_node(
    gateway: LiteLLMClient,
    tracer: Tracer,
    tools: list[Tool],
    repository: Any = None,
) -> Any:
    """Build the LangGraph node callable."""

    def node(state: AgentState) -> dict[str, Any]:
        organisation_id = state.get("organisation_id", "ORG001")
        list_rules = _tool(tools, "list_regulatory_rules")
        list_records = _tool(tools, "list_business_records")
        list_evidence = _tool(tools, "list_rule_evidence")
        evaluate = _tool(tools, "evaluate_rules")

        rules, _r = list_rules.fn(organisation_id=organisation_id) if list_rules else ([], 0)
        records, _n = list_records.fn(organisation_id=organisation_id) if list_records else ([], 0)

        organisation = None
        if repository is not None:
            organisation = repository.get_organisation(organisation_id)
        profile = {
            "jurisdiction": state.get("jurisdiction")
            or (getattr(organisation, "jurisdiction", None) if organisation else None),
            "policy_profile": state.get("policy_profile")
            or (getattr(organisation, "policy_profile", None) if organisation else "default"),
        }

        matches = []
        if evaluate is not None and records:
            matches = [
                m
                for m in evaluate.fn(rules, records, profile, _as_of(state))
                if m.matched
            ]

        drafts: list[FindingDraft] = []
        rationale: list[str] = []
        change_source = (state.get("candidate_change") or {}).get("source_url")
        proposal_source = (state.get("regulation_proposal") or {}).get("source_url")
        source_url = change_source or proposal_source

        for match in matches:
            evidence: list[EvidenceItem] = []
            if list_evidence is not None:
                rows, _e = list_evidence.fn(
                    match.rule_id, organisation_id=organisation_id
                )
                evidence = [
                    EvidenceItem(
                        source_url=source_url,
                        document_version=getattr(row, "document_version", None),
                        page=getattr(row, "page", None),
                        clause_reference=getattr(row, "clause_reference", None),
                        rule_version=match.rule_version,
                        excerpt=getattr(row, "supporting_excerpt", None),
                    )
                    for row in rows
                ]
            if not evidence:
                # No clause evidence: keep a minimal citation with the
                # rule version and the deterministic reason as excerpt.
                evidence = [
                    EvidenceItem(
                        source_url=source_url,
                        rule_version=match.rule_version,
                        clause_reference="rules-engine",
                        excerpt=match.reason,
                    )
                ]

            drafts.append(
                FindingDraft(
                    finding_id=f"AGT-{uuid.uuid4()}",
                    rule_id=match.rule_id,
                    rule_version=match.rule_version,
                    severity="high",
                    confidence=0.8 if len(evidence) > 1 else 0.6,
                    summary=(
                        f"Validated change maps onto record {match.record_id}: "
                        f"{match.reason}"
                    ),
                    classification="confirmed_violation",
                    source_url=source_url,
                    evidence=evidence,
                    recommended_action=(
                        f"Review record {match.record_id} against rule "
                        f"{match.rule_id} version {match.rule_version}; "
                        "update documentation before the effective date."
                    ),
                    requires_human_review=True,
                )
            )
            rationale.append(
                f"record {match.record_id} matched rule {match.rule_id} "
                f"version {match.rule_version} (deterministic evaluation)"
            )

        prompt = (
            f"{len(drafts)} deterministic rule matches found for change "
            f"'{(state.get('regulation_proposal') or {}).get('title', '')}'. "
            "Phrase the impact rationale. The mapping itself is already "
            "decided by the deterministic rules engine."
        )
        mock = {
            "affected_records": sorted({m.record_id for m in matches}),
            "findings": [d.model_dump(mode="json") for d in drafts],
            "rationale": rationale,
            "confidence": 0.8 if drafts else 0.2,
        }

        with tracer.span("impact") as meta:
            result = gateway.complete(
                prompt,
                ImpactResult,
                mock=mock,
                prompt_version=PROMPT_VERSION,
            )
            if not gateway.using_mock:
                meta["model_id"] = "litellm"
        tracer.record_run(
            repository,
            organisation_id,
            agent="impact",
            model_id="mock-llm" if gateway.using_mock else "litellm",
            prompt_version=PROMPT_VERSION,
            latency_ms=meta["latency_ms"],
            token_cost=meta["token_cost"],
        )

        # The findings themselves are deterministic (from the rules
        # engine); replace whatever the LLM returned so no LLM text can
        # become a finding.
        result.findings = drafts

        return {
            "raw_findings": [d.model_dump(mode="json") for d in result.findings],
        }

    return node
