"""Policy-vs-code cross-check (deterministic).

Compares policy screening findings with static code observations by topic.
It surfaces where code shows a pattern the policy does not mention, and where
the policy mentions a topic no scanner observed. Output is a review queue, not
a compliance conclusion.
"""

from __future__ import annotations

from typing import Any

_TOPIC_TERMS = {
    "data_protection": [
        "personal data", "consent", "privacy", "breach", "email", "tracking",
        "cookie", "geolocation", "identifier", "retention",
    ],
    "cyber": [
        "secret", "security", "incident", "credential", "vulnerab", "encrypt",
        "access control", "log",
    ],
    "general": ["licence", "license", "asset", "copyright"],
}


def _policy_text(finding: dict[str, Any]) -> str:
    return " ".join(
        str(finding.get(key) or "")
        for key in ("rule_title", "explanation", "document_excerpt")
    ).lower()


def _has_policy_cover(topic: str, policy_findings: list[dict[str, Any]]) -> list[dict[str, Any]]:
    terms = _TOPIC_TERMS.get(topic, [])
    return [
        finding
        for finding in policy_findings
        if any(term in _policy_text(finding) for term in terms)
    ]


def cross_check(
    policy_findings: list[dict[str, Any]],
    code_findings: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Return per-topic coverage rows for human review."""
    from app.repo_scanner.rule_set import get_code_rule

    results: list[dict[str, Any]] = []
    seen_topics: set[str] = set()

    for finding in code_findings:
        check_id = finding.get("check_id") or ""
        rule = get_code_rule(check_id) or {}
        topic = rule.get("category", "general")
        policy_matches = _has_policy_cover(topic, policy_findings)

        if topic in seen_topics:
            continue
        seen_topics.add(topic)

        if policy_matches:
            status = "covered_by_policy"
            explanation = (
                f"Code observation(s) for {topic} are matched by policy text; "
                "a reviewer must confirm the policy is specific enough."
            )
        else:
            status = "code_without_policy"
            explanation = (
                f"Code observation(s) for {topic} have no matching policy "
                "statement in the uploaded document."
            )

        results.append(
            {
                "topic": topic,
                "status": status,
                "code_check_ids": [check_id],
                "code_evidence": [
                    {
                        "file_path": finding.get("file_path"),
                        "excerpt": (finding.get("evidence") or [{}])[0].get("excerpt"),
                    }
                ],
                "policy_evidence": [
                    {
                        "rule_id": match.get("rule_id"),
                        "excerpt": match.get("document_excerpt"),
                    }
                    for match in policy_matches[:3]
                ],
                "explanation": explanation,
                "requires_human_review": True,
            }
        )

    covered_topics = {row["topic"] for row in results}
    for topic in _TOPIC_TERMS:
        if topic in covered_topics:
            continue
        policy_matches = _has_policy_cover(topic, policy_findings)
        if not policy_matches:
            continue
        results.append(
            {
                "topic": topic,
                "status": "policy_without_code",
                "code_check_ids": [],
                "code_evidence": [],
                "policy_evidence": [
                    {
                        "rule_id": match.get("rule_id"),
                        "excerpt": match.get("document_excerpt"),
                    }
                    for match in policy_matches[:3]
                ],
                "explanation": (
                    f"Policy mentions {topic} but the static scan raised no "
                    "related observation; confirm the code is in scope."
                ),
                "requires_human_review": True,
            }
        )

    return results


__all__ = ["cross_check"]
