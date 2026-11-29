"""Pydantic schema for Indian regulatory numeric limits."""

from __future__ import annotations

from enum import Enum
from typing import Literal, Optional

from pydantic import BaseModel, Field

from app.rules.schema import SizeClass


class LimitMetric(str, Enum):
    retention_days = "retention_days"
    deadline_hours = "deadline_hours"
    deadline_days = "deadline_days"
    filing_days = "filing_days"
    rate_percent = "rate_percent"
    cap_inr = "cap_inr"
    threshold_inr = "threshold_inr"
    threshold_count = "threshold_count"
    other_number = "other_number"


class LimitComparator(str, Enum):
    lte = "<="
    gte = ">="
    lt = "<"
    gt = ">"
    eq = "="


class ProductType(str, Enum):
    goods = "goods"
    services = "services"
    digital = "digital"
    data = "data"
    all = "all"


class RegulatoryLimit(BaseModel):
    limit_id: str = Field(..., pattern=r"^IN-LIM-[A-Z]+-\d{4}$")
    jurisdiction: Literal["IN"] = "IN"
    authority: str = Field(..., min_length=1)
    instrument: str = Field(..., min_length=1)
    instrument_date: Optional[str] = None
    metric: LimitMetric
    comparator: LimitComparator
    value: float
    unit: str = Field(..., min_length=1)
    applies_to: list[SizeClass] = Field(default_factory=lambda: [SizeClass.all])
    sector_tags: list[str] = Field(default_factory=lambda: ["all"])
    product_types: list[ProductType] = Field(default_factory=lambda: [ProductType.all])
    obligation_text: str = Field(..., min_length=10)
    source_quote: str = Field(..., min_length=15)
    source_url: str = Field(..., min_length=1)
    fetched_at: str = Field(..., min_length=1)
    source_hash: str = Field(..., pattern=r"^[a-f0-9]{64}$")
    version: int = Field(default=1, ge=1)
    needs_review: bool = True


__all__ = [
    "LimitComparator",
    "LimitMetric",
    "ProductType",
    "RegulatoryLimit",
]
