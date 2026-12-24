"""Aggregate all v1 routers under ``/api/v1``."""

from fastapi import APIRouter

from app.api import (
    admin,
    business_profile,
    document_checks,
    findings,
    impact,
    ml,
    organisations,
    regulatory,
    repo_scans,
    reports,
    rules,
    sources,
)

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(admin.router)
api_router.include_router(organisations.router)
api_router.include_router(sources.router)
api_router.include_router(regulatory.router)
api_router.include_router(rules.router)
api_router.include_router(business_profile.router)
api_router.include_router(document_checks.router)
api_router.include_router(impact.router)
api_router.include_router(ml.router)
api_router.include_router(findings.router)
api_router.include_router(repo_scans.router)
api_router.include_router(reports.router)


from app.store.factory import get_store_mode


@api_router.get("/status", tags=["health"])
def v1_status() -> dict[str, str]:
    return {"version": "v1", "status": "ok", "storage_mode": get_store_mode()}
