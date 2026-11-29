"""Report endpoint: assembles a scan or assessment into one audit-ready report."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException

from app.api.serializers import repo_finding_to_schema
from app.core.auth import get_current_org
from app.repository.factory import get_repository
from app.repository.repository import Repository
from app.schemas.reports import Report

router = APIRouter(prefix="/reports", tags=["reports"])


@router.get("/{report_id}", response_model=Report)
def get_report(
    report_id: str,
    organisation_id: str = Depends(get_current_org),
    repository: Repository = Depends(get_repository),
) -> Report:
    scan = repository.get_repository_scan(report_id)
    if scan is not None and scan.organisation_id == organisation_id:
        rows, _ = repository.list_repository_findings(
            organisation_id, limit=1000, offset=0
        )
        findings = []
        for row in rows:
            if row.scan_id != scan.scan_id:
                continue
            evidence, _ = repository.list_finding_evidence(
                row.finding_id, organisation_id, limit=50, offset=0
            )
            findings.append(
                repo_finding_to_schema(row, evidence).model_dump(mode="json")
            )
        return Report(
            report_id=report_id,
            organisation_id=organisation_id,
            title=f"Repository scan report — {scan.repository_url}",
            content={
                "repository_url": scan.repository_url,
                "commit_hash": scan.commit_hash,
                "scan_time": scan.scan_time.isoformat() if scan.scan_time else None,
                "selected_profile": scan.selected_profile,
                "scanner_versions": scan.scanner_versions,
                "status": scan.status,
                "findings": findings,
            },
            created_at=scan.created_at,
        )

    assessment = repository.get_impact_assessment(report_id)
    if assessment is not None and assessment.organisation_id == organisation_id:
        return Report(
            report_id=report_id,
            organisation_id=organisation_id,
            title="Regulatory impact assessment",
            content={
                "regulatory_change_id": assessment.regulatory_change_id,
                "record_scope": assessment.record_scope,
                "status": assessment.status,
                "findings": assessment.findings,
            },
            created_at=assessment.created_at,
        )

    raise HTTPException(status_code=404, detail="report not found")
