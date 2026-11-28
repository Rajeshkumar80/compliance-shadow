"""Rule schema with Pydantic validation."""

from __future__ import annotations

from datetime import date
from enum import Enum
from typing import Annotated, Literal, Optional

from pydantic import BaseModel, Field, StringConstraints


class Category(str, Enum):
    """Regulatory category."""

    data_protection = "data_protection"
    tax = "tax"
    financial = "financial"
    cyber = "cyber"
    trade = "trade"
    food_safety = "food_safety"
    corporate = "corporate"
    labour = "labour"
    environment = "environment"
    general = "general"


class SizeClass(str, Enum):
    """Enterprise size class per Udyam."""

    micro = "micro"
    small = "small"
    medium = "medium"
    large = "large"
    all = "all"


class Comparator(str, Enum):
    """Threshold comparator."""

    lt = "lt"
    lte = "lte"
    gt = "gt"
    gte = "gte"
    eq = "eq"


class Threshold(BaseModel):
    """Numeric threshold with unit and comparator."""

    value: float
    unit: str
    comparator: Comparator


class Rule(BaseModel):
    """Regulatory rule with mandatory source quote."""

    id: Annotated[str, StringConstraints(pattern=r"^IN-[A-Z]{2,}-\d{4}$")]
    jurisdiction: Literal["IN"]
    authority: str
    title: str = Field(min_length=5, max_length=200)
    obligation: str = Field(min_length=20)
    category: Category
    applies_to: list[SizeClass] = Field(min_length=1)
    sector_tags: list[str] = Field(default_factory=lambda: ["all"])
    threshold: Optional[Threshold] = None
    effective_date: Optional[date] = None
    source_url: str = Field(min_length=10)
    source_quote: str = Field(min_length=20, max_length=300)
    version: int = Field(default=1, ge=1)
    source_hash: str = Field(min_length=64, max_length=64)
    needs_review: bool = False

    def model_post_init(self, __context) -> None:
        if self.jurisdiction != "IN":
            raise ValueError("jurisdiction must be 'IN'")


__all__ = ["Category", "SizeClass", "Comparator", "Threshold", "Rule"]