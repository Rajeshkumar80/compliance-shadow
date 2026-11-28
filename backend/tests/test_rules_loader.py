"""Rule loader tests."""

from __future__ import annotations

from app.rules.loader import get_applicable_rules
from app.rules.schema import Category, Comparator, Rule, SizeClass, Threshold
from app.store.factory import close_store, get_store


def setup_module():
    close_store()


def teardown_module():
    close_store()


def test_get_applicable_rules_all():
    """All rules returned when no filters."""
    store = get_store()
    # Add a test rule
    rule = Rule(
        id="IN-TEST-0001",
        jurisdiction="IN",
        authority="TEST",
        title="Test Rule",
        obligation="Test obligation text that is long enough.",
        category=Category.general,
        applies_to=[SizeClass.all],
        sector_tags=["all"],
        source_url="https://example.com",
        source_quote="Test obligation text that is long enough.",
        source_hash="a" * 64,
    )
    store.upsert_rule(rule.model_dump(mode="json"))

    rules = get_applicable_rules()
    assert len(rules) >= 1
    assert any(r.id == "IN-TEST-0001" for r in rules)


def test_get_applicable_rules_size_class():
    """Filter by size class."""
    store = get_store()
    rule = Rule(
        id="IN-TEST-0002",
        jurisdiction="IN",
        authority="TEST",
        title="Micro Only Rule",
        obligation="Micro enterprises must do X.",
        category=Category.general,
        applies_to=[SizeClass.micro],
        sector_tags=["all"],
        source_url="https://example.com",
        source_quote="Micro enterprises must do X.",
        source_hash="a" * 64,
    )
    store.upsert_rule(rule.model_dump(mode="json"))

    # Should match for micro
    rules = get_applicable_rules(size_class="micro")
    assert any(r.id == "IN-TEST-0002" for r in rules)

    # Should not match for large
    rules = get_applicable_rules(size_class="large")
    assert not any(r.id == "IN-TEST-0002" for r in rules)


def test_get_applicable_rules_sector():
    """Filter by sector."""
    store = get_store()
    rule = Rule(
        id="IN-TEST-0003",
        jurisdiction="IN",
        authority="TEST",
        title="Payments Rule",
        obligation="Payment processors must do X.",
        category=Category.financial,
        applies_to=[SizeClass.all],
        sector_tags=["payments"],
        source_url="https://example.com",
        source_quote="Payment processors must do X.",
        source_hash="a" * 64,
    )
    store.upsert_rule(rule.model_dump(mode="json"))

    rules = get_applicable_rules(sector="payments")
    assert any(r.id == "IN-TEST-0003" for r in rules)

    rules = get_applicable_rules(sector="healthcare")
    assert not any(r.id == "IN-TEST-0003" for r in rules)


def test_get_applicable_rules_category():
    """Filter by category."""
    store = get_store()
    rule = Rule(
        id="IN-TEST-0004",
        jurisdiction="IN",
        authority="TEST",
        title="Tax Rule",
        obligation="Taxpayers must file returns.",
        category=Category.tax,
        applies_to=[SizeClass.all],
        sector_tags=["all"],
        source_url="https://example.com",
        source_quote="Taxpayers must file returns.",
        source_hash="a" * 64,
    )
    store.upsert_rule(rule.model_dump(mode="json"))

    rules = get_applicable_rules(category="tax")
    assert any(r.id == "IN-TEST-0004" for r in rules)
    assert all(r.category == Category.tax for r in rules)

    rules = get_applicable_rules(category="cyber")
    assert not any(r.id == "IN-TEST-0004" for r in rules)


def test_get_applicable_rules_profile_flags():
    """Filter by profile flags."""
    store = get_store()
    rule = Rule(
        id="IN-TEST-0005",
        jurisdiction="IN",
        authority="TEST",
        title="Data Protection Rule",
        obligation="Data fiduciaries must obtain consent.",
        category=Category.data_protection,
        applies_to=[SizeClass.all],
        sector_tags=["all"],
        source_url="https://example.com",
        source_quote="Data fiduciaries must obtain consent.",
        source_hash="a" * 64,
    )
    store.upsert_rule(rule.model_dump(mode="json"))

    rules = get_applicable_rules(handles_personal_data=True)
    assert any(r.id == "IN-TEST-0005" for r in rules)

    rules = get_applicable_rules(handles_payments=True)
    assert not any(r.id == "IN-TEST-0005" for r in rules)


__all__ = []