"""T19: deterministic numeric threshold checks, including boundaries."""

from __future__ import annotations

import pytest

from app.compliance.rules_engine import check_threshold


def _rule(op: str, value: float, field_name: str = "turnover_crore") -> dict:
    return {
        "threshold_field": field_name,
        "threshold_op": op,
        "threshold_value": value,
    }


def _record(value) -> dict:
    return {"record_metadata": {"turnover_crore": value}}


def test_rule_without_threshold_always_passes():
    passed, reason = check_threshold({"rule_id": "R1"}, _record(10))
    assert passed is True
    assert "no threshold" in reason


@pytest.mark.parametrize(
    ("op", "threshold", "actual", "expected"),
    [
        (">=", 100, 100, True),
        (">=", 100, 99.99, False),
        ("<=", 100, 100, True),
        ("<=", 100, 100.01, False),
        (">", 100, 100, False),
        (">", 100, 101, True),
        ("<", 100, 99, True),
        ("<", 100, 100, False),
        ("==", 50, 50, True),
        ("==", 50, 51, False),
        ("!=", 50, 51, True),
        ("!=", 50, 50, False),
    ],
)
def test_threshold_boundaries(op, threshold, actual, expected):
    passed, reason = check_threshold(_rule(op, threshold), _record(actual))
    assert passed is expected
    assert "turnover_crore" in reason
    assert op in reason


def test_zero_threshold_is_evaluated_not_treated_as_missing():
    passed, reason = check_threshold(_rule(">=", 0), _record(0))
    assert passed is True
    assert "turnover_crore=0" in reason


def test_missing_field_requires_manual_verification():
    passed, reason = check_threshold(_rule(">=", 10), {"record_metadata": {}})
    assert passed is False
    assert "manual verification required" in reason
    assert "turnover_crore" in reason


def test_missing_metadata_requires_manual_verification():
    passed, reason = check_threshold(_rule(">=", 10), {"record_id": "REC1"})
    assert passed is False
    assert "manual verification required" in reason


@pytest.mark.parametrize("value", ["high", None, True, [1]])
def test_non_numeric_field_cannot_be_evaluated(value):
    passed, reason = check_threshold(_rule(">=", 10), _record(value))
    assert passed is False
    assert "not numeric" in reason or "manual verification" in reason


def test_unsupported_operator_fails_closed():
    passed, reason = check_threshold(_rule("~=", 10), _record(20))
    assert passed is False
    assert "not supported" in reason
