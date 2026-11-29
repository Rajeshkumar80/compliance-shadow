"""Impact assessment endpoints (API_DESIGN.md §3)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException

from app.compliance.impact_analysis import assess_impact
from app.core.auth import get_current_org
from app.repository.factory import get_repository
from app.repository.repository import Repository
from app.schemas.impact import ImpactAssessment, ImpactAssessmentRequest
from app.schemas.common import PaginatedResponse

router = APIRouter(prefix="/impact-assessments", tags=["impact"])


def _assessment_to_schema(row) -> ImpactAssessment:
    from app.schemas.findings import Finding

    return ImpactAssessment(
        assessment_id=row.assessment_id,
        organisation_id=row.organisation_id,
        regulatory_change_id=row.regulatory_change_id or "",
        status=row.status,
        affected_records=sorted(
            {
                finding.get("applicability", {}).get("matched_product")
                for finding in (row.findings or [])
                if finding.get("applicability", {}).get("matched_product")
            }
        ),
        findings=[Finding(**finding) for finding in (row.findings or [])],
    )


@router.get("", response_model=PaginatedResponse[ImpactAssessment])
def list_impact_assessments(
    limit: int = 20,
    offset: int = 0,
    organisation_id: str = Depends(get_current_org),
    repository: Repository = Depends(get_repository),
) -> PaginatedResponse[ImpactAssessment]:
    rows, total = repository.list_impact_assessments(
        organisation_id, limit=limit, offset=offset
    )
    return PaginatedResponse[ImpactAssessment](
        items=[_assessment_to_schema(row) for row in rows],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.post("", status_code=201, response_model=ImpactAssessment)
def create_impact_assessment(
    payload: ImpactAssessmentRequest,
    organisation_id: str = Depends(get_current_org),
    repository: Repository = Depends(get_repository),
) -> ImpactAssessment:
    """Run the deterministic impact analysis and persist the assessment."""
    if payload.organisation_id != organisation_id:
        raise HTTPException(
            status_code=403,
            detail="organisation_id does not match the authenticated organisation",
        )
    try:
        return assess_impact(
            organisation_id=organisation_id,
            regulatory_change_id=payload.regulatory_change_id,
            shipment_ids=payload.record_scope.shipment_ids,
            repository=repository,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/{assessment_id}", response_model=ImpactAssessment)
def get_impact_assessment(
    assessment_id: str,
    organisation_id: str = Depends(get_current_org),
    repository: Repository = Depends(get_repository),
) -> ImpactAssessment:
    row = repository.get_impact_assessment(assessment_id)
    if row is None or row.organisation_id != organisation_id:
        raise HTTPException(status_code=404, detail="assessment not found")
    return _assessment_to_schema(row)
