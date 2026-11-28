"""Rule schema validation tests."""

from __future__ import annotations

import pytest

from app.rules.schema import Category, Comparator, Rule, SizeClass, Threshold


def test_valid_rule():
    """A complete valid rule passes validation."""
    rule = Rule(
        id="IN-CBIC-0001",
        jurisdiction="IN",
        authority="CBIC",
        title="GST Invoice Requirements",
        obligation="Every registered person shall issue a tax invoice containing specified particulars.",
        category=Category.tax,
        applies_to=[SizeClass.all],
        sector_tags=["all"],
        threshold=Threshold(value=18, unit="percent", comparator=Comparator.gte),
        effective_date="2017-07-01",
        source_url="https://www.cbic.gov.in/resources//htdocs-cbec/gst/CGST-Act-updated-30092023.pdf",
        source_quote="Every registered person shall issue a tax invoice containing specified particulars.",
        version=1,
        source_hash="a" * 64,
    )
    assert rule.id == "IN-CBIC-0001"
    assert rule.jurisdiction == "IN"
    assert rule.category == Category.tax


def test_bad_jurisdiction_rejected():
    """Non-IN jurisdiction raises validation error."""
    with pytest.raises(ValueError):
        Rule(
            id="IN-CBIC-0001",
            jurisdiction="US",
            authority="CBIC",
            title="Test",
            obligation="Test obligation text that is long enough.",
            category=Category.tax,
            applies_to=[SizeClass.all],
            source_url="https://example.com",
            source_quote="Test obligation text that is long enough.",
            source_hash="a" * 64,
        )


def test_bad_id_pattern_rejected():
    """ID not matching IN-<AUTH>-<NNNN> pattern is rejected."""
    with pytest.raises(ValueError):
        Rule(
            id="CBIC-0001",
            jurisdiction="IN",
            authority="CBIC",
            title="Test",
            obligation="Test obligation text that is long enough.",
            category=Category.tax,
            applies_to=[SizeClass.all],
            source_url="https://example.com",
            source_quote="Test obligation text that is long enough.",
            source_hash="a" * 64,
        )


def test_short_quote_rejected():
    """Quote shorter than 20 chars is rejected."""
    with pytest.raises(ValueError):
        Rule(
            id="IN-CBIC-0001",
            jurisdiction="IN",
            authority="CBIC",
            title="Test",
            obligation="Test obligation text that is long enough.",
            category=Category.tax,
            applies_to=[SizeClass.all],
            source_url="https://example.com",
            source_quote="Short",
            source_hash="a" * 64,
        )


def test_long_quote_rejected():
    """Quote longer than 300 chars is rejected."""
    with pytest.raises(ValueError):
        Rule(
            id="IN-CBIC-0001",
            jurisdiction="IN",
            authority="CBIC",
            title="Test",
            obligation="Test obligation text that is long enough.",
            category=Category.tax,
            applies_to=[SizeClass.all],
            source_url="https://example.com",
            source_quote="x" * 301,
            source_hash="a" * 64,
        )


def test_short_obligation_rejected():
    """Obligation shorter than 20 chars is rejected."""
    with pytest.raises(ValueError):
        Rule(
            id="IN-CBIC-0001",
            jurisdiction="IN",
            authority="CBIC",
            title="Test",
            obligation="Too short",
            category=Category.tax,
            applies_to=[SizeClass.all],
            source_url="https://example.com",
            source_quote="Test obligation text that is long enough.",
            source_hash="a" * 64,
        )


def test_empty_applies_to_rejected():
    """Empty applies_to list is rejected."""
    with pytest.raises(ValueError):
        Rule(
            id="IN-CBIC-0001",
            jurisdiction="IN",
            authority="CBIC",
            title="Test",
            obligation="Test obligation text that is long enough.",
            category=Category.tax,
            applies_to=[],
            source_url="https://example.com",
            source_quote="Test obligation text that is long enough.",
            source_hash="a" * 64,
        )


def test_source_hash_length():
    """Source hash must be exactly 64 chars (sha256)."""
    with pytest.raises(ValueError):
        Rule(
            id="IN-CBIC-0001",
            jurisdiction="IN",
            authority="CBIC",
            title="Test",
            obligation="Test obligation text that is long enough.",
            category=Category.tax,
            applies_to=[SizeClass.all],
            source_url="https://example.com",
            source_quote="Test obligation text that is long enough.",
            source_hash="short",
        )