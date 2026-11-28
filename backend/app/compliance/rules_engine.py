"""Deterministic compliance rules engine.

Applicability checks over ``RegulatoryRule`` + ``BusinessRecord`` (+
organization profile):

- **Effective date**: a rule applies only on/after its stated effective date.
- **Jurisdiction**: the rule's jurisdiction (if any) must match the profile's.
- **Policy profile**: an optional ``applicable_profiles`` restriction on the
  rule (comma-separated string or list) must include the organisation profile.
- **Threshold**: an optional numeric threshold on the rule
  (``threshold_field`` / ``threshold_op`` / ``threshold_value``) evaluated
  against a field of the record's ``record_metadata``.

Every evaluation returns a :class:`RuleMatch` carrying the matched record,
``rule_id``, ``rule_version``, and a human-readable reason assembled from the
individual checks. There are no unexplained scores: the engine emits
matched/not-matched plus reasons only.

Rule and record objects may be ORM rows or plain mappings; optional
restriction fields are read via ``getattr`` / ``dict.get`` respectively.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from typing import Any, Mapping, Optional, Sequence

_OPS = {
    ">=": lambda a, b: a >= b,
    "<=": lambda a, b: a <= b,
    ">": lambda a, b: a > b,
    "<": lambda a, b: a < b,
    "==": lambda a, b: a == b,
    "!=": lambda a, b: a != b,
}


@dataclass
class RuleMatch:
    """Result of evaluating one rule against one business record."""

    record_id: str
    rule_id: str
    rule_version: str
    matched: bool
    reason: str
    checks: list[dict[str, Any]] = field(default_factory=list)


def _field(source: Any, name: str, default: Any = None) -> Any:
    if isinstance(source, Mapping):
        return source.get(name, default)
    return getattr(source, name, default)


def _parse_date(value: Any) -> Optional[date]:
    if value is None:
        return None
    try:
        return date.fromisoformat(str(value)[:10])
    except ValueError:
        return None


# ----------------------------------------------------------------------
# Individual checks (each returns (passed, reason))
# ----------------------------------------------------------------------


def check_effective_date(rule: Any, as_of: date) -> tuple[bool, str]:
    effective = _parse_date(_field(rule, "effective_date"))
    if effective is None:
        return True, "rule states no effective date; treated as in force"
    if as_of >= effective:
        return True, (
            f"effective date {effective.isoformat()} has passed as of "
            f"{as_of.isoformat()}"
        )
    return False, (
        f"effective date {effective.isoformat()} has not passed as of "
        f"{as_of.isoformat()}; rule not yet applicable"
    )


def check_jurisdiction(rule: Any, profile: Any) -> tuple[bool, str]:
    rule_jurisdiction = _field(rule, "jurisdiction")
    if not rule_jurisdiction:
        return True, "rule has no jurisdiction restriction"
    profile_jurisdiction = _field(profile, "jurisdiction")
    if rule_jurisdiction == profile_jurisdiction:
        return True, f"rule jurisdiction {rule_jurisdiction} matches profile"
    return False, (
        f"rule jurisdiction {rule_jurisdiction} does not match profile "
        f"jurisdiction {profile_jurisdiction}"
    )


def check_profile(rule: Any, profile: Any) -> tuple[bool, str]:
    applicable = _field(rule, "applicable_profiles")
    if not applicable:
        return True, "rule applies to all policy profiles"
    if isinstance(applicable, str):
        applicable = [p.strip() for p in applicable.split(",") if p.strip()]
    else:
        applicable = list(applicable)
    current = _field(profile, "policy_profile")
    if current in applicable:
        return True, f"profile '{current}' is within applicable profiles {applicable}"
    return False, f"profile '{current}' is not within applicable profiles {applicable}"


def check_threshold(rule: Any, record: Any) -> tuple[bool, str]:
    field_name = _field(rule, "threshold_field")
    if not field_name:
        return True, "rule has no threshold requirement"
    op = _field(rule, "threshold_op", ">=")
    value = _field(rule, "threshold_value")
    if op not in _OPS:
        return False, f"rule threshold operator '{op}' is not supported"
    metadata = _field(record, "record_metadata") or {}
    actual = metadata.get(field_name) if isinstance(metadata, Mapping) else None
    if actual is None:
        return False, (
            f"record does not provide '{field_name}' required by the rule "
            f"threshold; manual verification required"
        )
    if not isinstance(actual, (int, float)) or isinstance(actual, bool):
        return False, (
            f"record field '{field_name}' is not numeric ({actual!r}); "
            f"threshold cannot be evaluated"
        )
    passed = _OPS[op](actual, value)
    outcome = "meets" if passed else "does not meet"
    return passed, (
        f"record {field_name}={actual} {outcome} rule threshold "
        f"{op} {value}"
    )


# ----------------------------------------------------------------------
# Evaluation
# ----------------------------------------------------------------------


def evaluate_rule(
    rule: Any,
    record: Any,
    profile: Any,
    as_of: Optional[date] = None,
) -> RuleMatch:
    """Evaluate one rule against one record; deterministic, no scores."""
    as_of = as_of or date.today()
    record_id = (
        _field(record, "shipment_id")
        or _field(record, "product_id")
        or _field(record, "record_id")
        or ""
    )
    rule_id = _field(rule, "rule_id") or ""
    rule_version = _field(rule, "version_label") or "v1"

    checks: list[tuple[str, bool, str]] = [
        ("effective_date", *check_effective_date(rule, as_of)),
        ("jurisdiction", *check_jurisdiction(rule, profile)),
        ("policy_profile", *check_profile(rule, profile)),
        ("threshold", *check_threshold(rule, record)),
    ]

    matched = all(passed for _name, passed, _reason in checks)
    title = _field(rule, "title") or rule_id
    reasons = "; ".join(
        f"[{name}] {'PASS' if passed else 'FAIL'}: {reason}"
        for name, passed, reason in checks
    )
    reason = f"Rule '{title}' (version {rule_version}): {reasons}"
    return RuleMatch(
        record_id=record_id,
        rule_id=rule_id,
        rule_version=rule_version,
        matched=matched,
        reason=reason,
        checks=[{"check": n, "passed": p, "reason": r} for n, p, r in checks],
    )


def evaluate_rules(
    rules: Sequence[Any],
    records: Sequence[Any],
    profile: Any,
    as_of: Optional[date] = None,
) -> list[RuleMatch]:
    """Evaluate every (rule, record) pair; returns all matches in a
    deterministic order (no scores)."""
    return [
        evaluate_rule(rule, record, profile, as_of=as_of)
        for rule in rules
        for record in records
    ]


def matched_rules(
    rules: Sequence[Any],
    records: Sequence[Any],
    profile: Any,
    as_of: Optional[date] = None,
) -> list[RuleMatch]:
    """Only the matched (applicable) rule/record pairs."""
    return [
        match
        for match in evaluate_rules(rules, records, profile, as_of=as_of)
        if match.matched
    ]
