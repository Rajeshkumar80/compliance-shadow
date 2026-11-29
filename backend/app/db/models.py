"""SQLAlchemy 2.x ORM models for Compliance Shadow.

Covers every entity in ARCHITECTURE.md §6 / README §9:

    Organisation, SourceDocument, DocumentVersion, RegulatoryRule (versioned),
    RuleEvidence, RuleRelationship, OrganizationProfile, BusinessRecord,
    RepositoryScan, RepositoryFinding, FindingEvidence, LangSmithRun,
    RemediationProposal, ReviewDecision, RegulatoryChange, ImpactAssessment.

Conventions:
- UUID string primary keys (generated in Python).
- ``organisation_id`` foreign key on all tenant-scoped tables (multi-tenancy).
- ``created_at`` / ``updated_at`` timestamps on mutable rows.
- RegulatoryRule keeps versions: each version is a new row sharing ``rule_id``
  with a distinct ``version_label``; existing rows are never overwritten.
"""

import uuid
from datetime import datetime
from typing import Any, Optional

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


def _uuid() -> str:
    return str(uuid.uuid4())


class Base(DeclarativeBase):
    """Declarative base for all ORM models."""


class Organisation(Base):
    __tablename__ = "organisations"

    organisation_id: Mapped[str] = mapped_column(String, primary_key=True)
    name: Mapped[str] = mapped_column(String, nullable=False)
    jurisdiction: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    industry: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    policy_profile: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )


class SourceDocument(Base):
    __tablename__ = "source_documents"

    source_id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    organisation_id: Mapped[Optional[str]] = mapped_column(
        ForeignKey("organisations.organisation_id"), nullable=True, index=True
    )
    source_url: Mapped[str] = mapped_column(Text, nullable=False)
    authority: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    title: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    publication_date: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    content_hash: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    duckduckgo_query: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )


class DocumentVersion(Base):
    __tablename__ = "document_versions"

    version_id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    document_id: Mapped[Optional[str]] = mapped_column(
        ForeignKey("source_documents.source_id"), nullable=True, index=True
    )
    organisation_id: Mapped[Optional[str]] = mapped_column(
        ForeignKey("organisations.organisation_id"), nullable=True, index=True
    )
    version_label: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    retrieval_timestamp: Mapped[Optional[datetime]] = mapped_column(
        DateTime, nullable=True
    )
    extraction_status: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )


class RegulatoryRule(Base):
    """Versioned rule: ``rule_id`` groups versions; ``version_label`` distinguishes
    them. Create inserts a new row — existing versions are never overwritten."""

    __tablename__ = "regulatory_rules"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    rule_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    organisation_id: Mapped[Optional[str]] = mapped_column(
        ForeignKey("organisations.organisation_id"), nullable=True, index=True
    )
    version_label: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    title: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    obligation: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    effective_date: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    jurisdiction: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    authority: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    category: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    applies_to: Mapped[Optional[Any]] = mapped_column(JSON, nullable=True)
    sector_tags: Mapped[Optional[Any]] = mapped_column(JSON, nullable=True)
    threshold: Mapped[Optional[Any]] = mapped_column(JSON, nullable=True)
    status: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )


class RuleEvidence(Base):
    __tablename__ = "rule_evidence"

    evidence_id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    rule_id: Mapped[Optional[str]] = mapped_column(String, nullable=True, index=True)
    organisation_id: Mapped[Optional[str]] = mapped_column(
        ForeignKey("organisations.organisation_id"), nullable=True, index=True
    )
    document_version: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    page: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    clause_reference: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    supporting_excerpt: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    source_url: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    pinecone_vector_id: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )


class RuleRelationship(Base):
    __tablename__ = "rule_relationships"

    relationship_id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    organisation_id: Mapped[Optional[str]] = mapped_column(
        ForeignKey("organisations.organisation_id"), nullable=True, index=True
    )
    source_rule_id: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    target_rule_id: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    relationship_type: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )


class OrganizationProfile(Base):
    __tablename__ = "organization_profiles"

    profile_id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    organisation_id: Mapped[Optional[str]] = mapped_column(
        ForeignKey("organisations.organisation_id"), nullable=True, index=True
    )
    jurisdiction: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    industry: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    product_categories: Mapped[Optional[Any]] = mapped_column(JSON, nullable=True)
    policy_profile: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    legal_name: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    size_class: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    sector: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    handles_personal_data: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    handles_payments: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    uses_cloud: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    exports: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    employee_count: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    annual_turnover_inr: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )


class BusinessRecord(Base):
    """Products, shipments, and business documents (impact assessment input)."""

    __tablename__ = "business_records"

    record_id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    organisation_id: Mapped[Optional[str]] = mapped_column(
        ForeignKey("organisations.organisation_id"), nullable=True, index=True
    )
    record_type: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    product_id: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    shipment_id: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    record_metadata: Mapped[Optional[Any]] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )


class RepositoryScan(Base):
    __tablename__ = "repository_scans"

    scan_id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    organisation_id: Mapped[Optional[str]] = mapped_column(
        ForeignKey("organisations.organisation_id"), nullable=True, index=True
    )
    repository_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    commit_hash: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    scan_time: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    selected_profile: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    scanner_versions: Mapped[Optional[Any]] = mapped_column(JSON, nullable=True)
    status: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )


class RepositoryFinding(Base):
    __tablename__ = "repository_findings"

    finding_id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    scan_id: Mapped[Optional[str]] = mapped_column(
        ForeignKey("repository_scans.scan_id"), nullable=True, index=True
    )
    organisation_id: Mapped[Optional[str]] = mapped_column(
        ForeignKey("organisations.organisation_id"), nullable=True, index=True
    )
    check_id: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    rule_id: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    severity: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    confidence: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    status: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    file_path: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    line_range: Mapped[Optional[Any]] = mapped_column(JSON, nullable=True)
    summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    recommended_action: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    requires_human_review: Mapped[Optional[bool]] = mapped_column(
        Boolean, nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )


class FindingEvidence(Base):
    __tablename__ = "finding_evidence"

    evidence_id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    finding_id: Mapped[Optional[str]] = mapped_column(
        ForeignKey("repository_findings.finding_id"), nullable=True, index=True
    )
    organisation_id: Mapped[Optional[str]] = mapped_column(
        ForeignKey("organisations.organisation_id"), nullable=True, index=True
    )
    excerpt: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    source_reference: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    rule_version: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    explanation: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    source_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    document_version: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    page: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    clause_reference: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )


class LangSmithRun(Base):
    __tablename__ = "langsmith_runs"

    run_id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    organisation_id: Mapped[Optional[str]] = mapped_column(
        ForeignKey("organisations.organisation_id"), nullable=True, index=True
    )
    prompt_version: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    model_id: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    langsmith_trace_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    evaluation_scores: Mapped[Optional[Any]] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )


class RemediationProposal(Base):
    __tablename__ = "remediation_proposals"

    proposal_id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    finding_id: Mapped[Optional[str]] = mapped_column(
        ForeignKey("repository_findings.finding_id"), nullable=True, index=True
    )
    organisation_id: Mapped[Optional[str]] = mapped_column(
        ForeignKey("organisations.organisation_id"), nullable=True, index=True
    )
    suggested_action: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    patch: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    validation_status: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    approver: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    decision_history: Mapped[Optional[Any]] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )


class ReviewDecision(Base):
    __tablename__ = "review_decisions"

    decision_id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    finding_id: Mapped[Optional[str]] = mapped_column(
        ForeignKey("repository_findings.finding_id"), nullable=True, index=True
    )
    organisation_id: Mapped[Optional[str]] = mapped_column(
        ForeignKey("organisations.organisation_id"), nullable=True, index=True
    )
    decision: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    reviewer_note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    reviewer_id: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )


class RegulatoryChange(Base):
    __tablename__ = "regulatory_changes"

    change_id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    organisation_id: Mapped[Optional[str]] = mapped_column(
        ForeignKey("organisations.organisation_id"), nullable=True, index=True
    )
    title: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    status: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    source_document_id: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )


class ImpactAssessment(Base):
    __tablename__ = "impact_assessments"

    assessment_id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    organisation_id: Mapped[Optional[str]] = mapped_column(
        ForeignKey("organisations.organisation_id"), nullable=True, index=True
    )
    regulatory_change_id: Mapped[Optional[str]] = mapped_column(
        ForeignKey("regulatory_changes.change_id"), nullable=True, index=True
    )
    record_scope: Mapped[Optional[Any]] = mapped_column(JSON, nullable=True)
    status: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    findings: Mapped[Optional[Any]] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )


__all__ = [
    "Base",
    "Organisation",
    "SourceDocument",
    "DocumentVersion",
    "RegulatoryRule",
    "RuleEvidence",
    "RuleRelationship",
    "OrganizationProfile",
    "BusinessRecord",
    "RepositoryScan",
    "RepositoryFinding",
    "FindingEvidence",
    "LangSmithRun",
    "RemediationProposal",
    "ReviewDecision",
    "RegulatoryChange",
    "ImpactAssessment",
]
