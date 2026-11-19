"""Common Pydantic v2 schemas: enums, pagination, and the error envelope."""

from enum import Enum
from typing import Annotated, Any, Generic, Optional, TypeVar

from pydantic import BaseModel, Field

T = TypeVar("T")


class Severity(str, Enum):
    """Finding severity levels."""

    low = "low"
    medium = "medium"
    high = "high"
    critical = "critical"


class FindingStatus(str, Enum):
    """Lifecycle status of a finding."""

    candidate = "candidate"
    under_review = "under_review"
    approved = "approved"
    rejected = "rejected"
    amended = "amended"


class ConfidenceLabel(str, Enum):
    """Categorical confidence label alongside the numeric confidence."""

    low = "low"
    medium = "medium"
    high = "high"


# Numeric confidence in the range [0.0, 1.0] (see API_DESIGN.md finding example).
Confidence = Annotated[float, Field(ge=0.0, le=1.0)]


class PaginatedResponse(BaseModel, Generic[T]):
    """Generic paginated response: ``{items, total, limit, offset}``."""

    items: list[T]
    total: int
    limit: int
    offset: int


class ErrorResponse(BaseModel):
    """Consistent error envelope (API_DESIGN.md §6).

    Never exposes stack traces, secrets, prompts, or internal DB errors.
    """

    error_code: str
    message: str
    request_id: str
    details: Optional[Any] = None
