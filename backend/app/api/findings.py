"""Finding endpoints: list, detail + evidence, and human review."""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query

from app.api.serializers import repo_finding_to_schema
from app.core.audit import record_review_decision
from app.core.auth import AuthUser, get_current_org, require_role
from app.repository.factory import get_repository
from app.repository.repository import Repository
from app.schemas.common import FindingStatus, PaginatedResponse, Severity
from app.schemas.findings import (
    FindingReviewRequest,
    FindingReviewResponse,
)
from app.schemas.repo_scan import RepoFinding

router = APIRouter(prefix="/findings", tags=["findings"])

_DECISION_TO_STATUS = {
    "approve": FindingStatus.approved,
    "reject": FindingStatus.rejected,
    "amend": FindingStatus.amended,
}


def _with_evidence(row, organisation_id: str, repository: Repository) -> RepoFinding:
    evidence, _ = repository.list_finding_evidence(
        row.finding_id, organisation_id, limit=50, offset=0
    )
    return repo_finding_to_schema(row, evidence)


@router.get("", response_model=PaginatedResponse[RepoFinding])
def list_findings(
    limit: int = Query(20, ge=1, le=200),
    offset: int = Query(0, ge=0),
    severity: Optional[Severity] = None,
    status: Optional[FindingStatus] = None,
    organisation_id: str = Depends(get_current_org),
    repository: Repository = Depends(get_repository),
) -> PaginatedResponse[RepoFinding]:
    # shortcut: filters applied in memory (prototype scale); push into SQL when
    # finding volume grows.
    rows, _ = repository.list_repository_findings(
        organisation_id, limit=1000, offset=0
    )
    if severity is not None:
        rows = [r for r in rows if r.severity == severity.value]
    if status is not None:
        rows = [r for r in rows if r.status == status.value]
    page = rows[offset : offset + limit]
    return PaginatedResponse[RepoFinding](
        items=[_with_evidence(row, organisation_id, repository) for row in page],
        total=len(rows),
        limit=limit,
        offset=offset,
    )


@router.get("/{finding_id}", response_model=RepoFinding)
def get_finding(
    finding_id: str,
    organisation_id: str = Depends(get_current_org),
    repository: Repository = Depends(get_repository),
) -> RepoFinding:
    row = repository.get_repository_finding(finding_id)
    if row is None or row.organisation_id != organisation_id:
        raise HTTPException(status_code=404, detail="finding not found")
    return _with_evidence(row, organisation_id, repository)


@router.post("/{finding_id}/review", response_model=FindingReviewResponse)
def review_finding(
    finding_id: str,
    payload: FindingReviewRequest,
    user: AuthUser = Depends(require_role("reviewer", "admin")),
    repository: Repository = Depends(get_repository),
) -> FindingReviewResponse:
    organisation_id = user.org_id
    row = repository.get_repository_finding(finding_id)
    if row is None or row.organisation_id != organisation_id:
        raise HTTPException(status_code=404, detail="finding not found")

    new_status = _DECISION_TO_STATUS[payload.decision]
    repository.update_repository_finding(
        finding_id, {"status": new_status.value}
    )
    record_review_decision(
        repository,
        organisation_id=organisation_id,
        finding_id=finding_id,
        decision=payload.decision,
        reviewer_note=payload.reviewer_note,
        reviewer_id=user.subject,
    )
    return FindingReviewResponse(
        finding_id=finding_id,
        status=new_status,
        decision=payload.decision,
        reviewer_note=payload.reviewer_note,
    )
