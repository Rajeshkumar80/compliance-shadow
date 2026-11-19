"""Organisation schemas."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class OrganisationCreate(BaseModel):
    name: str
    jurisdiction: Optional[str] = None
    industry: Optional[str] = None
    policy_profile: Optional[str] = None


class Organisation(BaseModel):
    organisation_id: str
    name: str
    jurisdiction: Optional[str] = None
    industry: Optional[str] = None
    policy_profile: Optional[str] = None
    created_at: Optional[datetime] = None


class OrganisationWithToken(Organisation):
    """Organisation plus a freshly minted access token (POST /organisations)."""

    access_token: str
