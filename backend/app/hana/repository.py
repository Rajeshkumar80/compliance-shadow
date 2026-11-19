"""Abstract base class ``Repository``.

Defines the full data-access interface used by every service layer. The local
SQLite implementation (``LocalRepository``) is used by default. When
``DATA_BACKEND=hana``, ``HanaRepository`` (a stub) would be selected — that is
deferred.

Every list method accepts:
- ``organisation_id`` for multi-tenant isolation.
- ``limit`` / ``offset`` for pagination.

Rule creation inserts a new version row; existing versions are never overwritten.
"""

from abc import ABC, abstractmethod
from typing import Any, Optional


class Repository(ABC):
    """Abstract data-access layer covering all 13+ domain entities."""

    # ------------------------------------------------------------------
    # Organisation
    # ------------------------------------------------------------------

    @abstractmethod
    def create_organisation(self, data: dict[str, Any]) -> Any:
        ...

    @abstractmethod
    def get_organisation(self, organisation_id: str) -> Optional[Any]:
        ...

    @abstractmethod
    def list_organisations(
        self, limit: int = 20, offset: int = 0
    ) -> tuple[list[Any], int]:
        ...

    # ------------------------------------------------------------------
    # SourceDocument
    # ------------------------------------------------------------------

    @abstractmethod
    def create_source_document(
        self, organisation_id: str, data: dict[str, Any]
    ) -> Any:
        ...

    @abstractmethod
    def get_source_document(self, source_id: str) -> Optional[Any]:
        ...

    @abstractmethod
    def list_source_documents(
        self, organisation_id: str, limit: int = 20, offset: int = 0
    ) -> tuple[list[Any], int]:
        ...

    # ------------------------------------------------------------------
    # DocumentVersion
    # ------------------------------------------------------------------

    @abstractmethod
    def create_document_version(
        self, organisation_id: str, document_id: str, data: dict[str, Any]
    ) -> Any:
        ...

    @abstractmethod
    def get_document_version(self, version_id: str) -> Optional[Any]:
        ...

    @abstractmethod
    def list_document_versions(
        self,
        document_id: str,
        organisation_id: str,
        limit: int = 20,
        offset: int = 0,
    ) -> tuple[list[Any], int]:
        ...

    # ------------------------------------------------------------------
    # RegulatoryRule (versioned — new row per version, never overwrite)
    # ------------------------------------------------------------------

    @abstractmethod
    def create_regulatory_rule(
        self, organisation_id: str, data: dict[str, Any]
    ) -> Any:
        """Insert a new version row for the rule (keeps all prior versions)."""
        ...

    @abstractmethod
    def get_regulatory_rule(self, row_pk: str) -> Optional[Any]:
        """Fetch a row by its surrogate PK (``id`` column)."""
        ...

    @abstractmethod
    def list_regulatory_rules(
        self, organisation_id: str, limit: int = 20, offset: int = 0
    ) -> tuple[list[Any], int]:
        ...

    @abstractmethod
    def list_rule_versions(
        self, rule_id: str, organisation_id: str
    ) -> list[Any]:
        """Return all version rows for the given logical ``rule_id``."""
        ...

    # ------------------------------------------------------------------
    # RuleEvidence
    # ------------------------------------------------------------------

    @abstractmethod
    def create_rule_evidence(
        self, organisation_id: str, data: dict[str, Any]
    ) -> Any:
        ...

    @abstractmethod
    def get_rule_evidence(self, evidence_id: str) -> Optional[Any]:
        ...

    @abstractmethod
    def list_rule_evidence(
        self, rule_id: str, organisation_id: str, limit: int = 20, offset: int = 0
    ) -> tuple[list[Any], int]:
        ...

    # ------------------------------------------------------------------
    # RegulatoryChange
    # ------------------------------------------------------------------

    @abstractmethod
    def create_regulatory_change(
        self, organisation_id: str, data: dict[str, Any]
    ) -> Any:
        ...

    @abstractmethod
    def get_regulatory_change(self, change_id: str) -> Optional[Any]:
        ...

    @abstractmethod
    def list_regulatory_changes(
        self, organisation_id: str, limit: int = 20, offset: int = 0
    ) -> tuple[list[Any], int]:
        ...

    # ------------------------------------------------------------------
    # OrganizationProfile
    # ------------------------------------------------------------------

    @abstractmethod
    def create_organization_profile(
        self, organisation_id: str, data: dict[str, Any]
    ) -> Any:
        ...

    @abstractmethod
    def get_organization_profile(self, profile_id: str) -> Optional[Any]:
        ...

    # ------------------------------------------------------------------
    # BusinessRecord
    # ------------------------------------------------------------------

    @abstractmethod
    def create_business_record(
        self, organisation_id: str, data: dict[str, Any]
    ) -> Any:
        ...

    @abstractmethod
    def get_business_record(self, record_id: str) -> Optional[Any]:
        ...

    @abstractmethod
    def list_business_records(
        self, organisation_id: str, limit: int = 20, offset: int = 0
    ) -> tuple[list[Any], int]:
        ...

    # ------------------------------------------------------------------
    # RepositoryScan
    # ------------------------------------------------------------------

    @abstractmethod
    def create_repository_scan(
        self, organisation_id: str, data: dict[str, Any]
    ) -> Any:
        ...

    @abstractmethod
    def get_repository_scan(self, scan_id: str) -> Optional[Any]:
        ...

    @abstractmethod
    def update_repository_scan(self, scan_id: str, data: dict[str, Any]) -> Optional[Any]:
        ...

    @abstractmethod
    def list_repository_scans(
        self, organisation_id: str, limit: int = 20, offset: int = 0
    ) -> tuple[list[Any], int]:
        ...

    # ------------------------------------------------------------------
    # RepositoryFinding
    # ------------------------------------------------------------------

    @abstractmethod
    def create_repository_finding(
        self, organisation_id: str, scan_id: str, data: dict[str, Any]
    ) -> Any:
        ...

    @abstractmethod
    def get_repository_finding(self, finding_id: str) -> Optional[Any]:
        ...

    @abstractmethod
    def update_repository_finding(
        self, finding_id: str, data: dict[str, Any]
    ) -> Optional[Any]:
        ...

    @abstractmethod
    def list_repository_findings(
        self, organisation_id: str, limit: int = 20, offset: int = 0
    ) -> tuple[list[Any], int]:
        ...

    # ------------------------------------------------------------------
    # FindingEvidence
    # ------------------------------------------------------------------

    @abstractmethod
    def create_finding_evidence(
        self, organisation_id: str, finding_id: str, data: dict[str, Any]
    ) -> Any:
        ...

    @abstractmethod
    def get_finding_evidence(self, evidence_id: str) -> Optional[Any]:
        ...

    @abstractmethod
    def list_finding_evidence(
        self, finding_id: str, organisation_id: str, limit: int = 20, offset: int = 0
    ) -> tuple[list[Any], int]:
        ...

    # ------------------------------------------------------------------
    # LangSmithRun
    # ------------------------------------------------------------------

    @abstractmethod
    def create_langsmith_run(
        self, organisation_id: str, data: dict[str, Any]
    ) -> Any:
        ...

    @abstractmethod
    def get_langsmith_run(self, run_id: str) -> Optional[Any]:
        ...

    # ------------------------------------------------------------------
    # RemediationProposal
    # ------------------------------------------------------------------

    @abstractmethod
    def create_remediation_proposal(
        self, organisation_id: str, finding_id: str, data: dict[str, Any]
    ) -> Any:
        ...

    @abstractmethod
    def get_remediation_proposal(self, proposal_id: str) -> Optional[Any]:
        ...

    @abstractmethod
    def list_remediation_proposals(
        self, organisation_id: str, limit: int = 20, offset: int = 0
    ) -> tuple[list[Any], int]:
        ...

    # ------------------------------------------------------------------
    # ReviewDecision
    # ------------------------------------------------------------------

    @abstractmethod
    def create_review_decision(
        self, organisation_id: str, finding_id: str, data: dict[str, Any]
    ) -> Any:
        ...

    @abstractmethod
    def get_review_decision(self, decision_id: str) -> Optional[Any]:
        ...

    @abstractmethod
    def list_review_decisions(
        self, finding_id: str, organisation_id: str, limit: int = 20, offset: int = 0
    ) -> tuple[list[Any], int]:
        ...

    # ------------------------------------------------------------------
    # ImpactAssessment
    # ------------------------------------------------------------------

    @abstractmethod
    def create_impact_assessment(
        self, organisation_id: str, data: dict[str, Any]
    ) -> Any:
        ...

    @abstractmethod
    def get_impact_assessment(self, assessment_id: str) -> Optional[Any]:
        ...

    @abstractmethod
    def list_impact_assessments(
        self, organisation_id: str, limit: int = 20, offset: int = 0
    ) -> tuple[list[Any], int]:
        ...
