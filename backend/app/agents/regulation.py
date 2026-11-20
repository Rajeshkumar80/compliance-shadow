"""Regulation Agent node.

Input: a new publication (candidate change) and its extracted clauses.
Responsibility: summarize the publication, extract candidate obligations and
effective dates, and produce a structured ``RegulationChangeProposal`` with
citations.

Safety boundary (README §7): the agent **cannot** mark a rule legally
authoritative without validation — ``is_authoritative`` stays ``False`` and
``requires_validation`` stays ``True`` unless a validated rule version backs
the obligation (which only human review / the verified rules store can
provide).
"""

from __future__ import annotations

from typing import Any, Optional

from app.agents.llm_gateway import LiteLLMClient
from app.agents.schemas import RegulationChangeProposal
from app.agents.state import AgentState
from app.agents.tools import Tool
from app.agents.tracing import Tracer

PROMPT_VERSION = "regulation-v1"


def build_prompt(candidate: dict[str, Any]) -> str:
    clauses = candidate.get("clauses") or []
    clause_text = "\n".join(f"- {c}" for c in clauses) or "(none supplied)"
    return (
        "Summarize this regulatory publication and extract each candidate "
        "obligation with its effective date and citation (document version, "
        "page, clause reference). Publication title: "
        f"{candidate.get('title', '')}. Authority: {candidate.get('authority', '')}. "
        f"Source URL: {candidate.get('source_url', '')}. Document version: "
        f"{candidate.get('document_version', 'v1')}. Effective date stated: "
        f"{candidate.get('effective_date', 'not stated')}. Extracted clauses:\n"
        f"{clause_text}\n"
        "Return a RegulationChangeProposal JSON object. The proposal is a "
        "candidate only; it must not be marked legally authoritative."
    )


def build_mock(candidate: dict[str, Any]) -> dict[str, Any]:
    """Deterministic mock values echoing the seeded candidate change."""
    clauses = candidate.get("clauses") or []
    source_url = candidate.get("source_url") or None
    document_version = candidate.get("document_version") or "v1"
    obligations = []
    if clauses:
        for index, clause in enumerate(clauses):
            obligations.append(
                {
                    "text": str(clause)[:500],
                    "effective_date": candidate.get("effective_date"),
                    "citations": [
                        {
                            "source_url": source_url,
                            "document_version": document_version,
                            "page": (index + 1) * 2 or None,
                            "clause_reference": f"clause-{index + 1}",
                        }
                    ],
                }
            )
    else:
        obligations.append(
            {
                "text": (
                    f"Candidate obligation from publication "
                    f"'{candidate.get('title', 'untitled')}': "
                    f"{(candidate.get('description') or '')[:400]}"
                ),
                "effective_date": candidate.get("effective_date"),
                "citations": [
                    {
                        "source_url": source_url,
                        "document_version": document_version,
                        "clause_reference": "summary",
                    }
                ],
            }
        )
    return {
        "title": candidate.get("title", ""),
        "summary": (candidate.get("description") or candidate.get("title") or "")[:800],
        "authority": candidate.get("authority"),
        "source_url": source_url,
        "document_version": document_version,
        "obligations": obligations,
        "effective_date": candidate.get("effective_date"),
        "confidence": 0.6,
        "is_authoritative": False,
        "requires_validation": True,
    }


def regulation_node(
    gateway: LiteLLMClient,
    tracer: Tracer,
    tools: list[Tool],
    repository: Any = None,
) -> Any:
    """Build the LangGraph node callable."""

    def node(state: AgentState) -> dict[str, Any]:
        candidate = state.get("candidate_change") or {}
        organisation_id = state.get("organisation_id", "ORG001")
        prompt = build_prompt(candidate)

        with tracer.span("regulation") as meta:
            proposal = gateway.complete(
                prompt,
                RegulationChangeProposal,
                mock=build_mock(candidate),
                prompt_version=PROMPT_VERSION,
            )
            if not gateway.using_mock:
                meta["model_id"] = "litellm"
        tracer.record_run(
            repository,
            organisation_id,
            agent="regulation",
            model_id="mock-llm" if gateway.using_mock else "litellm",
            prompt_version=PROMPT_VERSION,
            latency_ms=meta["latency_ms"],
            token_cost=meta["token_cost"],
        )

        # Enforce the safety boundary regardless of what the LLM returned.
        proposal.is_authoritative = False
        proposal.requires_validation = True

        return {"regulation_proposal": proposal.model_dump(mode="json")}

    return node
