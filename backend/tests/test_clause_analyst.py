"""T18: clause analyst graph, deterministic (no LLM) path."""

from __future__ import annotations

from app.agents.clause_analyst import analyse_clauses, build_clause_graph
from app.rules.schema import Category, Rule, SizeClass


def _rule(rule_id: str, title: str, obligation: str, quote: str) -> Rule:
    return Rule(
        id=rule_id,
        jurisdiction="IN",
        authority="TEST",
        title=title,
        obligation=obligation,
        category=Category.data_protection,
        applies_to=[SizeClass.all],
        sector_tags=["all"],
        source_url="https://example.gov.in/rule",
        source_quote=quote,
        source_hash="b" * 64,
    )


RULES = [
    _rule(
        "IN-DPDP-0001",
        "Personal data breach notification",
        "The data fiduciary shall notify the Data Protection Board of a personal data breach.",
        "The data fiduciary shall notify the Data Protection Board of a personal data breach.",
    ),
    _rule(
        "IN-DPDP-0002",
        "Consent before processing personal data",
        "A data fiduciary shall obtain consent before processing personal data.",
        "A data fiduciary shall obtain consent before processing personal data.",
    ),
]

TEXT = (
    "We notify the Data Protection Board of every personal data breach within 72 hours.\n"
    "Office tea is served at 4pm in the cafeteria."
)


def test_graph_compiles_with_three_nodes():
    graph = build_clause_graph()
    assert {"split_clauses", "match_rules", "assemble"} <= set(graph.nodes)


def test_matching_clause_produces_evidence_backed_finding():
    findings = analyse_clauses(TEXT, RULES)
    assert findings, "breach clause should match the breach rule"
    finding = findings[0]
    assert finding["rule_id"] == "IN-DPDP-0001"
    assert finding["source_url"] == "https://example.gov.in/rule"
    assert finding["rule_quote"]
    assert finding["clause_text"].startswith("We notify")
    assert finding["requires_human_review"] is True
    assert finding["classification"] == "detected_pattern"
    assert finding["evidence"][0]["excerpt"]


def test_unrelated_clause_is_not_flagged():
    findings = analyse_clauses(TEXT, RULES)
    assert all("cafeteria" not in item["clause_text"] for item in findings)
    assert all(item["rule_id"] != "IN-DPDP-0002" for item in findings)


def test_empty_text_returns_no_findings():
    assert analyse_clauses("", RULES) == []
