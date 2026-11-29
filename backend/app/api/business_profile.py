"""Business profile endpoints: capture size/sector flags, list applicable rules."""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query

from app.core.auth import get_current_org
from app.repository.factory import get_repository
from app.repository.repository import Repository
from app.rules.loader import get_applicable_rules
from app.rules.schema import Rule
from app.schemas.business_profile import BusinessProfileIn, BusinessProfileOut

router = APIRouter(prefix="/business-profile", tags=["business-profile"])

_FIELDS = (
    "legal_name",
    "size_class",
    "sector",
    "handles_personal_data",
    "handles_payments",
    "uses_cloud",
    "exports",
    "employee_count",
    "annual_turnover_inr",
)


@router.post("", status_code=201, response_model=BusinessProfileOut)
def create_business_profile(
    payload: BusinessProfileIn,
    organisation_id: str = Depends(get_current_org),
    repository: Repository = Depends(get_repository),
) -> BusinessProfileOut:
    """Save the current organisation's business profile."""
    data = payload.model_dump(mode="json")
    row = repository.create_organization_profile(organisation_id, data)
    return BusinessProfileOut(
        profile_id=row.profile_id,
        organisation_id=row.organisation_id,
        created_at=row.created_at,
        **payload.model_dump(),
    )


@router.get("/applicable-rules", response_model=list[Rule])
def applicable_rules(
    size_class: Optional[str] = Query(None),
    sector: Optional[str] = Query(None),
    category: Optional[str] = Query(None),
    handles_personal_data: Optional[bool] = Query(None),
    handles_payments: Optional[bool] = Query(None),
    uses_cloud: Optional[bool] = Query(None),
    exports: Optional[bool] = Query(None),
) -> list[Rule]:
    """Return rules matching the supplied profile flags."""
    return get_applicable_rules(
        size_class=size_class,
        sector=sector,
        category=category,
        handles_personal_data=handles_personal_data,
        handles_payments=handles_payments,
        uses_cloud=uses_cloud,
        exports=exports,
    )


@router.get("/{profile_id}", response_model=BusinessProfileOut)
def get_business_profile(
    profile_id: str,
    repository: Repository = Depends(get_repository),
) -> BusinessProfileOut:
    row = repository.get_organization_profile(profile_id)
    if row is None:
        raise HTTPException(status_code=404, detail="business profile not found")
    return BusinessProfileOut(
        profile_id=row.profile_id,
        organisation_id=row.organisation_id,
        created_at=row.created_at,
        **{name: getattr(row, name) for name in _FIELDS if getattr(row, name) is not None},
    )
