"""Rules API endpoints."""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query

from app.api.serializers import rule_to_schema
from app.core.auth import get_current_org
from app.repository.factory import get_repository
from app.repository.repository import Repository
from app.rules.loader import get_applicable_rules
from app.schemas.common import PaginatedResponse
from app.schemas.regulatory import RegulatoryRule

router = APIRouter(prefix="/rules", tags=["rules"])


@router.get("", response_model=PaginatedResponse[RegulatoryRule])
def list_rules(
    limit: int = Query(20, ge=1, le=200),
    offset: int = Query(0, ge=0),
    jurisdiction: Optional[str] = Query(None),
    authority: Optional[str] = Query(None),
    category: Optional[str] = Query(None),
    size_class: Optional[str] = Query(None),
    sector: Optional[str] = Query(None),
    organisation_id: str = Depends(get_current_org),
    repository: Repository = Depends(get_repository),
) -> PaginatedResponse[RegulatoryRule]:
    """List rules with optional filters.

    If size_class/sector provided, uses applicability filter.
    Otherwise uses repository with jurisdiction/authority filters.
    """
    # Use applicability filter if profile params provided
    if any([size_class, sector]):
        rules = get_applicable_rules(
            size_class=size_class,
            sector=sector,
            category=category,
        )
        # Apply additional filters
        if authority:
            rules = [r for r in rules if r.authority == authority]
        if jurisdiction:
            rules = [r for r in rules if r.jurisdiction == jurisdiction]

        total = len(rules)
        page = rules[offset : offset + limit]
        schemas = [rule_to_schema(r, []) for r in page]
        return PaginatedResponse[RegulatoryRule](items=schemas, total=total, limit=limit, offset=offset)

    # Use repository
    rows, _ = repository.list_regulatory_rules(organisation_id, limit=1000, offset=0)

    # Apply filters in memory
    if authority:
        rows = [r for r in rows if (r.authority or "").upper() == authority.upper()]
    if jurisdiction:
        rows = [r for r in rows if (r.jurisdiction or "").upper() == jurisdiction.upper()]
    if category:
        rows = [r for r in rows if (r.category or "").upper() == category.upper()]

    # Latest version per rule_id
    latest: dict[str, Any] = {}
    for row in rows:
        current = latest.get(row.rule_id)
        if current is None or (row.version_label or "") > (getattr(current, "version_label", None) or ""):
            latest[row.rule_id] = row

    items = sorted(latest.values(), key=lambda r: (r.authority or "", r.rule_id))
    total = len(items)
    page = items[offset : offset + limit]

    schemas = []
    for row in page:
        evidence, _ = repository.list_rule_evidence(row.rule_id, organisation_id, limit=10, offset=0)
        schemas.append(rule_to_schema(row, evidence))

    return PaginatedResponse[RegulatoryRule](items=schemas, total=total, limit=limit, offset=offset)


@router.get("/{rule_id}", response_model=RegulatoryRule)
def get_rule(
    rule_id: str,
    organisation_id: str = Depends(get_current_org),
    repository: Repository = Depends(get_repository),
) -> RegulatoryRule:
    """Get a specific rule by ID (latest version)."""
    rows, _ = repository.list_regulatory_rules(organisation_id, limit=1000, offset=0)
    matches = [r for r in rows if r.rule_id == rule_id]
    if not matches:
        raise HTTPException(status_code=404, detail="Rule not found")

    latest = max(matches, key=lambda r: r.version_label or "")
    evidence, _ = repository.list_rule_evidence(rule_id, organisation_id, limit=10, offset=0)
    return rule_to_schema(latest, evidence)


@router.get("/stats/summary")
def rules_stats(
    organisation_id: str = Depends(get_current_org),
    repository: Repository = Depends(get_repository),
) -> dict[str, Any]:
    """Get rule library statistics."""
    rows, _ = repository.list_regulatory_rules(organisation_id, limit=10000, offset=0)

    by_authority: dict[str, int] = {}
    by_category: dict[str, int] = {}
    by_jurisdiction: dict[str, int] = {}
    by_status: dict[str, int] = {}

    for row in rows:
        by_authority[row.authority or "UNKNOWN"] = by_authority.get(row.authority or "UNKNOWN", 0) + 1
        by_category[row.category or "UNKNOWN"] = by_category.get(row.category or "UNKNOWN", 0) + 1
        by_jurisdiction[row.jurisdiction or "UNKNOWN"] = by_jurisdiction.get(row.jurisdiction or "UNKNOWN", 0) + 1
        by_status[row.status or "UNKNOWN"] = by_status.get(row.status or "UNKNOWN", 0) + 1

    # Unique rule_ids (latest version)
    unique_ids = set(r.rule_id for r in rows)

    return {
        "total_versions": len(rows),
        "unique_rules": len(unique_ids),
        "by_authority": by_authority,
        "by_category": by_category,
        "by_jurisdiction": by_jurisdiction,
        "by_status": by_status,
    }


__all__ = ["router"]