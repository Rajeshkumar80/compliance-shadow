"""Pydantic v2 structured-output schemas for every agent (README §7).

Each agent emits one of these models through the LLM gateway; every model
carries evidence fields (``source_url``, ``document_version``, ``page``,
``clause_reference``, ``rule_version``) plus a ``confidence`` value. The
Independent Verifier validates that every finding produced anywhere in the
graph has source + evidence + rule_version + confidence before it is
released.
"""

from __future__ import annotations

from typing import Any, Literal, Optional

from pydantic import BaseModel, Field


class EvidenceItem(BaseModel):
    """A single cited piece of evidence backing an agent output."""

    source_url: Optional[str] = None
    document_version: Optional[str] = None
    page: Optional[int] = None
    clause_reference: Optional[str] = None
    rule_version: Optional[str] = None
    file_path: Optional[str] = None
    line_range: Optional[list[int]] = None
    excerpt: Optional[str] = None


class Obligation(BaseModel):
    """One candidate obligation extracted from a publication."""

    text: str = ""
    effective_date: Optional[str] = None
    citations: list[EvidenceItem] = Field(default_factory=list)


class RegulationChangeProposal(BaseModel):
    """Regulation Agent output: structured change proposal with citations.

    Safety boundary: the proposal is a *candidate* — ``is_authoritative`` is
    False and ``requires_validation`` is True unless a validated rule
    backing exists. The agent cannot mark a rule legally authoritative.
    """

    title: str = ""
    summary: str = ""
    authority: Optional[str] = None
    source_url: Optional[str] = None
    document_version: Optional[str] = None
    obligations: list[Obligation] = Field(default_factory=list)
    effective_date: Optional[str] = None
    confidence: float = 0.5
    is_authoritative: bool = False
    requires_validation: bool = True


class RepoAnalysisResult(BaseModel):
    """Repository Analysis Agent output.

    Safety boundary: the agent only selects scanners and collects scan
    evidence; it never executes repository code and never writes to the
    user's repository.
    """

    repository_url: Optional[str] = None
    selected_scanners: list[str] = Field(default_factory=list)
    files_scanned: int = 0
    findings_raised: int = 0
    evidence: list[EvidenceItem] = Field(default_factory=list)
    confidence: float = 0.5


class SelectedRule(BaseModel):
    """A rule selected as relevant, with the deterministic reason."""

    rule_id: str = ""
    rule_version: str = "v1"
    title: Optional[str] = None
    reason: Optional[str] = None


class PolicyApplicabilityResult(BaseModel):
    """Policy Applicability Agent output.

    Safety boundary: distinguishes ``detected_pattern`` (something a scanner
    saw) from ``confirmed_violation`` (a validated rule matched). The agent
    never makes a legal determination; incomplete information is surfaced
    as ``missing_facts`` and the result always requires human review.
    """

    selected_rules: list[SelectedRule] = Field(default_factory=list)
    classifications: list[str] = Field(default_factory=list)
    missing_facts: list[str] = Field(default_factory=list)
    human_review_required: bool = True
    confidence: float = 0.5


class FindingDraft(BaseModel):
    """The agent-graph internal finding shape.

    ``classification`` is ``detected_pattern`` (scanner evidence, not yet a
    violation) or ``confirmed_violation`` (deterministic rule match). Only
    the evidence list — never the LLM-written summary — counts as proof;
    the Independent Verifier enforces that.
    """

    finding_id: str
    rule_id: str = ""
    rule_version: str = "v1"
    check_id: Optional[str] = None
    severity: str = "medium"
    confidence: float = 0.5
    summary: str = ""
    classification: Literal["detected_pattern", "confirmed_violation"] = (
        "detected_pattern"
    )
    source_url: Optional[str] = None
    evidence: list[EvidenceItem] = Field(default_factory=list)
    recommended_action: Optional[str] = None
    requires_human_review: bool = True


class ImpactResult(BaseModel):
    """Impact Agent output: deterministic mapping of validated changes onto
    business records, with the evidence behind each result."""

    affected_records: list[str] = Field(default_factory=list)
    findings: list[FindingDraft] = Field(default_factory=list)
    rationale: list[str] = Field(default_factory=list)
    confidence: float = 0.5


class RemediationProposalModel(BaseModel):
    """Remediation Agent output: draft checklist / patch / PR description.

    Safety boundary: ``requires_human_approval`` is always True — no
    consequential external action is taken by the agent itself.
    """

    finding_id: str
    checklist: list[str] = Field(default_factory=list)
    patch: Optional[str] = None
    pr_description: Optional[str] = None
    tests: list[str] = Field(default_factory=list)
    requires_human_approval: bool = True
    confidence: float = 0.5


class VerifierVerdict(BaseModel):
    """Independent Verifier output over ALL findings in the graph."""

    total_findings: int = 0
    verified_count: int = 0
    flagged_count: int = 0
    reasons: list[str] = Field(default_factory=list)
    human_review_required: bool = True


__all__ = [
    "EvidenceItem",
    "Obligation",
    "RegulationChangeProposal",
    "RepoAnalysisResult",
    "SelectedRule",
    "PolicyApplicabilityResult",
    "FindingDraft",
    "ImpactResult",
    "RemediationProposalModel",
    "VerifierVerdict",
]
