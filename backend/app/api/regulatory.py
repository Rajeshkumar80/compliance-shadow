"""Regulatory document and change endpoints."""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query

from app.api.serializers import change_to_schema, document_to_schema, rule_to_schema
from app.core.auth import get_current_org
from app.repository.factory import get_repository
from app.repository.repository import Repository
from app.schemas.common import PaginatedResponse
from app.schemas.regulatory import (
    RegulatoryChange,
    RegulatoryDocument,
    RegulatoryRule,
)

router = APIRouter(tags=["regulatory"])


@router.get(
    "/regulatory-documents", response_model=PaginatedResponse[RegulatoryDocument]
)
def list_regulatory_documents(
    limit: int = Query(20, ge=1, le=200),
    offset: int = Query(0, ge=0),
    organisation_id: str = Depends(get_current_org),
    repository: Repository = Depends(get_repository),
) -> PaginatedResponse[RegulatoryDocument]:
    rows, total = repository.list_source_documents(organisation_id, limit, offset)
    items = []
    for row in rows:
        versions, _ = repository.list_document_versions(
            row.source_id, organisation_id, limit=100, offset=0
        )
        items.append(document_to_schema(row, versions))
    return PaginatedResponse[RegulatoryDocument](
        items=items, total=total, limit=limit, offset=offset
    )


@router.get(
    "/regulatory-documents/{document_id}", response_model=RegulatoryDocument
)
def get_regulatory_document(
    document_id: str,
    organisation_id: str = Depends(get_current_org),
    repository: Repository = Depends(get_repository),
) -> RegulatoryDocument:
    doc = repository.get_source_document(document_id)
    if doc is None:
        raise HTTPException(status_code=404, detail="document not found")
    versions, _ = repository.list_document_versions(
        document_id, organisation_id, limit=200, offset=0
    )
    return document_to_schema(doc, versions)


@router.get(
    "/regulatory-rules", response_model=PaginatedResponse[RegulatoryRule]
)
def list_regulatory_rules(
    limit: int = Query(100, ge=1, le=200),
    offset: int = Query(0, ge=0),
    jurisdiction: Optional[str] = None,
    organisation_id: str = Depends(get_current_org),
    repository: Repository = Depends(get_repository),
) -> PaginatedResponse[RegulatoryRule]:
    """Every rule in the library, latest version per rule_id.

    ``jurisdiction`` filters to a single code (e.g. ``IN``, ``EU``, ``US``).
    """
    # shortcut: filter + latest-version selection in memory (prototype scale);
    # move into SQL when the rule library grows.
    rows, _ = repository.list_regulatory_rules(organisation_id, limit=1000, offset=0)
    if jurisdiction:
        rows = [row for row in rows if (row.jurisdiction or "").upper() == jurisdiction.upper()]
    latest: dict[str, object] = {}
    for row in rows:
        current = latest.get(row.rule_id)
        if current is None or (row.version_label or "") > (getattr(current, "version_label", None) or ""):
            latest[row.rule_id] = row
    items = sorted(
        latest.values(), key=lambda row: ((row.jurisdiction or ""), row.rule_id)
    )
    page = items[offset : offset + limit]
    schemas = []
    for row in page:
        evidence, _ = repository.list_rule_evidence(
            row.rule_id, organisation_id, limit=10, offset=0
        )
        schemas.append(rule_to_schema(row, evidence))
    return PaginatedResponse[RegulatoryRule](
        items=schemas, total=len(items), limit=limit, offset=offset
    )


@router.get(
    "/regulatory-changes", response_model=PaginatedResponse[RegulatoryChange]
)
def list_regulatory_changes(
    limit: int = Query(20, ge=1, le=200),
    offset: int = Query(0, ge=0),
    organisation_id: str = Depends(get_current_org),
    repository: Repository = Depends(get_repository),
) -> PaginatedResponse[RegulatoryChange]:
    rows, total = repository.list_regulatory_changes(organisation_id, limit, offset)
    return PaginatedResponse[RegulatoryChange](
        items=[change_to_schema(row) for row in rows],
        total=total,
        limit=limit,
        offset=offset,
    )
