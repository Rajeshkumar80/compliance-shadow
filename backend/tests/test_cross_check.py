"""T27: policy vs code cross-check is deterministic and evidence-backed."""

from __future__ import annotations

from app.compliance.cross_check import cross_check


def test_code_topic_without_policy_is_flagged():
    policy = [
        {
            "rule_id": "IN-DPDP-0001",
            "rule_title": "Breach notification",
            "explanation": "Policy mentions personal data breach reporting.",
        }
    ]
    code = [
        {
            "check_id": "SEC-001",
            "file_path": "src/config.py",
            "evidence": [{"excerpt": "API_KEY = ***REDACTED***"}],
        }
    ]

    rows = cross_check(policy, code)
    cyber = next(row for row in rows if row["topic"] == "cyber")
    assert cyber["status"] == "code_without_policy"
    assert cyber["code_check_ids"] == ["SEC-001"]
    assert cyber["code_evidence"][0]["file_path"] == "src/config.py"
    assert cyber["requires_human_review"] is True


def test_policy_topic_is_matched_when_policy_text_covers_it():
    policy = [
        {
            "rule_id": "IN-DPDP-0002",
            "rule_title": "Consent and privacy notice",
            "explanation": "Personal data consent and privacy notice are documented.",
        }
    ]
    code = [
        {
            "check_id": "PD-003",
            "file_path": "src/analytics.ts",
            "evidence": [{"excerpt": "googletagmanager"}],
        }
    ]

    rows = cross_check(policy, code)
    data = next(row for row in rows if row["topic"] == "data_protection")
    assert data["status"] == "covered_by_policy"
    assert data["policy_evidence"][0]["rule_id"] == "IN-DPDP-0002"


def test_empty_inputs_return_no_rows():
    assert cross_check([], []) == []
