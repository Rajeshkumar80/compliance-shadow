"""Organisation endpoints (API_DESIGN.md §2)."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException

from app.api.serializers import organisation_to_schema
from app.config import Settings, get_settings
from app.core.auth import create_access_token, get_current_org
from app.repository.factory import get_repository
from app.repository.repository import Repository
from app.schemas.organisations import (
    Organisation,
    OrganisationCreate,
    OrganisationWithToken,
)

router = APIRouter(prefix="/organisations", tags=["organisations"])


@router.post("", status_code=201, response_model=OrganisationWithToken)
def create_organisation(
    payload: OrganisationCreate,
    repository: Repository = Depends(get_repository),
    settings: Settings = Depends(get_settings),
) -> OrganisationWithToken:
    """Create an organisation and mint a JWT bound to it."""
    organisation_id = f"ORG{uuid.uuid4().hex[:10].upper()}"
    row = repository.create_organisation(
        {
            "organisation_id": organisation_id,
            "name": payload.name,
            "jurisdiction": payload.jurisdiction,
            "industry": payload.industry,
            "policy_profile": payload.policy_profile,
        }
    )
    org = organisation_to_schema(row)
    return OrganisationWithToken(
        **org.model_dump(),
        access_token=create_access_token(organisation_id, settings.secret_key),
    )


@router.get("/{organisation_id}", response_model=Organisation)
def get_organisation(
    organisation_id: str,
    repository: Repository = Depends(get_repository),
) -> Organisation:
    row = repository.get_organisation(organisation_id)
    if row is None:
        raise HTTPException(status_code=404, detail="organisation not found")
    return organisation_to_schema(row)
