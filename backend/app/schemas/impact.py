"""Impact assessment request/response schemas (API_DESIGN.md §3)."""

from typing import Optional

from pydantic import BaseModel, Field

from .findings import Finding


class RecordScope(BaseModel):
    shipment_ids: list[str] = Field(default_factory=list)


class ImpactAssessmentRequest(BaseModel):
    organisation_id: str
    regulatory_change_id: str
    record_scope: RecordScope = Field(default_factory=RecordScope)


class ImpactAssessment(BaseModel):
    assessment_id: str
    organisation_id: str
    regulatory_change_id: str
    status: Optional[str] = None
    affected_records: list[str] = Field(default_factory=list)
    findings: list[Finding] = Field(default_factory=list)
