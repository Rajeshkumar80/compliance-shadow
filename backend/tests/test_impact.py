"""Tests for impact analysis (findings with evidence + rule version)."""

import pytest

from app.compliance.impact_analysis import assess_impact


ORG = "ORG-I"


def _setup(repo):
    repo.create_organisation(
        {
            "organisation_id": ORG,
            "name": "Impact Co",
            "jurisdiction": "IN",
            "policy_profile": "export",
        }
    )
    rule = repo.create_regulatory_rule(
        ORG,
        {
            "rule_id": "RULE-IMPACT",
            "version_label": "v1",
            "title": "Retain export documents for three years",
            "obligation": "Export documents shall be retained for three years.",
            "effective_date": "2024-01-01",
            "jurisdiction": "IN",
            "status": "active",
        },
    )
    repo.create_rule_evidence(
        ORG,
        {
            "rule_id": "RULE-IMPACT",
            "document_version": "v1",
            "page": 7,
            "clause_reference": "5.1",
            "supporting_excerpt": "Export documents shall be retained for three years.",
        },
    )
    for shipment, value in (("SHIP001", 150000), ("SHIP002", 40000)):
        repo.create_business_record(
            ORG,
            {
                "record_type": "shipment",
                "shipment_id": shipment,
                "record_metadata": {"shipment_value": value},
            },
        )
    change = repo.create_regulatory_change(
        ORG,
        {
            "title": "New export documentation retention requirement",
            "description": "Retention period clarified from two to three years.",
            "status": "validated",
        },
    )
    return rule, change


def test_assess_impact_produces_findings_with_evidence(repo):
    _rule, change = _setup(repo)
    result = assess_impact(ORG, change.change_id, [], repo)

    assert result.status == "completed"
    assert result.findings
    for finding in result.findings:
        assert finding.finding_id
        assert finding.confidence in (0.6, 0.8)
        assert finding.requires_human_review is True
        assert finding.applicability.reason
        assert finding.applicability.matched_product
        assert "RULE-IMPACT" in finding.summary
        assert "version v1" in finding.summary
        assert finding.evidence, "findings must carry evidence"
        assert finding.evidence[0].clause_reference == "5.1"
        assert finding.evidence[0].page == 7

    # Findings with clause evidence get the higher deterministic confidence.
    assert all(f.confidence == 0.8 for f in result.findings)


def test_assess_impact_persists_assessment(repo):
    _rule, change = _setup(repo)
    result = assess_impact(ORG, change.change_id, [], repo)

    stored = repo.get_impact_assessment(result.assessment_id)
    assert stored is not None
    assert stored.status == "completed"
    assert stored.findings  # serialized findings list
    listed, total = repo.list_impact_assessments(ORG)
    assert total >= 1


def test_assess_impact_scopes_to_requested_shipments(repo):
    _rule, change = _setup(repo)
    result = assess_impact(ORG, change.change_id, ["SHIP001"], repo)
    assert result.findings
    assert {f.applicability.matched_product for f in result.findings} <= {"SHIP001"}
    # stored scope reflects the request
    stored = repo.get_impact_assessment(result.assessment_id)
    assert stored.record_scope == {"shipment_ids": ["SHIP001"]}


def test_assess_impact_unknown_change_raises(repo):
    with pytest.raises(ValueError):
        assess_impact(ORG, "missing-change", [], repo)
