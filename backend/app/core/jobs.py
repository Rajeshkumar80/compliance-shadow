"""In-memory async job registry.

A simple-but-real job tracker keyed by ``job_id``. Driven by FastAPI
``BackgroundTasks`` in FEAT-007. Statuses are ``pending | running | completed |
failed``. State is in-process only (sufficient for the academic prototype).
"""

import uuid
from datetime import datetime, timezone
from typing import Any, Optional

PENDING = "pending"
RUNNING = "running"
COMPLETED = "completed"
FAILED = "failed"
VALID_STATUSES = {PENDING, RUNNING, COMPLETED, FAILED}


class JobRegistry:
    """Thread-safe-enough in-process registry of background jobs."""

    def __init__(self) -> None:
        self._jobs: dict[str, dict[str, Any]] = {}

    def create_job(self, job_type: str = "job", payload: Optional[dict] = None) -> str:
        """Register a new pending job and return its id."""
        job_id = str(uuid.uuid4())
        now = datetime.now(timezone.utc).isoformat()
        self._jobs[job_id] = {
            "job_id": job_id,
            "type": job_type,
            "status": PENDING,
            "result": None,
            "payload": payload,
            "created_at": now,
            "updated_at": now,
        }
        return job_id

    def get_job(self, job_id: str) -> Optional[dict[str, Any]]:
        """Return the job record, or ``None`` if unknown."""
        return self._jobs.get(job_id)

    def update_job(
        self, job_id: str, status: str, result: Any = None
    ) -> Optional[dict[str, Any]]:
        """Update a job's status (and optional result). Returns the record."""
        if status not in VALID_STATUSES:
            raise ValueError(f"invalid job status: {status!r}")
        job = self._jobs.get(job_id)
        if job is None:
            return None
        job["status"] = status
        if result is not None:
            job["result"] = result
        job["updated_at"] = datetime.now(timezone.utc).isoformat()
        return job


# Default shared registry instance.
job_registry = JobRegistry()
