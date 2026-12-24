"""Repository scan endpoints (async job + findings)."""

from __future__ import annotations

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query

from app.api.serializers import repo_finding_to_schema
from app.agents.code_analyst import analyse_scan
from app.core.auth import AuthUser, get_current_org, require_role
from app.core.jobs import COMPLETED, FAILED, RUNNING, job_registry
from app.repository.factory import get_repository
from app.repository.repository import Repository
from app.repo_scanner.url_validator import InvalidRepoUrlError, validate_repo_url
from app.schemas.common import PaginatedResponse
from app.schemas.repo_scan import (
    RepoFinding,
    RepoScanJobResponse,
    RepoScanRequest,
    RepoScanStatus,
)

router = APIRouter(prefix="/repo-scans", tags=["repo-scans"])


def _run_scan_job(job_id: str, organisation_id: str, payload: dict) -> None:
    """Background job: static scan with its own DB session."""
    from app.db import local_store
    from app.repository.local_repository import LocalRepository
    from app.repo_scanner.scanner import run_scan

    job_registry.update_job(job_id, RUNNING)
    session = local_store.SessionLocal()
    try:
        result = run_scan(
            url=payload["url"],
            jurisdiction=payload.get("jurisdiction"),
            policy_profile=payload.get("policy_profile"),
            repository=LocalRepository(session=session),
            organisation_id=organisation_id,
        )
        job_registry.update_job(
            job_id,
            COMPLETED,
            {
                "scan_id": result["scan_id"],
                "repository_url": result["repository_url"],
                "commit_hash": result["commit_hash"],
                "finding_count": len(result["findings"]),
            },
        )
    except Exception as exc:  # noqa: BLE001 - job records failure, never crashes the API
        job_registry.update_job(
            job_id, FAILED, {"error": str(exc)[:300], "status": "failed"}
        )
    finally:
        session.close()


@router.post("", status_code=202, response_model=RepoScanJobResponse)
def start_repo_scan(
    payload: RepoScanRequest,
    background_tasks: BackgroundTasks,
    user: AuthUser = Depends(require_role("analyst", "reviewer", "admin")),
) -> RepoScanJobResponse:
    organisation_id = user.org_id
    """Validate the URL (SSRF allowlist) and queue a static scan."""
    try:
        validate_repo_url(payload.url)
    except InvalidRepoUrlError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    job_id = job_registry.create_job(
        "repo_scan",
        {
            "url": payload.url,
            "jurisdiction": payload.jurisdiction,
            "policy_profile": payload.policy_profile,
            "organisation_id": organisation_id,
        },
    )
    background_tasks.add_task(
        _run_scan_job, job_id, organisation_id, payload.model_dump()
    )
    return RepoScanJobResponse(job_id=job_id)


@router.get("/{job_id}")
def get_repo_scan(
    job_id: str,
    organisation_id: str = Depends(get_current_org),
    repository: Repository = Depends(get_repository),
) -> dict:
    """Return job status plus persisted findings once the scan completes."""
    job = job_registry.get_job(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="scan job not found")

    response = {
        "job_id": job_id,
        "status": job["status"],
        "repository_url": (job.get("payload") or {}).get("url"),
        "scan_id": None,
        "findings": [],
        "error": None,
    }

    if job["status"] == RepoScanStatus.failed.value:
        response["error"] = (job.get("result") or {}).get("error")
        return response
    if job["status"] != RepoScanStatus.completed.value:
        return response

    result = job.get("result") or {}
    scan_id = result.get("scan_id")
    response["scan_id"] = scan_id
    if not scan_id:
        return response

    rows, _ = repository.list_repository_findings(
        organisation_id, limit=1000, offset=0
    )
    findings = []
    for row in rows:
        if row.scan_id != scan_id:
            continue
        evidence, _ = repository.list_finding_evidence(
            row.finding_id, organisation_id, limit=50, offset=0
        )
        findings.append(repo_finding_to_schema(row, evidence))
    response["findings"] = [f.model_dump(mode="json") for f in findings]
    return response


@router.get("/{job_id}/analysis")
def get_repo_scan_analysis(
    job_id: str,
    organisation_id: str = Depends(get_current_org),
    repository: Repository = Depends(get_repository),
) -> dict:
    """Prioritised code-analyst view of a completed scan."""
    job = job_registry.get_job(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="scan job not found")
    if job["status"] != RepoScanStatus.completed.value:
        return {"job_id": job_id, "status": job["status"], "analysis": []}

    result = job.get("result") or {}
    scan_id = result.get("scan_id")
    if not scan_id:
        return {"job_id": job_id, "status": job["status"], "analysis": []}

    rows, _ = repository.list_repository_findings(
        organisation_id, limit=1000, offset=0
    )
    raw = []
    for row in rows:
        if row.scan_id != scan_id:
            continue
        evidence, _ = repository.list_finding_evidence(
            row.finding_id, organisation_id, limit=50, offset=0
        )
        raw.append(repo_finding_to_schema(row, evidence).model_dump(mode="json"))
    return {
        "job_id": job_id,
        "status": job["status"],
        "analysis": analyse_scan(raw),
    }


@router.get("", response_model=PaginatedResponse[dict])
def list_repo_scans(
    limit: int = Query(20, ge=1, le=200),
    offset: int = Query(0, ge=0),
    organisation_id: str = Depends(get_current_org),
    repository: Repository = Depends(get_repository),
) -> PaginatedResponse[dict]:
    rows, total = repository.list_repository_scans(
        organisation_id, limit, offset
    )
    return PaginatedResponse[dict](
        items=[
            {
                "scan_id": row.scan_id,
                "repository_url": row.repository_url,
                "commit_hash": row.commit_hash,
                "status": row.status,
                "selected_profile": row.selected_profile,
                "scan_time": row.scan_time.isoformat() if row.scan_time else None,
            }
            for row in rows
        ],
        total=total,
        limit=limit,
        offset=offset,
    )
