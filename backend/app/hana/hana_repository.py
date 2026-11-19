"""HanaRepository — deferred SAP HANA Cloud stub.

Every method raises ``NotImplementedError`` with a clear TODO marking where the
real ``hdbclient`` / ``hana-ml`` call should go. This class is never selected
while ``DATA_BACKEND=local`` (the default). Set ``DATA_BACKEND=hana`` and add
the HANA credentials to ``.env`` to activate it in a future phase.

Usage:
    # In factory.py when DATA_BACKEND == "hana":
    # from app.hana.hana_repository import HanaRepository
    # return HanaRepository(hdbcli_connection)
"""

from typing import Any, Optional

from app.hana.repository import Repository


class HanaRepository(Repository):
    """SAP HANA Cloud data-access implementation — DEFERRED.

    All methods raise ``NotImplementedError``. Replace each ``raise`` with a
    real ``hdbclient``/``hana-ml`` call when HANA Cloud is available.

    TODO: instantiate with an ``hdbcli.dbapi`` connection and pass it to each
    method, or use the ``hana-ml`` DataFrame API.
    """

    def __init__(self, connection: Any = None) -> None:
        # TODO: store the hdbcli dbapi connection here.
        self._connection = connection

    # ------------------------------------------------------------------
    # Organisation
    # ------------------------------------------------------------------

    def create_organisation(self, data: dict[str, Any]) -> Any:
        """TODO: INSERT INTO ORGANISATION ... (hdbclient call goes here)."""
        raise NotImplementedError("HANA backend deferred — hdbclient call goes here")

    def get_organisation(self, organisation_id: str) -> Optional[Any]:
        """TODO: SELECT * FROM ORGANISATION WHERE organisation_id = ?"""
        raise NotImplementedError("HANA backend deferred — hdbclient call goes here")

    def list_organisations(
        self, limit: int = 20, offset: int = 0
    ) -> tuple[list[Any], int]:
        """TODO: SELECT ... FROM ORGANISATION LIMIT ? OFFSET ?"""
        raise NotImplementedError("HANA backend deferred — hdbclient call goes here")

    # ------------------------------------------------------------------
    # SourceDocument
    # ------------------------------------------------------------------

    def create_source_document(
        self, organisation_id: str, data: dict[str, Any]
    ) -> Any:
        """TODO: INSERT INTO SOURCE_DOCUMENTS ... (hdbclient call goes here)."""
        raise NotImplementedError("HANA backend deferred — hdbclient call goes here")

    def get_source_document(self, source_id: str) -> Optional[Any]:
        """TODO: SELECT * FROM SOURCE_DOCUMENTS WHERE source_id = ?"""
        raise NotImplementedError("HANA backend deferred — hdbclient call goes here")

    def list_source_documents(
        self, organisation_id: str, limit: int = 20, offset: int = 0
    ) -> tuple[list[Any], int]:
        """TODO: SELECT ... FROM SOURCE_DOCUMENTS WHERE organisation_id = ?"""
        raise NotImplementedError("HANA backend deferred — hdbclient call goes here")

    # ------------------------------------------------------------------
    # DocumentVersion
    # ------------------------------------------------------------------

    def create_document_version(
        self, organisation_id: str, document_id: str, data: dict[str, Any]
    ) -> Any:
        raise NotImplementedError("HANA backend deferred — hdbclient call goes here")

    def get_document_version(self, version_id: str) -> Optional[Any]:
        raise NotImplementedError("HANA backend deferred — hdbclient call goes here")

    def list_document_versions(
        self,
        document_id: str,
        organisation_id: str,
        limit: int = 20,
        offset: int = 0,
    ) -> tuple[list[Any], int]:
        raise NotImplementedError("HANA backend deferred — hdbclient call goes here")

    # ------------------------------------------------------------------
    # RegulatoryRule (versioned)
    # ------------------------------------------------------------------

    def create_regulatory_rule(
        self, organisation_id: str, data: dict[str, Any]
    ) -> Any:
        """TODO: INSERT new version row into REGULATORY_RULES (hdbclient call goes here).
        Never UPDATE existing rows; always INSERT to preserve version history."""
        raise NotImplementedError("HANA backend deferred — hdbclient call goes here")

    def get_regulatory_rule(self, row_pk: str) -> Optional[Any]:
        raise NotImplementedError("HANA backend deferred — hdbclient call goes here")

    def list_regulatory_rules(
        self, organisation_id: str, limit: int = 20, offset: int = 0
    ) -> tuple[list[Any], int]:
        raise NotImplementedError("HANA backend deferred — hdbclient call goes here")

    def list_rule_versions(
        self, rule_id: str, organisation_id: str
    ) -> list[Any]:
        """TODO: SELECT * FROM REGULATORY_RULES WHERE rule_id = ? AND organisation_id = ?"""
        raise NotImplementedError("HANA backend deferred — hdbclient call goes here")

    # ------------------------------------------------------------------
    # RuleEvidence
    # ------------------------------------------------------------------

    def create_rule_evidence(
        self, organisation_id: str, data: dict[str, Any]
    ) -> Any:
        raise NotImplementedError("HANA backend deferred — hdbclient call goes here")

    def get_rule_evidence(self, evidence_id: str) -> Optional[Any]:
        raise NotImplementedError("HANA backend deferred — hdbclient call goes here")

    def list_rule_evidence(
        self, rule_id: str, organisation_id: str, limit: int = 20, offset: int = 0
    ) -> tuple[list[Any], int]:
        raise NotImplementedError("HANA backend deferred — hdbclient call goes here")

    # ------------------------------------------------------------------
    # RegulatoryChange
    # ------------------------------------------------------------------

    def create_regulatory_change(
        self, organisation_id: str, data: dict[str, Any]
    ) -> Any:
        raise NotImplementedError("HANA backend deferred — hdbclient call goes here")

    def get_regulatory_change(self, change_id: str) -> Optional[Any]:
        raise NotImplementedError("HANA backend deferred — hdbclient call goes here")

    def list_regulatory_changes(
        self, organisation_id: str, limit: int = 20, offset: int = 0
    ) -> tuple[list[Any], int]:
        raise NotImplementedError("HANA backend deferred — hdbclient call goes here")

    # ------------------------------------------------------------------
    # OrganizationProfile
    # ------------------------------------------------------------------

    def create_organization_profile(
        self, organisation_id: str, data: dict[str, Any]
    ) -> Any:
        raise NotImplementedError("HANA backend deferred — hdbclient call goes here")

    def get_organization_profile(self, profile_id: str) -> Optional[Any]:
        raise NotImplementedError("HANA backend deferred — hdbclient call goes here")

    # ------------------------------------------------------------------
    # BusinessRecord
    # ------------------------------------------------------------------

    def create_business_record(
        self, organisation_id: str, data: dict[str, Any]
    ) -> Any:
        raise NotImplementedError("HANA backend deferred — hdbclient call goes here")

    def get_business_record(self, record_id: str) -> Optional[Any]:
        raise NotImplementedError("HANA backend deferred — hdbclient call goes here")

    def list_business_records(
        self, organisation_id: str, limit: int = 20, offset: int = 0
    ) -> tuple[list[Any], int]:
        raise NotImplementedError("HANA backend deferred — hdbclient call goes here")

    # ------------------------------------------------------------------
    # RepositoryScan
    # ------------------------------------------------------------------

    def create_repository_scan(
        self, organisation_id: str, data: dict[str, Any]
    ) -> Any:
        raise NotImplementedError("HANA backend deferred — hdbclient call goes here")

    def get_repository_scan(self, scan_id: str) -> Optional[Any]:
        raise NotImplementedError("HANA backend deferred — hdbclient call goes here")

    def update_repository_scan(
        self, scan_id: str, data: dict[str, Any]
    ) -> Optional[Any]:
        raise NotImplementedError("HANA backend deferred — hdbclient call goes here")

    def list_repository_scans(
        self, organisation_id: str, limit: int = 20, offset: int = 0
    ) -> tuple[list[Any], int]:
        raise NotImplementedError("HANA backend deferred — hdbclient call goes here")

    # ------------------------------------------------------------------
    # RepositoryFinding
    # ------------------------------------------------------------------

    def create_repository_finding(
        self, organisation_id: str, scan_id: str, data: dict[str, Any]
    ) -> Any:
        raise NotImplementedError("HANA backend deferred — hdbclient call goes here")

    def get_repository_finding(self, finding_id: str) -> Optional[Any]:
        raise NotImplementedError("HANA backend deferred — hdbclient call goes here")

    def update_repository_finding(
        self, finding_id: str, data: dict[str, Any]
    ) -> Optional[Any]:
        raise NotImplementedError("HANA backend deferred — hdbclient call goes here")

    def list_repository_findings(
        self, organisation_id: str, limit: int = 20, offset: int = 0
    ) -> tuple[list[Any], int]:
        raise NotImplementedError("HANA backend deferred — hdbclient call goes here")

    # ------------------------------------------------------------------
    # FindingEvidence
    # ------------------------------------------------------------------

    def create_finding_evidence(
        self, organisation_id: str, finding_id: str, data: dict[str, Any]
    ) -> Any:
        raise NotImplementedError("HANA backend deferred — hdbclient call goes here")

    def get_finding_evidence(self, evidence_id: str) -> Optional[Any]:
        raise NotImplementedError("HANA backend deferred — hdbclient call goes here")

    def list_finding_evidence(
        self, finding_id: str, organisation_id: str, limit: int = 20, offset: int = 0
    ) -> tuple[list[Any], int]:
        raise NotImplementedError("HANA backend deferred — hdbclient call goes here")

    # ------------------------------------------------------------------
    # LangSmithRun
    # ------------------------------------------------------------------

    def create_langsmith_run(
        self, organisation_id: str, data: dict[str, Any]
    ) -> Any:
        raise NotImplementedError("HANA backend deferred — hdbclient call goes here")

    def get_langsmith_run(self, run_id: str) -> Optional[Any]:
        raise NotImplementedError("HANA backend deferred — hdbclient call goes here")

    # ------------------------------------------------------------------
    # RemediationProposal
    # ------------------------------------------------------------------

    def create_remediation_proposal(
        self, organisation_id: str, finding_id: str, data: dict[str, Any]
    ) -> Any:
        raise NotImplementedError("HANA backend deferred — hdbclient call goes here")

    def get_remediation_proposal(self, proposal_id: str) -> Optional[Any]:
        raise NotImplementedError("HANA backend deferred — hdbclient call goes here")

    def list_remediation_proposals(
        self, organisation_id: str, limit: int = 20, offset: int = 0
    ) -> tuple[list[Any], int]:
        raise NotImplementedError("HANA backend deferred — hdbclient call goes here")

    # ------------------------------------------------------------------
    # ReviewDecision
    # ------------------------------------------------------------------

    def create_review_decision(
        self, organisation_id: str, finding_id: str, data: dict[str, Any]
    ) -> Any:
        raise NotImplementedError("HANA backend deferred — hdbclient call goes here")

    def get_review_decision(self, decision_id: str) -> Optional[Any]:
        raise NotImplementedError("HANA backend deferred — hdbclient call goes here")

    def list_review_decisions(
        self, finding_id: str, organisation_id: str, limit: int = 20, offset: int = 0
    ) -> tuple[list[Any], int]:
        raise NotImplementedError("HANA backend deferred — hdbclient call goes here")

    # ------------------------------------------------------------------
    # ImpactAssessment
    # ------------------------------------------------------------------

    def create_impact_assessment(
        self, organisation_id: str, data: dict[str, Any]
    ) -> Any:
        raise NotImplementedError("HANA backend deferred — hdbclient call goes here")

    def get_impact_assessment(self, assessment_id: str) -> Optional[Any]:
        raise NotImplementedError("HANA backend deferred — hdbclient call goes here")

    def list_impact_assessments(
        self, organisation_id: str, limit: int = 20, offset: int = 0
    ) -> tuple[list[Any], int]:
        raise NotImplementedError("HANA backend deferred — hdbclient call goes here")
