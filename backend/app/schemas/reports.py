"""Report schema."""

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel


class Report(BaseModel):
    report_id: str
    organisation_id: Optional[str] = None
    title: Optional[str] = None
    content: Optional[Any] = None
    created_at: Optional[datetime] = None
