"""MongoDB document models (Pydantic) for Compliance Shadow.

These mirror the SQLAlchemy models but use MongoDB-native patterns:
- UUID string IDs
- Embedded documents where appropriate
- Indexes declared per collection
"""

import uuid
from datetime import datetime
from typing import Any, Optional
from pydantic import BaseModel, Field, ConfigDict


def _uuid() -> str:
    return str(uuid.uuid4())


def _now() -> datetime:
    return datetime.utcnow()


class MongoOrganisation(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    organisation_id: str = Field(default_factory=_uuid, alias="_id")
    name: str
    jurisdiction: Optional[str] = None
    industry: Optional[str] = None
    policy_profile: Optional[str] = None
    created_at: datetime = Field(default_factory=_now)
    updated_at: datetime = Field(default_factory=_now)


class MongoSourceDocument(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    source_id: str = Field(default_factory=_uuid, alias="_id")
    organisation_id: Optional[str] = None
    source_url: str
    authority: Optional[str] = None
    title: Optional[str] = None
    publication_date: Optional[str] = None
    content_hash: Optional[str] = None
    duckduckgo_query: Optional[str] = None
    created_at: datetime = Field(default_factory=_now)
    updated_at: datetime = Field(default_factory=_now)


class MongoDocumentVersion(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    version_id: str = Field(default_factory=_uuid, alias="_id")
    document_id: Optional[str] = None
    organisation_id: Optional[str] = None
    version_label: Optional[str] = None
    retrieval_timestamp: Optional[datetime] = None
    extraction_status: Optional[str] = None
    created_at: datetime = Field(default_factory=_now)
    updated_at: datetime = Field(default_factory=_now)


class MongoRegulatoryRule(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    id: str = Field(default_factory=_uuid, alias="_id")
    rule_id: str
    organisation_id: Optional[str] = None
    version_label: Optional[str] = None
    title: Optional[str] = None
    obligation: Optional[str] = None
    effective_date: Optional[str] = None
    jurisdiction: Optional[str] = None
    authority: Optional[str] = None
    category: Optional[str] = None
    applies_to: Optional[Any] = None
    sector_tags: Optional[Any] = None
    threshold: Optional[Any] = None
    status: Optional[str] = None
    created_at: datetime = Field(default_factory=_now)
    updated_at: datetime = Field(default_factory=_now)


class MongoRuleEvidence(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    evidence_id: str = Field(default_factory=_uuid, alias="_id")
    rule_id: Optional[str] = None
    organisation_id: Optional[str] = None
    document_version: Optional[str] = None
    page: Optional[int] = None
    clause_reference: Optional[str] = None
    supporting_excerpt: Optional[str] = None
    source_url: Optional[str] = None
    pinecone_vector_id: Optional[str] = None
    created_at: datetime = Field(default_factory=_now)
    updated_at: datetime = Field(default_factory=_now)


class MongoRuleRelationship(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    relationship_id: str = Field(default_factory=_uuid, alias="_id")
    organisation_id: Optional[str] = None
    source_rule_id: Optional[str] = None
    target_rule_id: Optional[str] = None
    relationship_type: Optional[str] = None
    created_at: datetime = Field(default_factory=_now)
    updated_at: datetime = Field(default_factory=_now)


class MongoOrganizationProfile(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    profile_id: str = Field(default_factory=_uuid, alias="_id")
    organisation_id: Optional[str] = None
    jurisdiction: Optional[str] = None
    industry: Optional[str] = None
    product_categories: Optional[Any] = None
    policy_profile: Optional[str] = None
    legal_name: Optional[str] = None
    size_class: Optional[str] = None
    sector: Optional[str] = None
    handles_personal_data: Optional[bool] = None
    handles_payments: Optional[bool] = None
    uses_cloud: Optional[bool] = None
    exports: Optional[bool] = None
    employee_count: Optional[int] = None
    annual_turnover_inr: Optional[float] = None
    created_at: datetime = Field(default_factory=_now)
    updated_at: datetime = Field(default_factory=_now)


class MongoBusinessRecord(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    record_id: str = Field(default_factory=_uuid, alias="_id")
    organisation_id: Optional[str] = None
    record_type: Optional[str] = None
    product_id: Optional[str] = None
    shipment_id: Optional[str] = None
    record_metadata: Optional[Any] = None
    created_at: datetime = Field(default_factory=_now)
    updated_at: datetime = Field(default_factory=_now)


class MongoRepositoryScan(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    scan_id: str = Field(default_factory=_uuid, alias="_id")
    organisation_id: Optional[str] = None
    repository_url: Optional[str] = None
    commit_hash: Optional[str] = None
    scan_time: Optional[datetime] = None
    selected_profile: Optional[str] = None
    scanner_versions: Optional[Any] = None
    status: Optional[str] = None
    created_at: datetime = Field(default_factory=_now)
    updated_at: datetime = Field(default_factory=_now)


class MongoRepositoryFinding(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    finding_id: str = Field(default_factory=_uuid, alias="_id")
    scan_id: Optional[str] = None
    organisation_id: Optional[str] = None
    check_id: Optional[str] = None
    rule_id: Optional[str] = None
    severity: Optional[str] = None
    confidence: Optional[float] = None
    status: Optional[str] = None
    file_path: Optional[str] = None
    line_range: Optional[Any] = None
    summary: Optional[str] = None
    recommended_action: Optional[str] = None
    requires_human_review: Optional[bool] = None
    created_at: datetime = Field(default_factory=_now)
    updated_at: datetime = Field(default_factory=_now)


class MongoFindingEvidence(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    evidence_id: str = Field(default_factory=_uuid, alias="_id")
    finding_id: Optional[str] = None
    organisation_id: Optional[str] = None
    excerpt: Optional[str] = None
    source_reference: Optional[str] = None
    rule_version: Optional[str] = None
    explanation: Optional[str] = None
    source_url: Optional[str] = None
    document_version: Optional[str] = None
    page: Optional[int] = None
    clause_reference: Optional[str] = None
    created_at: datetime = Field(default_factory=_now)
    updated_at: datetime = Field(default_factory=_now)


class MongoLangSmithRun(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    run_id: str = Field(default_factory=_uuid, alias="_id")
    organisation_id: Optional[str] = None
    prompt_version: Optional[str] = None
    model_id: Optional[str] = None
    langsmith_trace_url: Optional[str] = None
    evaluation_scores: Optional[Any] = None
    created_at: datetime = Field(default_factory=_now)
    updated_at: datetime = Field(default_factory=_now)


class MongoRemediationProposal(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    proposal_id: str = Field(default_factory=_uuid, alias="_id")
    finding_id: Optional[str] = None
    organisation_id: Optional[str] = None
    suggested_action: Optional[str] = None
    patch: Optional[str] = None
    validation_status: Optional[str] = None
    approver: Optional[str] = None
    decision_history: Optional[Any] = None
    created_at: datetime = Field(default_factory=_now)
    updated_at: datetime = Field(default_factory=_now)


class MongoReviewDecision(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    decision_id: str = Field(default_factory=_uuid, alias="_id")
    finding_id: Optional[str] = None
    organisation_id: Optional[str] = None
    decision: Optional[str] = None
    reviewer_note: Optional[str] = None
    reviewer_id: Optional[str] = None
    created_at: datetime = Field(default_factory=_now)
    updated_at: datetime = Field(default_factory=_now)


class MongoRegulatoryChange(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    change_id: str = Field(default_factory=_uuid, alias="_id")
    organisation_id: Optional[str] = None
    title: Optional[str] = None
    description: Optional[str] = None
    status: Optional[str] = None
    source_document_id: Optional[str] = None
    created_at: datetime = Field(default_factory=_now)
    updated_at: datetime = Field(default_factory=_now)


class MongoImpactAssessment(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    assessment_id: str = Field(default_factory=_uuid, alias="_id")
    organisation_id: Optional[str] = None
    regulatory_change_id: Optional[str] = None
    record_scope: Optional[Any] = None
    status: Optional[str] = None
    findings: Optional[Any] = None
    created_at: datetime = Field(default_factory=_now)
    updated_at: datetime = Field(default_factory=_now)


COLLECTION_MODELS = {
    "organisations": MongoOrganisation,
    "source_documents": MongoSourceDocument,
    "document_versions": MongoDocumentVersion,
    "regulatory_rules": MongoRegulatoryRule,
    "rule_evidence": MongoRuleEvidence,
    "rule_relationships": MongoRuleRelationship,
    "organization_profiles": MongoOrganizationProfile,
    "business_records": MongoBusinessRecord,
    "repository_scans": MongoRepositoryScan,
    "repository_findings": MongoRepositoryFinding,
    "finding_evidence": MongoFindingEvidence,
    "langsmith_runs": MongoLangSmithRun,
    "remediation_proposals": MongoRemediationProposal,
    "review_decisions": MongoReviewDecision,
    "regulatory_changes": MongoRegulatoryChange,
    "impact_assessments": MongoImpactAssessment,
}

INDEXES = {
    "organisations": ["name", "jurisdiction"],
    "source_documents": ["organisation_id", "authority", "content_hash"],
    "document_versions": ["document_id", "organisation_id"],
    "regulatory_rules": ["rule_id", "organisation_id", "jurisdiction", "authority", "category"],
    "rule_evidence": ["rule_id", "organisation_id", "pinecone_vector_id"],
    "rule_relationships": ["organisation_id", "source_rule_id", "target_rule_id"],
    "organization_profiles": ["organisation_id", "sector", "size_class"],
    "business_records": ["organisation_id", "record_type", "product_id", "shipment_id"],
    "repository_scans": ["organisation_id", "repository_url", "status"],
    "repository_findings": ["scan_id", "organisation_id", "check_id", "rule_id", "severity", "status"],
    "finding_evidence": ["finding_id", "organisation_id"],
    "langsmith_runs": ["organisation_id", "model_id"],
    "remediation_proposals": ["finding_id", "organisation_id"],
    "review_decisions": ["finding_id", "organisation_id"],
    "regulatory_changes": ["organisation_id", "source_document_id"],
    "impact_assessments": ["organisation_id", "regulatory_change_id"],
}

__all__ = [
    "COLLECTION_MODELS",
    "INDEXES",
    "MongoOrganisation",
    "MongoSourceDocument",
    "MongoDocumentVersion",
    "MongoRegulatoryRule",
    "MongoRuleEvidence",
    "MongoRuleRelationship",
    "MongoOrganizationProfile",
    "MongoBusinessRecord",
    "MongoRepositoryScan",
    "MongoRepositoryFinding",
    "MongoFindingEvidence",
    "MongoLangSmithRun",
    "MongoRemediationProposal",
    "MongoReviewDecision",
    "MongoRegulatoryChange",
    "MongoImpactAssessment",
]