"""Audit helpers.

``record_review_decision`` writes a ``ReviewDecision`` row (with full audit
fields) via the repository so every approve/reject/amend action is permanently
recorded.
"""

from datetime import datetime, timezone
from typing import Any, Optional

from app.repository.repository import Repository


def record_review_decision(
    repository: Repository,
    organisation_id: str,
    finding_id: str,
    decision: str,
    reviewer_note: Optional[str] = None,
    reviewer_id: Optional[str] = None,
) -> Any:
    """Persist a ``ReviewDecision`` record via the repository.

    Parameters
    ----------
    repository:
        The active repository for this request.
    organisation_id:
        Tenant that owns the finding.
    finding_id:
        The finding being reviewed.
    decision:
        One of ``"approve"``, ``"reject"``, ``"amend"``.
    reviewer_note:
        Optional free-text note from the reviewer.
    reviewer_id:
        Identifier of the reviewing user (optional for local dev).
    """
    return repository.create_review_decision(
        organisation_id=organisation_id,
        finding_id=finding_id,
        data={
            "decision": decision,
            "reviewer_note": reviewer_note,
            "reviewer_id": reviewer_id,
            "created_at": datetime.now(timezone.utc),
        },
    )
