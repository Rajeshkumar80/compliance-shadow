"""Finding schemas matching API_DESIGN.md §4 (finding) and §5 (review)."""

from enum import Enum
from typing import Literal, Optional

from pydantic import BaseModel, Field

from .common import Confidence, FindingStatus, Severity


class FindingEvidenceItem(BaseModel):
    """A single piece of evidence cited by a finding (API_DESIGN.md §4)."""

    source_url: Optional[str] = None
    source_reference: Optional[str] = None
    document_version: Optional[str] = None
    page: Optional[int] = None
    clause_reference: Optional[str] = None
    # Extra optional context (never secret values; excerpts are redacted).
    excerpt: Optional[str] = None
    explanation: Optional[str] = None
    rule_version: Optional[str] = None


class FindingApplicability(BaseModel):
    matched_product: Optional[str] = None
    reason: Optional[str] = None


class Finding(BaseModel):
    finding_id: str
    status: FindingStatus = FindingStatus.candidate
    severity: Severity = Severity.medium
    confidence: Confidence = 0.5
    summary: Optional[str] = None
    applicability: FindingApplicability = Field(default_factory=FindingApplicability)
    evidence: list[FindingEvidenceItem] = Field(default_factory=list)
    recommended_action: Optional[str] = None
    requires_human_review: bool = False


class FindingReviewRequest(BaseModel):
    """Review decision (API_DESIGN.md §5). Constrained to the review model."""

    decision: Literal["approve", "reject", "amend"]
    reviewer_note: Optional[str] = None


class FindingReviewResponse(BaseModel):
    finding_id: str
    status: FindingStatus
    decision: Literal["approve", "reject", "amend"]
    reviewer_note: Optional[str] = None
