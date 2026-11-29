"""Rules API endpoints."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Optional

from fastapi import APIRouter, Depends, HTTPException, Query

from app.api.serializers import rule_to_schema
from app.core.auth import get_current_org
from app.repository.factory import get_repository
from app.repository.repository import Repository
from app.rules.loader import get_applicable_rules
from app.schemas.common import PaginatedResponse
from app.schemas.regulatory import RegulatoryRule

router = APIRouter(prefix="/rules", tags=["rules"])

_RULES_ROOT = Path(__file__).resolve().parents[3] / "rules"


def _load_extracted_items() -> list[RegulatoryRule]:
    """Load extracted regulations and numeric limits from rules/ JSON files."""
    items: list[RegulatoryRule] = []
    reg_dir = _RULES_ROOT / "regulations"
    if reg_dir.exists():
        for jf in sorted(reg_dir.glob("*.json")):
            if jf.name.startswith("_"):
                continue
            try:
                for rec in json.loads(jf.read_text(encoding="utf-8")):
                    items.append(
                        RegulatoryRule(
                            rule_id=rec.get("id") or rec.get("rule_id", ""),
                            version_label=f"v{rec.get('version', 1)}",
                            title=rec.get("title"),
                            obligation=rec.get("obligation"),
                            effective_date=rec.get("effective_date"),
                            jurisdiction=rec.get("jurisdiction", "IN"),
                            authority=rec.get("authority"),
                            category=rec.get("category"),
                            status="needs_review" if rec.get("needs_review") else "active",
                            applies_to=rec.get("applies_to") or ["all"],
                            sector_tags=rec.get("sector_tags") or ["all"],
                            source_url=rec.get("source_url"),
                            source_quote=rec.get("source_quote"),
                            rule_type="regulation",
                        )
                    )
            except Exception:  # noqa: BLE001
                continue

    lim_dir = _RULES_ROOT / "limits"
    if lim_dir.exists():
        for jf in sorted(lim_dir.glob("batch_*.json")):
            try:
                for rec in json.loads(jf.read_text(encoding="utf-8")):
                    items.append(
                        RegulatoryRule(
                            rule_id=rec["limit_id"],
                            version_label=f"v{rec.get('version', 1)}",
                            title=f"{rec.get('authority', '')} Limit: {rec.get('metric', '').replace('_', ' ')} ({rec.get('comparator', '')} {rec.get('value', '')} {rec.get('unit', '')})",
                            obligation=rec.get("obligation_text"),
                            effective_date=rec.get("instrument_date") or (rec.get("fetched_at") or "")[:10],
                            jurisdiction=rec.get("jurisdiction", "IN"),
                            authority=rec.get("authority"),
                            category=rec.get("metric"),
                            status="needs_review" if rec.get("needs_review") else "active",
                            applies_to=rec.get("applies_to") or ["all"],
                            sector_tags=rec.get("sector_tags") or ["all"],
                            source_url=rec.get("source_url"),
                            source_quote=rec.get("source_quote"),
                            rule_type="numeric_limit",
                            fetched_at=rec.get("fetched_at"),
                        )
                    )
            except Exception:  # noqa: BLE001
                continue
    return items


@router.get("", response_model=PaginatedResponse[RegulatoryRule])
def list_rules(
    limit: int = Query(20, ge=1, le=500),
    offset: int = Query(0, ge=0),
    jurisdiction: Optional[str] = Query(None),
    authority: Optional[str] = Query(None),
    category: Optional[str] = Query(None),
    rule_type: Optional[str] = Query(None),
    applies_to: Optional[str] = Query(None),
    sort_by: Optional[str] = Query(None),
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
    seen_ids: set[str] = set()
    for row in page:
        evidence, _ = repository.list_rule_evidence(row.rule_id, organisation_id, limit=10, offset=0)
        schemas.append(rule_to_schema(row, evidence))
        seen_ids.add(row.rule_id)

    # Merge all repository rules + extracted regulations & numeric limits when no offset slice cut off repo
    all_repo_schemas = []
    for row in items:
        evidence, _ = repository.list_rule_evidence(row.rule_id, organisation_id, limit=10, offset=0)
        all_repo_schemas.append(rule_to_schema(row, evidence))

    merged: dict[str, RegulatoryRule] = {s.rule_id: s for s in all_repo_schemas}
    for ext in _load_extracted_items():
        if authority and (ext.authority or "").upper() != authority.upper():
            continue
        if jurisdiction and (ext.jurisdiction or "").upper() != jurisdiction.upper():
            continue
        if category and (ext.category or "").upper() != category.upper():
            continue
        if ext.rule_id not in merged:
            merged[ext.rule_id] = ext

    combined = list(merged.values())
    if rule_type:
        combined = [r for r in combined if r.rule_type == rule_type]
    if applies_to:
        combined = [
            r
            for r in combined
            if applies_to.lower() in [a.lower() for a in r.applies_to]
            or "all" in [a.lower() for a in r.applies_to]
        ]

    if sort_by == "latest":
        combined.sort(
            key=lambda r: (
                r.fetched_at or r.effective_date or "",
                1 if r.rule_type == "numeric_limit" else 0,
                r.rule_id,
            ),
            reverse=True,
        )
    else:
        combined.sort(key=lambda r: (r.authority or "", r.rule_id))

    total = len(combined)
    sliced = combined[offset : offset + limit]
    return PaginatedResponse[RegulatoryRule](items=sliced, total=total, limit=limit, offset=offset)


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