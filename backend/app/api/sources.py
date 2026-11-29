"""Source ingestion endpoints (DuckDuckGo discovery + document fetch)."""

from __future__ import annotations

from fastapi import APIRouter, BackgroundTasks, Depends, Query

from app.api.serializers import source_to_schema
from app.core.auth import get_current_org
from app.core.jobs import COMPLETED, FAILED, RUNNING, job_registry
from app.repository.factory import get_repository
from app.repository.repository import Repository
from app.ingestion.source_sync import sync_sources
from app.schemas.sources import SourceDocument, SourceSyncResponse
from app.schemas.common import PaginatedResponse

router = APIRouter(prefix="/sources", tags=["sources"])


def _run_sync(job_id: str, organisation_id: str) -> None:
    """Background job: sync sources with its own DB session."""
    from app.db import local_store
    from app.repository.local_repository import LocalRepository

    job_registry.update_job(job_id, RUNNING)
    session = local_store.SessionLocal()
    try:
        stored = sync_sources(
            LocalRepository(session=session), organisation_id=organisation_id
        )
        job_registry.update_job(
            job_id, COMPLETED, {"documents_stored": stored}
        )
    except Exception as exc:  # noqa: BLE001 - job must record failure, not crash
        job_registry.update_job(job_id, FAILED, {"error": str(exc)[:300]})
    finally:
        session.close()


@router.post("/sync", status_code=202, response_model=SourceSyncResponse)
def start_source_sync(
    background_tasks: BackgroundTasks,
    organisation_id: str = Depends(get_current_org),
) -> SourceSyncResponse:
    """Queue a DuckDuckGo discovery + fetch cycle; returns the job id."""
    job_id = job_registry.create_job("source_sync", {"organisation_id": organisation_id})
    background_tasks.add_task(_run_sync, job_id, organisation_id)
    return SourceSyncResponse(job_id=job_id)


@router.get("/sync/{job_id}")
def get_source_sync_status(job_id: str) -> dict:
    job = job_registry.get_job(job_id)
    if job is None:
        from fastapi import HTTPException

        raise HTTPException(status_code=404, detail="job not found")
    return job


@router.get("", response_model=PaginatedResponse[SourceDocument])
def list_sources(
    limit: int = Query(20, ge=1, le=200),
    offset: int = Query(0, ge=0),
    organisation_id: str = Depends(get_current_org),
    repository: Repository = Depends(get_repository),
) -> PaginatedResponse[SourceDocument]:
    rows, total = repository.list_source_documents(organisation_id, limit, offset)
    return PaginatedResponse[SourceDocument](
        items=[source_to_schema(row) for row in rows],
        total=total,
        limit=limit,
        offset=offset,
    )
