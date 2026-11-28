"""Tests for the deterministic compliance rules engine."""

from datetime import date

from app.compliance.rules_engine import (
    evaluate_rule,
    evaluate_rules,
    matched_rules,
)

PROFILE = {"jurisdiction": "IN", "policy_profile": "export"}
AS_OF = date(2024, 6, 1)

RULE = {
    "rule_id": "RULE001",
    "version_label": "v2",
    "title": "Maintain valid export documentation",
    "obligation": "Exporters shall maintain valid export documentation.",
    "effective_date": "2024-04-01",
    "jurisdiction": "IN",
    "applicable_profiles": "export",
    "threshold_field": "shipment_value",
    "threshold_op": ">=",
    "threshold_value": 100000,
}

RECORD = {
    "record_id": "SHIP001",
    "record_type": "shipment",
    "record_metadata": {"shipment_value": 150000},
}


def test_rule_matches_record_meeting_all_checks():
    match = evaluate_rule(RULE, RECORD, PROFILE, as_of=AS_OF)
    assert match.matched is True
    assert match.rule_id == "RULE001"
    assert match.rule_version == "v2"
    assert match.record_id == "SHIP001"
    # reason is human-readable and mentions every check
    for check in ("effective_date", "jurisdiction", "policy_profile", "threshold"):
        assert f"[{check}]" in match.reason
    assert "PASS" in match.reason


def test_product_record_uses_product_id_as_display_reference():
    record = {
        "record_id": "b250a1fb-967c-496d-ab37-103b20d7e361",
        "record_type": "product",
        "product_id": "PROD001",
        "record_metadata": {"shipment_value": 150000},
    }
    match = evaluate_rule(RULE, record, PROFILE, as_of=AS_OF)
    assert match.matched is True
    assert match.record_id == "PROD001"


def test_rule_not_yet_effective():
    match = evaluate_rule(RULE, RECORD, PROFILE, as_of=date(2024, 1, 1))
    assert match.matched is False
    assert "effective date 2024-04-01 has not passed" in match.reason


def test_rule_below_threshold():
    record = {"record_id": "SHIP002", "record_metadata": {"shipment_value": 50000}}
    match = evaluate_rule(RULE, record, PROFILE, as_of=AS_OF)
    assert match.matched is False
    assert "does not meet rule threshold >= 100000" in match.reason


def test_rule_threshold_missing_field():
    record = {"record_id": "SHIP003", "record_metadata": {}}
    match = evaluate_rule(RULE, record, PROFILE, as_of=AS_OF)
    assert match.matched is False
    assert "does not provide 'shipment_value'" in match.reason


def test_rule_jurisdiction_mismatch():
    profile = {"jurisdiction": "EU", "policy_profile": "export"}
    match = evaluate_rule(RULE, RECORD, profile, as_of=AS_OF)
    assert match.matched is False
    assert "jurisdiction IN does not match profile jurisdiction EU" in match.reason


def test_rule_profile_mismatch():
    profile = {"jurisdiction": "IN", "policy_profile": "import"}
    match = evaluate_rule(RULE, RECORD, profile, as_of=AS_OF)
    assert match.matched is False
    assert "not within applicable profiles" in match.reason


def test_evaluation_is_deterministic():
    first = evaluate_rules([RULE], [RECORD], PROFILE, as_of=AS_OF)
    second = evaluate_rules([RULE], [RECORD], PROFILE, as_of=AS_OF)
    assert first == second


def test_matched_rules_filters():
    record_low = {"record_id": "S2", "record_metadata": {"shipment_value": 1000}}
    matches = matched_rules([RULE], [RECORD, record_low], PROFILE, as_of=AS_OF)
    assert [m.record_id for m in matches] == ["SHIP001"]
    assert all(m.rule_version == "v2" for m in matches)


def test_rule_without_restrictions_applies_to_everything():
    plain = {"rule_id": "R2", "effective_date": None}
    match = evaluate_rule(plain, RECORD, PROFILE, as_of=AS_OF)
    assert match.matched is True
    assert "treated as in force" in match.reason
