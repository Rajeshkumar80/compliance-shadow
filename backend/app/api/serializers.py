"""ORM row → Pydantic schema mappers shared by the API routes."""

from __future__ import annotations

from typing import Any, Iterable

from app.schemas.findings import FindingEvidenceItem
from app.schemas.organisations import Organisation
from app.schemas.regulatory import (
    DocumentVersion,
    RegulatoryChange,
    RegulatoryDocument,
    RegulatoryRule,
    RuleEvidence,
)
from app.schemas.repo_scan import LineRange, RepoFinding
from app.schemas.sources import SourceDocument


def organisation_to_schema(row: Any) -> Organisation:
    return Organisation(
        organisation_id=row.organisation_id,
        name=row.name,
        jurisdiction=row.jurisdiction,
        industry=row.industry,
        policy_profile=row.policy_profile,
        created_at=row.created_at,
    )


def source_to_schema(row: Any) -> SourceDocument:
    return SourceDocument(
        source_id=row.source_id,
        source_url=row.source_url,
        authority=row.authority,
        title=row.title,
        publication_date=row.publication_date,
        content_hash=row.content_hash,
        duckduckgo_query=row.duckduckgo_query,
        created_at=row.created_at,
    )


def version_to_schema(row: Any) -> DocumentVersion:
    return DocumentVersion(
        version_id=row.version_id,
        document_id=row.document_id or "",
        version_label=row.version_label or "",
        retrieval_timestamp=row.retrieval_timestamp,
        extraction_status=row.extraction_status,
    )


def document_to_schema(doc: Any, versions: Iterable[Any]) -> RegulatoryDocument:
    return RegulatoryDocument(
        document_id=doc.source_id,
        title=doc.title,
        authority=doc.authority,
        source_url=doc.source_url,
        publication_date=doc.publication_date,
        versions=[version_to_schema(v) for v in versions],
    )


def rule_to_schema(row: Any, evidence: Iterable[Any]) -> RegulatoryRule:
    rule_id = getattr(row, "rule_id", None) or getattr(row, "id", "")
    version_label = getattr(row, "version_label", None) or f"v{getattr(row, 'version', 1)}"
    raw_cat = getattr(row, "category", None)
    category = raw_cat.value if hasattr(raw_cat, "value") else raw_cat
    status = getattr(row, "status", None) or (
        "needs_review" if getattr(row, "needs_review", False) else "active"
    )
    raw_applies = getattr(row, "applies_to", None) or ["all"]
    applies_to = [a.value if hasattr(a, "value") else str(a) for a in raw_applies]
    sector_tags = [str(s) for s in (getattr(row, "sector_tags", None) or ["all"])]
    ev_list = list(evidence)
    source_url = getattr(row, "source_url", None) or (
        getattr(ev_list[0], "source_url", None) if ev_list else None
    )
    return RegulatoryRule(
        rule_id=rule_id,
        version_label=version_label,
        title=row.title,
        obligation=row.obligation,
        effective_date=getattr(row, "effective_date", None),
        jurisdiction=row.jurisdiction,
        authority=getattr(row, "authority", None),
        category=category,
        status=status,
        applies_to=applies_to,
        sector_tags=sector_tags,
        source_url=source_url,
        source_quote=getattr(row, "source_quote", None),
        rule_type=getattr(row, "rule_type", None) or "regulation",
        fetched_at=getattr(row, "fetched_at", None),
        created_at=getattr(row, "created_at", None),
        evidence=[
            RuleEvidence(
                evidence_id=e.evidence_id,
                rule_id=e.rule_id or rule_id,
                document_version=e.document_version,
                page=e.page,
                clause_reference=e.clause_reference,
                supporting_excerpt=e.supporting_excerpt,
                source_url=getattr(e, "source_url", None),
                pinecone_vector_id=e.pinecone_vector_id,
            )
            for e in ev_list
        ],
    )


def change_to_schema(row: Any) -> RegulatoryChange:
    return RegulatoryChange(
        change_id=row.change_id,
        title=row.title or "",
        description=row.description,
        status=row.status,
        source_document_id=row.source_document_id,
        created_at=row.created_at,
    )


def evidence_to_schema(row: Any) -> FindingEvidenceItem:
    return FindingEvidenceItem(
        source_url=row.source_url,
        source_reference=row.source_reference,
        document_version=row.document_version,
        page=row.page,
        clause_reference=row.clause_reference,
        excerpt=row.excerpt,
        explanation=row.explanation,
        rule_version=row.rule_version,
    )


def repo_finding_to_schema(row: Any, evidence: Iterable[Any]) -> RepoFinding:
    line_range = None
    if isinstance(row.line_range, dict) and "start" in row.line_range and "end" in row.line_range:
        line_range = LineRange(start=row.line_range["start"], end=row.line_range["end"])
    return RepoFinding(
        finding_id=row.finding_id,
        check_id=row.check_id,
        rule_id=row.rule_id,
        severity=row.severity or "medium",
        confidence=row.confidence if row.confidence is not None else 0.5,
        status=row.status,
        file_path=row.file_path,
        line_range=line_range,
        summary=row.summary,
        evidence=[evidence_to_schema(e) for e in evidence],
        recommended_action=row.recommended_action,
        requires_human_review=bool(row.requires_human_review),
    )
