"""Business profile schemas (drives rule applicability)."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field

from app.rules.schema import SizeClass


class BusinessProfileIn(BaseModel):
    legal_name: str = Field(min_length=2, max_length=200)
    size_class: SizeClass = SizeClass.small
    sector: str = Field(default="all", min_length=2, max_length=80)
    handles_personal_data: bool = False
    handles_payments: bool = False
    uses_cloud: bool = False
    exports: bool = False
    employee_count: Optional[int] = Field(default=None, ge=0)
    annual_turnover_inr: Optional[float] = Field(default=None, ge=0)


class BusinessProfileOut(BusinessProfileIn):
    profile_id: str
    organisation_id: str
    created_at: Optional[datetime] = None


__all__ = ["BusinessProfileIn", "BusinessProfileOut"]
