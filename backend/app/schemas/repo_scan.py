"""Repository scan schemas."""

from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field

from .common import Confidence, Severity
from .findings import FindingEvidenceItem


class RepoScanRequest(BaseModel):
    url: str
    jurisdiction: Optional[str] = None
    policy_profile: Optional[str] = None


class RepoScanJobResponse(BaseModel):
    job_id: str


class RepoScanStatus(str, Enum):
    pending = "pending"
    running = "running"
    completed = "completed"
    failed = "failed"


class LineRange(BaseModel):
    start: int
    end: int


class RepoFinding(BaseModel):
    """A repository compliance finding, extending the finding shape with
    file-level location and the originating check/rule id."""

    finding_id: str
    check_id: Optional[str] = None
    rule_id: Optional[str] = None
    severity: Severity = Severity.medium
    confidence: Confidence = 0.5
    status: Optional[str] = None
    file_path: Optional[str] = None
    line_range: Optional[LineRange] = None
    summary: Optional[str] = None
    evidence: list[FindingEvidenceItem] = Field(default_factory=list)
    recommended_action: Optional[str] = None
    requires_human_review: bool = False
