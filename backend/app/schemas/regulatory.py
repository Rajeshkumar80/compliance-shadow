"""Regulatory document, version, rule, evidence, and change schemas."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class DocumentVersion(BaseModel):
    version_id: str
    document_id: str
    version_label: str
    retrieval_timestamp: Optional[datetime] = None
    extraction_status: Optional[str] = None


class RegulatoryDocument(BaseModel):
    """Document detail with its version history."""

    document_id: str
    title: Optional[str] = None
    authority: Optional[str] = None
    source_url: Optional[str] = None
    publication_date: Optional[str] = None
    versions: list[DocumentVersion] = Field(default_factory=list)


class RuleEvidence(BaseModel):
    """Clause-level source evidence with a Pinecone cross-reference."""

    evidence_id: str
    rule_id: str
    document_version: Optional[str] = None
    page: Optional[int] = None
    clause_reference: Optional[str] = None
    supporting_excerpt: Optional[str] = None
    source_url: Optional[str] = None
    pinecone_vector_id: Optional[str] = None


class RegulatoryRule(BaseModel):
    """A versioned regulatory obligation. New versions are inserted, never
    overwritten."""

    rule_id: str
    version_label: Optional[str] = None
    title: Optional[str] = None
    obligation: Optional[str] = None
    effective_date: Optional[str] = None
    jurisdiction: Optional[str] = None
    authority: Optional[str] = None
    category: Optional[str] = None
    status: Optional[str] = None
    applies_to: list[str] = Field(default_factory=lambda: ["all"])
    sector_tags: list[str] = Field(default_factory=lambda: ["all"])
    source_url: Optional[str] = None
    source_quote: Optional[str] = None
    rule_type: str = "regulation"
    fetched_at: Optional[str] = None
    created_at: Optional[datetime] = None
    evidence: list[RuleEvidence] = Field(default_factory=list)


class RegulatoryChange(BaseModel):
    """Candidate or reviewed regulatory change."""

    change_id: str
    title: str
    description: Optional[str] = None
    status: Optional[str] = None
    source_document_id: Optional[str] = None
    created_at: Optional[datetime] = None
