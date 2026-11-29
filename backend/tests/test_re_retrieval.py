"""Tests for clause analyst confidence-check and bounded re-retrieval loop."""

from __future__ import annotations

from app.agents.clause_analyst import build_clause_graph
from app.rules.schema import Category, Rule, SizeClass


def _rule(rule_id: str, title: str, obligation: str, quote: str) -> Rule:
    return Rule(
        id=rule_id,
        jurisdiction="IN",
        authority="CERT-In",
        title=title,
        obligation=obligation,
        category=Category.cyber,
        applies_to=[SizeClass.all],
        sector_tags=["all"],
        source_url="https://example.gov.in/rule",
        source_quote=quote,
        source_hash="a" * 64,
    )


def test_re_retrieval_capped_at_two_attempts_on_low_confidence():
    """Unmatched/low-confidence text triggers at most 2 re-retrieval loops."""
    graph = build_clause_graph()
    assert {"confidence_check", "re_retrieve"} <= set(graph.nodes)

    rules = [
        _rule(
            "IN-CERT-0001",
            "ICT system log retention",
            "All entities shall maintain ICT logs securely for 180 days within Indian jurisdiction.",
            "All entities shall maintain ICT logs securely for 180 days within Indian jurisdiction.",
        ).model_dump(mode="json")
    ]

    result = graph.invoke(
        {
            "text": "Our employees wear smart badges when entering the cafeteria.",
            "rules": rules,
            "retrieval_attempts": 0,
            "overlap_threshold": 0.35,
        }
    )

    assert result["retrieval_attempts"] == 2
    assert result["overlap_threshold"] == 0.15
    assert result["findings"] == []


def test_high_confidence_match_skips_re_retrieval():
    """When confidence >= 0.5, the graph assembles without re-retrieving."""
    graph = build_clause_graph()
    rules = [
        _rule(
            "IN-CERT-0001",
            "ICT system log retention",
            "All entities shall maintain ICT logs securely for 180 days within Indian jurisdiction.",
            "All entities shall maintain ICT logs securely for 180 days within Indian jurisdiction.",
        ).model_dump(mode="json")
    ]

    result = graph.invoke(
        {
            "text": "We maintain all ICT system logs securely within Indian jurisdiction for 30 days.",
            "rules": rules,
            "retrieval_attempts": 0,
            "overlap_threshold": 0.35,
        }
    )

    assert result["retrieval_attempts"] == 0
    assert result["findings"]
    assert result["findings"][0]["confidence"] >= 0.5
