"""Source ingestion endpoints (official web scraping, catalog, and DuckDuckGo sync)."""

from __future__ import annotations

import csv
import hashlib
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

import yaml
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from app.api.serializers import source_to_schema
from app.core.auth import AuthUser, get_current_org, require_role
from app.core.jobs import COMPLETED, FAILED, RUNNING, job_registry
from app.ingestion.source_sync import sync_sources
from app.ingestion.web_scraper import UnsafeScrapeUrlError, scrape_official_url
from app.repository.factory import get_repository
from app.repository.repository import Repository
from app.schemas.common import PaginatedResponse
from app.schemas.sources import SourceDocument, SourceSyncResponse

router = APIRouter(prefix="/sources", tags=["sources"])

_ROOT = Path(__file__).resolve().parents[3]
_SOURCES_YAML = _ROOT / "rules" / "sources.yaml"
_FETCH_LOG = _ROOT / "rules" / "sources_cache" / "FETCH_LOG.csv"
_CACHE_DIR = _ROOT / "rules" / "sources_cache"


class ScrapeUrlRequest(BaseModel):
    url: str = Field(..., min_length=10)
    authority: str = Field(default="Official India Source", min_length=1)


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


@router.get("/catalog")
def get_sources_catalog(
    _org: str = Depends(get_current_org),
) -> dict[str, Any]:
    """Return configured sources from sources.yaml plus latest FETCH_LOG status."""
    configured: list[dict[str, Any]] = []
    if _SOURCES_YAML.exists():
        data = yaml.safe_load(_SOURCES_YAML.read_text(encoding="utf-8")) or {}
        for entry in data.get("sources", []):
            configured.append(
                {
                    "authority": entry.get("authority"),
                    "base_url": entry.get("base_url"),
                    "urls": entry.get("urls", []),
                }
            )

    latest_logs: dict[str, dict[str, str]] = {}
    if _FETCH_LOG.exists():
        with _FETCH_LOG.open(encoding="utf-8", errors="replace") as fh:
            for row in csv.DictReader(fh):
                latest_logs[row.get("url", "")] = row

    cached_files = (
        sorted(
            f.name
            for f in _CACHE_DIR.glob("*.txt")
            if not f.name.startswith("FETCH") and not f.name.endswith(".csv")
        )
        if _CACHE_DIR.exists()
        else []
    )

    return {
        "authorities": configured,
        "latest_fetch_log": list(latest_logs.values()),
        "cached_file_count": len(cached_files),
    }


@router.post("/scrape-url")
def scrape_url_endpoint(
    payload: ScrapeUrlRequest,
    user: AuthUser = Depends(require_role("analyst", "reviewer", "admin")),
    repository: Repository = Depends(get_repository),
) -> dict[str, Any]:
    """Safely scrape a verified HTTPS official URL and persist it to SQLite."""
    try:
        scraped = scrape_official_url(payload.url)
    except UnsafeScrapeUrlError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=502, detail=f"Scrape failed: {type(exc).__name__}") from exc

    content_hash = "sha256:" + hashlib.sha256(scraped["text"].encode("utf-8")).hexdigest()
    doc = repository.create_source_document(
        user.org_id,
        {
            "source_url": scraped["url"],
            "authority": payload.authority,
            "title": scraped["title"],
            "publication_date": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
            "content_hash": content_hash,
            "duckduckgo_query": "live_web_scrape",
        },
    )
    repository.create_document_version(
        user.org_id,
        doc.source_id,
        {
            "version_label": "v1",
            "retrieval_timestamp": datetime.utcnow(),
            "extraction_status": "complete",
        },
    )
    repository.create_langsmith_run(
        user.org_id,
        {
            "prompt_version": "web-scrape-v1",
            "model_id": "scraper",
            "evaluation_scores": {
                "url": scraped["url"],
                "chars": scraped["chars"],
                "resolved_pdf_url": scraped["resolved_pdf_url"],
                "prompt_injection_hits": scraped["prompt_injection_hits"],
            },
        },
    )
    return {
        "source_id": doc.source_id,
        "url": scraped["url"],
        "resolved_pdf_url": scraped["resolved_pdf_url"],
        "title": scraped["title"],
        "chars": scraped["chars"],
        "prompt_injection_hits": scraped["prompt_injection_hits"],
        "preview": scraped["text"][:600],
    }


@router.post("/sync", status_code=202, response_model=SourceSyncResponse)
def start_source_sync(
    background_tasks: BackgroundTasks,
    user: AuthUser = Depends(require_role("analyst", "reviewer", "admin")),
) -> SourceSyncResponse:
    """Queue a DuckDuckGo discovery + fetch cycle; returns the job id."""
    organisation_id = user.org_id
    job_id = job_registry.create_job("source_sync", {"organisation_id": organisation_id})
    background_tasks.add_task(_run_sync, job_id, organisation_id)
    return SourceSyncResponse(job_id=job_id)


@router.get("/sync/{job_id}")
def get_source_sync_status(job_id: str) -> dict:
    job = job_registry.get_job(job_id)
    if job is None:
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
