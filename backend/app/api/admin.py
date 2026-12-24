"""Security, RBAC token, audit log, retention, and backup/restore endpoints."""

from __future__ import annotations

from typing import Any, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from app.config import Settings, get_settings
from app.core.auth import (
    AuthUser,
    Role,
    create_access_token,
    require_role,
)
from app.core.backup import create_sqlite_backup, verify_and_restore_sqlite_backup
from app.core.retention import get_retention_policy, purge_expired_data
from app.db.local_store import SessionLocal
from app.db.models import DocumentVersion, LangSmithRun, ReviewDecision

router = APIRouter(tags=["security-admin"])


class TokenIssueRequest(BaseModel):
    organisation_id: str = Field(default="ORG001", min_length=1)
    role: Role = Role.analyst
    subject: str = Field(default="demo-user", min_length=1)


@router.post("/auth/token")
def issue_session_token(
    payload: TokenIssueRequest,
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    """Issue a signed short-lived JWT in local dev mode (blocked when IdP-only mode is on)."""
    if settings.auth_require_token:
        raise HTTPException(
            status_code=403,
            detail="Direct token minting is disabled when AUTH_REQUIRE_TOKEN=true; authenticate via configured IdP.",
        )
    token = create_access_token(
        org_id=payload.organisation_id,
        secret_key=settings.secret_key,
        role=payload.role.value,
        subject=payload.subject,
        issuer=settings.auth_issuer,
        audience=settings.auth_audience,
    )
    return {
        "access_token": token,
        "token_type": "bearer",
        "organisation_id": payload.organisation_id,
        "role": payload.role.value,
    }


@router.get("/admin/audit")
def get_audit_trail(
    limit: int = Query(50, ge=1, le=200),
    user: AuthUser = Depends(require_role("analyst", "reviewer", "admin")),
) -> dict[str, Any]:
    """Return source versions, model/check runs, and review decision timestamps."""
    db = SessionLocal()
    try:
        runs = (
            db.query(LangSmithRun)
            .filter(LangSmithRun.organisation_id == user.org_id)
            .order_by(LangSmithRun.created_at.desc())
            .limit(limit)
            .all()
        )
        reviews = (
            db.query(ReviewDecision)
            .filter(ReviewDecision.organisation_id == user.org_id)
            .order_by(ReviewDecision.created_at.desc())
            .limit(limit)
            .all()
        )
        versions = (
            db.query(DocumentVersion)
            .filter(DocumentVersion.organisation_id == user.org_id)
            .order_by(DocumentVersion.created_at.desc())
            .limit(limit)
            .all()
        )
        return {
            "organisation_id": user.org_id,
            "model_runs": [
                {
                    "run_id": r.run_id,
                    "model_id": r.model_id,
                    "prompt_version": r.prompt_version,
                    "evaluation_scores": r.evaluation_scores,
                    "created_at": r.created_at.isoformat() if r.created_at else None,
                }
                for r in runs
            ],
            "review_decisions": [
                {
                    "decision_id": rv.decision_id,
                    "finding_id": rv.finding_id,
                    "decision": rv.decision,
                    "reviewer_id": rv.reviewer_id,
                    "created_at": rv.created_at.isoformat() if rv.created_at else None,
                }
                for rv in reviews
            ],
            "document_versions": [
                {
                    "version_id": v.version_id,
                    "document_id": v.document_id,
                    "version_label": v.version_label,
                    "extraction_status": v.extraction_status,
                    "retrieval_timestamp": (
                        v.retrieval_timestamp.isoformat() if v.retrieval_timestamp else None
                    ),
                }
                for v in versions
            ],
        }
    finally:
        db.close()


@router.get("/admin/retention")
def read_retention_policy(
    _user: AuthUser = Depends(require_role("viewer", "analyst", "reviewer", "admin")),
) -> dict[str, Any]:
    """Return active SQLite retention and deletion policy."""
    return get_retention_policy()


@router.post("/admin/retention/purge")
def run_retention_purge(
    retention_days: Optional[int] = Query(None, ge=0, le=3650),
    user: AuthUser = Depends(require_role("admin")),
) -> dict[str, Any]:
    """Purge expired uploaded documents and business records for the organisation."""
    db = SessionLocal()
    try:
        return purge_expired_data(
            db, organisation_id=user.org_id, upload_retention_days=retention_days
        )
    finally:
        db.close()


@router.post("/admin/backup/verify")
def trigger_and_verify_backup(
    _user: AuthUser = Depends(require_role("admin")),
) -> dict[str, Any]:
    """Create an online SQLite backup, checksum it, and test restoration integrity."""
    created = create_sqlite_backup()
    verified = verify_and_restore_sqlite_backup(created["backup_path"])
    return {"backup": created, "verification": verified}
