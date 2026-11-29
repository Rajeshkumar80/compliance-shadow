"""Uploaded-document screening schemas."""

from typing import Literal, Optional

from pydantic import BaseModel

from app.schemas.common import Severity


class DocumentCheckFinding(BaseModel):
    """One possible issue found in the uploaded document, with evidence."""

    finding_type: Literal["limit_breach", "related_rule", "missing_obligation"]
    severity: Severity
    rule_id: str
    rule_title: Optional[str] = None
    jurisdiction: Optional[str] = None
    document_excerpt: Optional[str] = None
    rule_excerpt: Optional[str] = None
    explanation: str
    requires_human_review: bool = True
    # Indian regulatory evidence fields
    source_url: Optional[str] = None
    clause_reference: Optional[str] = None
    authority: Optional[str] = None


class DocumentCheckResponse(BaseModel):
    check_id: str
    filename: str
    source_format: str
    character_count: int
    rules_considered: int
    findings: list[DocumentCheckFinding]
    uncertainty: Optional[str] = None
    requires_human_review: bool = True
    disclaimer: str
    analysis_mode: str = "deterministic"
    fallback_banner: Optional[str] = "Offline: deterministic fallback"


__all__ = ["DocumentCheckFinding", "DocumentCheckResponse"]
