"""LocalRepository — SQLAlchemy / SQLite implementation of Repository.

Implements every method defined in the abstract base, targeting the local SQLite
database via ``SessionLocal`` from ``app.db.local_store``.
"""

import uuid
from typing import Any, Optional

from sqlalchemy.orm import Session

from app.db.models import (
    BusinessRecord,
    DocumentVersion,
    FindingEvidence,
    ImpactAssessment,
    LangSmithRun,
    Organisation,
    OrganizationProfile,
    RegulatoryChange,
    RegulatoryRule,
    RemediationProposal,
    RepositoryFinding,
    RepositoryScan,
    ReviewDecision,
    RuleEvidence,
    SourceDocument,
)
from app.repository.repository import Repository


def _uuid() -> str:
    return str(uuid.uuid4())


class LocalRepository(Repository):
    """Data-access implementation backed by SQLAlchemy / SQLite."""

    def __init__(self, session: Session) -> None:
        self._session = session

    # ------------------------------------------------------------------
    # Organisation
    # ------------------------------------------------------------------

    def create_organisation(self, data: dict[str, Any]) -> Organisation:
        org = Organisation(
            organisation_id=data.get("organisation_id") or _uuid(), **{
                k: v for k, v in data.items() if k != "organisation_id"
            }
        )
        self._session.add(org)
        self._session.commit()
        self._session.refresh(org)
        return org

    def get_organisation(self, organisation_id: str) -> Optional[Organisation]:
        return self._session.get(Organisation, organisation_id)

    def list_organisations(
        self, limit: int = 20, offset: int = 0
    ) -> tuple[list[Organisation], int]:
        total = self._session.query(Organisation).count()
        items = (
            self._session.query(Organisation)
            .offset(offset)
            .limit(limit)
            .all()
        )
        return items, total

    # ------------------------------------------------------------------
    # SourceDocument
    # ------------------------------------------------------------------

    def create_source_document(
        self, organisation_id: str, data: dict[str, Any]
    ) -> SourceDocument:
        doc = SourceDocument(
            source_id=data.get("source_id") or _uuid(),
            organisation_id=organisation_id,
            **{k: v for k, v in data.items() if k not in ("source_id", "organisation_id")},
        )
        self._session.add(doc)
        self._session.commit()
        self._session.refresh(doc)
        return doc

    def get_source_document(self, source_id: str) -> Optional[SourceDocument]:
        return self._session.get(SourceDocument, source_id)

    def list_source_documents(
        self, organisation_id: str, limit: int = 20, offset: int = 0
    ) -> tuple[list[SourceDocument], int]:
        q = self._session.query(SourceDocument).filter(
            SourceDocument.organisation_id == organisation_id
        )
        total = q.count()
        items = q.offset(offset).limit(limit).all()
        return items, total

    # ------------------------------------------------------------------
    # DocumentVersion
    # ------------------------------------------------------------------

    def create_document_version(
        self, organisation_id: str, document_id: str, data: dict[str, Any]
    ) -> DocumentVersion:
        v = DocumentVersion(
            version_id=data.get("version_id") or _uuid(),
            document_id=document_id,
            organisation_id=organisation_id,
            **{
                k: v for k, v in data.items()
                if k not in ("version_id", "document_id", "organisation_id")
            },
        )
        self._session.add(v)
        self._session.commit()
        self._session.refresh(v)
        return v

    def get_document_version(self, version_id: str) -> Optional[DocumentVersion]:
        return self._session.get(DocumentVersion, version_id)

    def list_document_versions(
        self,
        document_id: str,
        organisation_id: str,
        limit: int = 20,
        offset: int = 0,
    ) -> tuple[list[DocumentVersion], int]:
        q = self._session.query(DocumentVersion).filter(
            DocumentVersion.document_id == document_id,
            DocumentVersion.organisation_id == organisation_id,
        )
        total = q.count()
        return q.offset(offset).limit(limit).all(), total

    # ------------------------------------------------------------------
    # RegulatoryRule (versioned)
    # ------------------------------------------------------------------

    def create_regulatory_rule(
        self, organisation_id: str, data: dict[str, Any]
    ) -> RegulatoryRule:
        """Insert a new version row. Each call always creates a new ``id``."""
        row = RegulatoryRule(
            id=_uuid(),
            rule_id=data.get("rule_id") or _uuid(),
            organisation_id=organisation_id,
            **{
                k: v for k, v in data.items()
                if k not in ("id", "rule_id", "organisation_id")
            },
        )
        self._session.add(row)
        self._session.commit()
        self._session.refresh(row)
        return row

    def get_regulatory_rule(self, row_pk: str) -> Optional[RegulatoryRule]:
        return self._session.get(RegulatoryRule, row_pk)

    def list_regulatory_rules(
        self, organisation_id: str, limit: int = 20, offset: int = 0
    ) -> tuple[list[RegulatoryRule], int]:
        q = self._session.query(RegulatoryRule).filter(
            RegulatoryRule.organisation_id == organisation_id
        )
        total = q.count()
        return q.offset(offset).limit(limit).all(), total

    def list_rule_versions(
        self, rule_id: str, organisation_id: str
    ) -> list[RegulatoryRule]:
        return (
            self._session.query(RegulatoryRule)
            .filter(
                RegulatoryRule.rule_id == rule_id,
                RegulatoryRule.organisation_id == organisation_id,
            )
            .all()
        )

    # ------------------------------------------------------------------
    # RuleEvidence
    # ------------------------------------------------------------------

    def create_rule_evidence(
        self, organisation_id: str, data: dict[str, Any]
    ) -> RuleEvidence:
        ev = RuleEvidence(
            evidence_id=data.get("evidence_id") or _uuid(),
            organisation_id=organisation_id,
            **{k: v for k, v in data.items() if k not in ("evidence_id", "organisation_id")},
        )
        self._session.add(ev)
        self._session.commit()
        self._session.refresh(ev)
        return ev

    def get_rule_evidence(self, evidence_id: str) -> Optional[RuleEvidence]:
        return self._session.get(RuleEvidence, evidence_id)

    def list_rule_evidence(
        self, rule_id: str, organisation_id: str, limit: int = 20, offset: int = 0
    ) -> tuple[list[RuleEvidence], int]:
        q = self._session.query(RuleEvidence).filter(
            RuleEvidence.rule_id == rule_id,
            RuleEvidence.organisation_id == organisation_id,
        )
        total = q.count()
        return q.offset(offset).limit(limit).all(), total

    # ------------------------------------------------------------------
    # RegulatoryChange
    # ------------------------------------------------------------------

    def create_regulatory_change(
        self, organisation_id: str, data: dict[str, Any]
    ) -> RegulatoryChange:
        c = RegulatoryChange(
            change_id=data.get("change_id") or _uuid(),
            organisation_id=organisation_id,
            **{k: v for k, v in data.items() if k not in ("change_id", "organisation_id")},
        )
        self._session.add(c)
        self._session.commit()
        self._session.refresh(c)
        return c

    def get_regulatory_change(self, change_id: str) -> Optional[RegulatoryChange]:
        return self._session.get(RegulatoryChange, change_id)

    def list_regulatory_changes(
        self, organisation_id: str, limit: int = 20, offset: int = 0
    ) -> tuple[list[RegulatoryChange], int]:
        q = self._session.query(RegulatoryChange).filter(
            RegulatoryChange.organisation_id == organisation_id
        )
        total = q.count()
        return q.offset(offset).limit(limit).all(), total

    # ------------------------------------------------------------------
    # OrganizationProfile
    # ------------------------------------------------------------------

    def create_organization_profile(
        self, organisation_id: str, data: dict[str, Any]
    ) -> OrganizationProfile:
        p = OrganizationProfile(
            profile_id=data.get("profile_id") or _uuid(),
            organisation_id=organisation_id,
            **{k: v for k, v in data.items() if k not in ("profile_id", "organisation_id")},
        )
        self._session.add(p)
        self._session.commit()
        self._session.refresh(p)
        return p

    def get_organization_profile(self, profile_id: str) -> Optional[OrganizationProfile]:
        return self._session.get(OrganizationProfile, profile_id)

    # ------------------------------------------------------------------
    # BusinessRecord
    # ------------------------------------------------------------------

    def create_business_record(
        self, organisation_id: str, data: dict[str, Any]
    ) -> BusinessRecord:
        r = BusinessRecord(
            record_id=data.get("record_id") or _uuid(),
            organisation_id=organisation_id,
            **{k: v for k, v in data.items() if k not in ("record_id", "organisation_id")},
        )
        self._session.add(r)
        self._session.commit()
        self._session.refresh(r)
        return r

    def get_business_record(self, record_id: str) -> Optional[BusinessRecord]:
        return self._session.get(BusinessRecord, record_id)

    def list_business_records(
        self, organisation_id: str, limit: int = 20, offset: int = 0
    ) -> tuple[list[BusinessRecord], int]:
        q = self._session.query(BusinessRecord).filter(
            BusinessRecord.organisation_id == organisation_id
        )
        total = q.count()
        return q.offset(offset).limit(limit).all(), total

    # ------------------------------------------------------------------
    # RepositoryScan
    # ------------------------------------------------------------------

    def create_repository_scan(
        self, organisation_id: str, data: dict[str, Any]
    ) -> RepositoryScan:
        s = RepositoryScan(
            scan_id=data.get("scan_id") or _uuid(),
            organisation_id=organisation_id,
            **{k: v for k, v in data.items() if k not in ("scan_id", "organisation_id")},
        )
        self._session.add(s)
        self._session.commit()
        self._session.refresh(s)
        return s

    def get_repository_scan(self, scan_id: str) -> Optional[RepositoryScan]:
        return self._session.get(RepositoryScan, scan_id)

    def update_repository_scan(
        self, scan_id: str, data: dict[str, Any]
    ) -> Optional[RepositoryScan]:
        row = self._session.get(RepositoryScan, scan_id)
        if row is None:
            return None
        for key, value in data.items():
            setattr(row, key, value)
        self._session.commit()
        self._session.refresh(row)
        return row

    def list_repository_scans(
        self, organisation_id: str, limit: int = 20, offset: int = 0
    ) -> tuple[list[RepositoryScan], int]:
        q = self._session.query(RepositoryScan).filter(
            RepositoryScan.organisation_id == organisation_id
        )
        total = q.count()
        return q.offset(offset).limit(limit).all(), total

    # ------------------------------------------------------------------
    # RepositoryFinding
    # ------------------------------------------------------------------

    def create_repository_finding(
        self, organisation_id: str, scan_id: str, data: dict[str, Any]
    ) -> RepositoryFinding:
        f = RepositoryFinding(
            finding_id=data.get("finding_id") or _uuid(),
            scan_id=scan_id,
            organisation_id=organisation_id,
            **{
                k: v for k, v in data.items()
                if k not in ("finding_id", "scan_id", "organisation_id")
            },
        )
        self._session.add(f)
        self._session.commit()
        self._session.refresh(f)
        return f

    def get_repository_finding(self, finding_id: str) -> Optional[RepositoryFinding]:
        return self._session.get(RepositoryFinding, finding_id)

    def update_repository_finding(
        self, finding_id: str, data: dict[str, Any]
    ) -> Optional[RepositoryFinding]:
        row = self._session.get(RepositoryFinding, finding_id)
        if row is None:
            return None
        for key, value in data.items():
            setattr(row, key, value)
        self._session.commit()
        self._session.refresh(row)
        return row

    def list_repository_findings(
        self, organisation_id: str, limit: int = 20, offset: int = 0
    ) -> tuple[list[RepositoryFinding], int]:
        q = self._session.query(RepositoryFinding).filter(
            RepositoryFinding.organisation_id == organisation_id
        )
        total = q.count()
        return q.offset(offset).limit(limit).all(), total

    # ------------------------------------------------------------------
    # FindingEvidence
    # ------------------------------------------------------------------

    def create_finding_evidence(
        self, organisation_id: str, finding_id: str, data: dict[str, Any]
    ) -> FindingEvidence:
        ev = FindingEvidence(
            evidence_id=data.get("evidence_id") or _uuid(),
            finding_id=finding_id,
            organisation_id=organisation_id,
            **{
                k: v for k, v in data.items()
                if k not in ("evidence_id", "finding_id", "organisation_id")
            },
        )
        self._session.add(ev)
        self._session.commit()
        self._session.refresh(ev)
        return ev

    def get_finding_evidence(self, evidence_id: str) -> Optional[FindingEvidence]:
        return self._session.get(FindingEvidence, evidence_id)

    def list_finding_evidence(
        self, finding_id: str, organisation_id: str, limit: int = 20, offset: int = 0
    ) -> tuple[list[FindingEvidence], int]:
        q = self._session.query(FindingEvidence).filter(
            FindingEvidence.finding_id == finding_id,
            FindingEvidence.organisation_id == organisation_id,
        )
        total = q.count()
        return q.offset(offset).limit(limit).all(), total

    # ------------------------------------------------------------------
    # LangSmithRun
    # ------------------------------------------------------------------

    def create_langsmith_run(
        self, organisation_id: str, data: dict[str, Any]
    ) -> LangSmithRun:
        r = LangSmithRun(
            run_id=data.get("run_id") or _uuid(),
            organisation_id=organisation_id,
            **{k: v for k, v in data.items() if k not in ("run_id", "organisation_id")},
        )
        self._session.add(r)
        self._session.commit()
        self._session.refresh(r)
        return r

    def get_langsmith_run(self, run_id: str) -> Optional[LangSmithRun]:
        return self._session.get(LangSmithRun, run_id)

    # ------------------------------------------------------------------
    # RemediationProposal
    # ------------------------------------------------------------------

    def create_remediation_proposal(
        self, organisation_id: str, finding_id: str, data: dict[str, Any]
    ) -> RemediationProposal:
        p = RemediationProposal(
            proposal_id=data.get("proposal_id") or _uuid(),
            finding_id=finding_id,
            organisation_id=organisation_id,
            **{
                k: v for k, v in data.items()
                if k not in ("proposal_id", "finding_id", "organisation_id")
            },
        )
        self._session.add(p)
        self._session.commit()
        self._session.refresh(p)
        return p

    def get_remediation_proposal(self, proposal_id: str) -> Optional[RemediationProposal]:
        return self._session.get(RemediationProposal, proposal_id)

    def list_remediation_proposals(
        self, organisation_id: str, limit: int = 20, offset: int = 0
    ) -> tuple[list[RemediationProposal], int]:
        q = self._session.query(RemediationProposal).filter(
            RemediationProposal.organisation_id == organisation_id
        )
        total = q.count()
        return q.offset(offset).limit(limit).all(), total

    # ------------------------------------------------------------------
    # ReviewDecision
    # ------------------------------------------------------------------

    def create_review_decision(
        self, organisation_id: str, finding_id: str, data: dict[str, Any]
    ) -> ReviewDecision:
        d = ReviewDecision(
            decision_id=data.get("decision_id") or _uuid(),
            finding_id=finding_id,
            organisation_id=organisation_id,
            **{
                k: v for k, v in data.items()
                if k not in ("decision_id", "finding_id", "organisation_id")
            },
        )
        self._session.add(d)
        self._session.commit()
        self._session.refresh(d)
        return d

    def get_review_decision(self, decision_id: str) -> Optional[ReviewDecision]:
        return self._session.get(ReviewDecision, decision_id)

    def list_review_decisions(
        self, finding_id: str, organisation_id: str, limit: int = 20, offset: int = 0
    ) -> tuple[list[ReviewDecision], int]:
        q = self._session.query(ReviewDecision).filter(
            ReviewDecision.finding_id == finding_id,
            ReviewDecision.organisation_id == organisation_id,
        )
        total = q.count()
        return q.offset(offset).limit(limit).all(), total

    # ------------------------------------------------------------------
    # ImpactAssessment
    # ------------------------------------------------------------------

    def create_impact_assessment(
        self, organisation_id: str, data: dict[str, Any]
    ) -> ImpactAssessment:
        a = ImpactAssessment(
            assessment_id=data.get("assessment_id") or _uuid(),
            organisation_id=organisation_id,
            **{
                k: v for k, v in data.items()
                if k not in ("assessment_id", "organisation_id")
            },
        )
        self._session.add(a)
        self._session.commit()
        self._session.refresh(a)
        return a

    def get_impact_assessment(self, assessment_id: str) -> Optional[ImpactAssessment]:
        return self._session.get(ImpactAssessment, assessment_id)

    def list_impact_assessments(
        self, organisation_id: str, limit: int = 20, offset: int = 0
    ) -> tuple[list[ImpactAssessment], int]:
        q = self._session.query(ImpactAssessment).filter(
            ImpactAssessment.organisation_id == organisation_id
        )
        total = q.count()
        return q.offset(offset).limit(limit).all(), total
