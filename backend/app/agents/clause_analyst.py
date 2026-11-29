"""Clause analyst agent (LangGraph, deterministic fallback).

Splits a policy document into clauses, matches each clause against the rule
library by shared obligation terms, and returns evidence-backed candidate
findings. No LLM is required: when the LLM gateway is unavailable this graph
is the deterministic path, so analysis never stops on a dead model.

Safety boundary: every output is a candidate pattern for human review. The
agent never states that a document is compliant or non-compliant.
"""

from __future__ import annotations

import re
import uuid
from typing import Any, Optional, TypedDict

from langgraph.graph import END, START, StateGraph

from app.ml.clause_classifier import classify
from app.rules.schema import Rule

_STOPWORDS = {
    "about", "after", "also", "and", "any", "are", "been", "before", "being",
    "each", "every", "for", "from", "has", "have", "into", "its", "may", "more",
    "must", "not", "only", "other", "over", "per", "shall", "such", "than",
    "that", "the", "their", "then", "there", "these", "they", "this", "those",
    "under", "upon", "was", "were", "when", "where", "which", "will", "with",
}


class ClauseState(TypedDict, total=False):
    text: str
    rules: list[dict[str, Any]]
    clauses: list[str]
    findings: list[dict[str, Any]]
    retrieval_attempts: int
    overlap_threshold: float


def _stem(word: str) -> str:
    for suffix in ("ations", "ation", "ting", "tion", "ing", "ers", "ies", "ied", "es", "ed", "s"):
        if word.endswith(suffix) and len(word) - len(suffix) >= 4:
            return word[: -len(suffix)]
    return word


def _tokens(text: str) -> set[str]:
    words = re.findall(r"[a-z]{4,}", (text or "").lower())
    return {_stem(w) for w in words if w not in _STOPWORDS}


def _split_clauses(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?])\s+|\n+", text or "")
    return [re.sub(r"\s+", " ", part).strip() for part in parts if len(part.strip()) >= 20]


def _as_dict(rule: Any) -> dict[str, Any]:
    if isinstance(rule, Rule):
        return rule.model_dump(mode="json")
    return dict(rule)


def _split_node(state: ClauseState) -> dict[str, Any]:
    return {"clauses": _split_clauses(state.get("text", ""))}


def _match_node(state: ClauseState) -> dict[str, Any]:
    rules = [_as_dict(rule) for rule in state.get("rules", [])]
    rule_tokens = {
        index: _tokens(f"{rule.get('title', '')} {rule.get('obligation') or ''}")
        for index, rule in enumerate(rules)
    }
    # Terms that appear in most rules carry no discriminating signal.
    counts: dict[str, int] = {}
    for tokens in rule_tokens.values():
        for token in tokens:
            counts[token] = counts.get(token, 0) + 1
    common = {token for token, count in counts.items() if count >= max(2, len(rules) // 2)}
    findings: list[dict[str, Any]] = []

    overlap_threshold = state.get("overlap_threshold", 0.35)
    for clause in state.get("clauses", []):
        clause_tokens = _tokens(clause)
        if len(clause_tokens) < 3:
            continue
        clause_route = classify(clause)
        for index, rule in enumerate(rules):
            tokens = rule_tokens[index]
            shared = clause_tokens & tokens
            distinctive = shared - common
            # Two shared obligation terms including one discriminating term,
            # and at least overlap_threshold of the rule's terms, keeps precision usable.
            min_distinctive = 1 if overlap_threshold >= 0.35 else 3
            if len(shared) < 2 or len(distinctive) < min_distinctive:
                continue
            overlap = len(shared) / max(1, len(tokens))
            if overlap < overlap_threshold:
                continue
            confidence = round(min(0.9, 0.3 + overlap), 2)
            findings.append(
                {
                    "finding_id": f"CLAUSE-{uuid.uuid4().hex[:10].upper()}",
                    "rule_id": rule.get("id"),
                    "rule_title": rule.get("title"),
                    "rule_version": f"v{rule.get('version', 1)}",
                    "clause_text": clause[:500],
                    "clause_type": clause_route["label"],
                    "clause_type_mode": clause_route["mode"],
                    "rule_quote": (rule.get("source_quote") or rule.get("obligation") or "")[:300],
                    "source_url": rule.get("source_url"),
                    "shared_terms": sorted(shared)[:8],
                    "confidence": confidence,
                    "classification": "detected_pattern",
                    "explanation": (
                        "Clause shares obligation terms with this rule. A human "
                        "reviewer must confirm whether the policy meets the "
                        "obligation."
                    ),
                    "requires_human_review": True,
                    "evidence": [
                        {
                            "source_url": rule.get("source_url"),
                            "excerpt": clause[:300],
                            "rule_version": f"v{rule.get('version', 1)}",
                            "explanation": f"Policy clause matched rule {rule.get('id')}",
                        }
                    ],
                }
            )
    return {"findings": findings}


def _confidence_check_node(state: ClauseState) -> dict[str, Any]:
    """Check if findings meet confidence threshold or need re-retrieval."""
    return {}


def _should_re_retrieve(state: ClauseState) -> str:
    """Route to re_retrieve up to 2 times when confidence < 0.5."""
    if not state.get("clauses"):
        return "assemble"
    if state.get("retrieval_attempts", 0) >= 2:
        return "assemble"
    findings = state.get("findings", [])
    if not findings or max(item["confidence"] for item in findings) < 0.5:
        return "re_retrieve"
    return "assemble"


def _re_retrieve_node(state: ClauseState) -> dict[str, Any]:
    """Lower overlap threshold and increment retrieval attempt counter."""
    attempts = state.get("retrieval_attempts", 0) + 1
    next_threshold = 0.20 if attempts == 1 else 0.15
    return {
        "retrieval_attempts": attempts,
        "overlap_threshold": next_threshold,
    }


def _assemble_node(state: ClauseState) -> dict[str, Any]:
    findings = sorted(
        state.get("findings", []),
        key=lambda item: (-item["confidence"], item["rule_id"] or ""),
    )
    return {"findings": findings}


def build_clause_graph():
    graph = StateGraph(ClauseState)
    graph.add_node("split_clauses", _split_node)
    graph.add_node("match_rules", _match_node)
    graph.add_node("confidence_check", _confidence_check_node)
    graph.add_node("re_retrieve", _re_retrieve_node)
    graph.add_node("assemble", _assemble_node)
    graph.add_edge(START, "split_clauses")
    graph.add_edge("split_clauses", "match_rules")
    graph.add_edge("match_rules", "confidence_check")
    graph.add_conditional_edges(
        "confidence_check",
        _should_re_retrieve,
        {"re_retrieve": "re_retrieve", "assemble": "assemble"},
    )
    graph.add_edge("re_retrieve", "match_rules")
    graph.add_edge("assemble", END)
    return graph.compile()


_GRAPH = None


def analyse_clauses(text: str, rules: list[Any]) -> list[dict[str, Any]]:
    """Return candidate clause findings; always requires human review."""
    global _GRAPH
    if _GRAPH is None:
        _GRAPH = build_clause_graph()
    result = _GRAPH.invoke(
        {
            "text": text,
            "rules": [_as_dict(rule) for rule in rules],
            "retrieval_attempts": 0,
            "overlap_threshold": 0.35,
        }
    )
    return result.get("findings", [])


__all__ = ["analyse_clauses", "build_clause_graph"]
