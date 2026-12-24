"""Retention and deletion policies for uploaded policy documents and business records."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any, Optional

from sqlalchemy.orm import Session

from app.config import get_settings
from app.db.models import BusinessRecord, DocumentVersion, SourceDocument


def get_retention_policy() -> dict[str, Any]:
    """Return configured retention windows for uploaded/business data and audit logs."""
    settings = get_settings()
    return {
        "database": "sqlite",
        "upload_retention_days": settings.upload_retention_days,
        "audit_retention_days": settings.audit_retention_days,
        "immutable_records": ["regulatory_rules", "review_decisions", "langsmith_runs"],
    }


def purge_expired_data(
    session: Session,
    organisation_id: str,
    upload_retention_days: Optional[int] = None,
    now: Optional[datetime] = None,
) -> dict[str, Any]:
    """Delete uploaded policy documents and business records older than the retention window."""
    settings = get_settings()
    days = settings.upload_retention_days if upload_retention_days is None else upload_retention_days
    ref_now = now or datetime.utcnow()
    cutoff = ref_now - timedelta(days=days)

    expired_docs = (
        session.query(SourceDocument)
        .filter(
            SourceDocument.organisation_id == organisation_id,
            SourceDocument.duckduckgo_query == "uploaded_policy_check",
            SourceDocument.created_at < cutoff,
        )
        .all()
    )
    doc_ids = [d.source_id for d in expired_docs]
    deleted_versions = 0
    if doc_ids:
        deleted_versions = (
            session.query(DocumentVersion)
            .filter(
                DocumentVersion.organisation_id == organisation_id,
                DocumentVersion.document_id.in_(doc_ids),
            )
            .delete(synchronize_session=False)
        )
        deleted_uploads = (
            session.query(SourceDocument)
            .filter(SourceDocument.source_id.in_(doc_ids))
            .delete(synchronize_session=False)
        )
    else:
        deleted_uploads = 0

    deleted_records = (
        session.query(BusinessRecord)
        .filter(
            BusinessRecord.organisation_id == organisation_id,
            BusinessRecord.created_at < cutoff,
        )
        .delete(synchronize_session=False)
    )
    session.commit()

    return {
        "organisation_id": organisation_id,
        "retention_days": days,
        "cutoff_utc": cutoff.replace(tzinfo=timezone.utc).isoformat(),
        "deleted_uploads": int(deleted_uploads),
        "deleted_versions": int(deleted_versions),
        "deleted_business_records": int(deleted_records),
    }


__all__ = ["get_retention_policy", "purge_expired_data"]
