"""Impact analysis: map a validated regulatory change onto an organisation's
products / shipments and produce evidence-backed findings.

``assess_impact`` takes the organisation, a regulatory change id, an optional
list of shipment ids (empty = all records), and the repository. It runs the
deterministic rules engine over the organisation's active rules and business
records, and emits :class:`~app.schemas.findings.Finding` objects, each with:

- the matched record (applicability),
- ``rule_id`` + ``rule_version`` carried in the summary / rationale,
- evidence (source clause references pulled from ``RuleEvidence``),
- a deterministic confidence value (0.8 with clause evidence, 0.6 without),
- ``requires_human_review=True``.

The resulting assessment is persisted through the repository and returned.
"""

from __future__ import annotations

import uuid
from datetime import date
from typing import Any, Optional

from app.compliance.rules_engine import matched_rules
from app.repository.repository import Repository
from app.schemas.findings import (
    Finding,
    FindingApplicability,
    FindingEvidenceItem,
)
from app.schemas.impact import ImpactAssessment
from app.schemas.common import FindingStatus, Severity


def _uuid() -> str:
    return str(uuid.uuid4())


def _rule_title(rules_by_key: dict[tuple[str, str], Any], match) -> str:
    rule = rules_by_key.get((match.rule_id, match.rule_version))
    if rule is None:
        return match.rule_id
    return getattr(rule, "title", None) or match.rule_id


def assess_impact(
    organisation_id: str,
    regulatory_change_id: str,
    shipment_ids: Optional[list[str]],
    repository: Repository,
    as_of: Optional[date] = None,
) -> ImpactAssessment:
    """Produce (and persist) an impact assessment for a regulatory change."""
    change = repository.get_regulatory_change(regulatory_change_id)
    if change is None:
        raise ValueError(f"regulatory change {regulatory_change_id!r} not found")

    organisation = repository.get_organisation(organisation_id)
    profile = {
        "jurisdiction": getattr(organisation, "jurisdiction", None)
        if organisation
        else getattr(change, "jurisdiction", None),
        "policy_profile": getattr(organisation, "policy_profile", None)
        if organisation
        else "default",
    }

    rules, _total = repository.list_regulatory_rules(
        organisation_id, limit=1000, offset=0
    )
    rules_by_key = {
        (r.rule_id, (getattr(r, "version_label", None) or "v1")): r for r in rules
    }
    records, _rtotal = repository.list_business_records(
        organisation_id, limit=1000, offset=0
    )
    if shipment_ids:
        wanted = set(shipment_ids)
        records = [r for r in records if r.shipment_id in wanted]

    matches = matched_rules(rules, records, profile, as_of=as_of)

    findings: list[Finding] = []
    for match in matches:
        rule_title = _rule_title(rules_by_key, match)
        evidence_rows, _etotal = repository.list_rule_evidence(
            match.rule_id, organisation_id, limit=10, offset=0
        )
        evidence = [
            FindingEvidenceItem(
                source_url=None,
                document_version=getattr(row, "document_version", None),
                page=getattr(row, "page", None),
                clause_reference=getattr(row, "clause_reference", None),
            )
            for row in evidence_rows
        ]
        confidence = 0.8 if evidence else 0.6
        findings.append(
            Finding(
                finding_id=_uuid(),
                status=FindingStatus.candidate,
                severity=Severity.medium,
                confidence=confidence,
                summary=(
                    f"Regulatory change '{change.title}' triggers rule "
                    f"'{rule_title}' (rule {match.rule_id} version "
                    f"{match.rule_version}) for record {match.record_id}."
                ),
                applicability=FindingApplicability(
                    matched_product=match.record_id,
                    reason=match.reason,
                ),
                evidence=evidence,
                recommended_action=(
                    f"Review record {match.record_id} against rule "
                    f"{match.rule_id} version {match.rule_version} and "
                    f"update documentation before the effective date."
                ),
                requires_human_review=True,
            )
        )

    affected_records = sorted({m.record_id for m in matches})
    stored = repository.create_impact_assessment(
        organisation_id,
        {
            "regulatory_change_id": regulatory_change_id,
            "record_scope": {"shipment_ids": list(shipment_ids or [])},
            "status": "completed",
            "findings": [f.model_dump(mode="json") for f in findings],
        },
    )

    return ImpactAssessment(
        assessment_id=stored.assessment_id,
        organisation_id=organisation_id,
        regulatory_change_id=regulatory_change_id,
        status="completed",
        affected_records=affected_records,
        findings=findings,
    )
