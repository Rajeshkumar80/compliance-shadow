"""Deterministic extraction tests (no LLM required)."""

from __future__ import annotations

import re
from pathlib import Path

from scripts.extract_rules import _deterministic_extract, _read_source

FIXTURES = Path(__file__).resolve().parents[2] / "backend" / "tests" / "fixtures" / "sources"


def test_deterministic_extraction_returns_quoted_rules():
    rules = []
    for source in FIXTURES.glob("*.txt"):
        rules.extend(_deterministic_extract(source))

    assert rules, "fixtures contain obligation sentences"
    for rule in rules:
        _, _, body = _read_source(next(FIXTURES.glob("*.txt")))
        assert rule.needs_review is True
        assert 40 <= len(rule.source_quote) <= 300
        assert re.match(r"^IN-[A-Z]{2,}-\d{4}$", rule.id)


def test_definitional_sentences_are_rejected():
    rules = _deterministic_extract(FIXTURES / "RBI_fixture.txt")
    quotes = " ".join(rule.source_quote.lower() for rule in rules)
    assert "shall be called" not in quotes
    assert "shall come into force" not in quotes


def test_quote_is_verbatim_from_source():
    source = FIXTURES / "CBIC_fixture.txt"
    _, _, body = _read_source(source)
    normalized = re.sub(r"\s+", " ", body.lower())
    for rule in _deterministic_extract(source):
        assert re.sub(r"\s+", " ", rule.source_quote.lower()) in normalized
