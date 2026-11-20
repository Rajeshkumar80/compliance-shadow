"""LangGraph agent state.

A single :class:`AgentState` ``TypedDict`` flows through every agent node.
``raw_findings`` uses an ``operator.add`` reducer so findings contributed by
the Policy Applicability agent and the Impact agent accumulate instead of
replacing each other. All values are JSON-safe (dicts / lists / scalars) so
the state can be checkpointed and logged without custom serialization.
"""

from __future__ import annotations

import operator
from typing import Annotated, Any, TypedDict


class AgentState(TypedDict, total=False):
    """State carried across the agent graph.

    Required inputs (seeded by the caller):

    - ``organisation_id``: tenant for repository reads.
    - ``jurisdiction`` / ``policy_profile``: selection context.
    - ``candidate_change``: the seeded regulatory change (title, description,
      source_url, document_version, publication text / clauses, effective
      date).
    - ``repo_url``: GitHub repository to analyse (read-only).

    Produced by the agents:

    - ``regulation_proposal``: Regulation agent structured output.
    - ``repo_evidence``: scanner findings collected by Repository Analysis.
    - ``repo_analysis``: Repository Analysis structured output.
    - ``retrieved_clauses``: RAG clauses fetched by Policy Applicability.
    - ``applicability``: Policy Applicability structured output.
    - ``raw_findings``: unverified findings (accumulated).
    - ``remediation_proposals``: Remediation agent drafts.
    - ``verified_findings`` / ``flagged_findings``: Independent Verifier
      output (findings with / without complete evidence).
    - ``verifier_verdict``: verifier summary.
    - ``human_review_required``: set when any finding needs a human.
    """

    # Inputs
    organisation_id: str
    jurisdiction: str
    policy_profile: str
    candidate_change: dict[str, Any]
    repo_url: str

    # Intermediate + final values
    regulation_proposal: dict[str, Any]
    repo_evidence: list[dict[str, Any]]
    repo_analysis: dict[str, Any]
    retrieved_clauses: list[dict[str, Any]]
    applicability: dict[str, Any]
    raw_findings: Annotated[list[dict[str, Any]], operator.add]
    remediation_proposals: list[dict[str, Any]]
    verified_findings: list[dict[str, Any]]
    flagged_findings: list[dict[str, Any]]
    verifier_verdict: dict[str, Any]
    human_review_required: bool
