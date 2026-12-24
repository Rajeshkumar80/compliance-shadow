"""Screening of an uploaded document against the rule library.

Logic is deliberately deterministic and explainable:

1. RAG retrieves potentially relevant rules for the document text.
2. Every numeric limit stated in the document ("within 5 years", "retain for
   3 years") is matched to the closest rule by shared keywords.
3. The document's limit is compared with the rule's limit: a longer deadline
   or a shorter retention period is flagged as a possible limit breach.
4. A direct keyword scan catches obligations stated in natural language without
   numeric durations.

Every result is an indicator for a human reviewer. Nothing here is legal
advice or a determination that the document is non-compliant.
"""

from __future__ import annotations

import re
import uuid
from typing import Any, Optional

from app.agents.prompt_guard import sanitize_untrusted_text
from app.db import local_store
from app.db.models import RuleEvidence
from app.repository.repository import Repository
from app.rag.retriever import RagRetriever
from app.schemas.common import Severity

DISCLAIMER = (
    "Automated screening only. Findings are possible indicators, not legal "
    "advice or a determination of non-compliance; a qualified reviewer must "
    "confirm each item against the source rule."
)

_NUMBER_WORDS = {
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
}
LIMIT_RE = re.compile(
    r"(?P<value>\d+(?:\.\d+)?|" + "|".join(_NUMBER_WORDS) + r")\s*"
    r"(?P<unit>hour|day|week|month|year)s?\b",
    re.IGNORECASE,
)
RETENTION_RE = re.compile(
    r"\b(retain|retained|retention|keep|maintain|not less than|at least|minimum)\b",
    re.IGNORECASE,
)
DEADLINE_RE = re.compile(
    r"\b(within|no later than|not later than|not exceeding|before|by)\b",
    re.IGNORECASE,
)
_STOPWORDS = {
    "about",
    "after",
    "also",
    "and",
    "any",
    "are",
    "been",
    "before",
    "being",
    "date",
    "days",
    "each",
    "every",
    "filed",
    "file",
    "for",
    "from",
    "had",
    "has",
    "have",
    "hours",
    "into",
    "its",
    "less",
    "may",
    "more",
    "must",
    "months",
    "not",
    "only",
    "other",
    "over",
    "per",
    "period",
    "shall",
    "such",
    "than",
    "that",
    "the",
    "their",
    "then",
    "there",
    "these",
    "they",
    "this",
    "those",
    "under",
    "upon",
    "was",
    "were",
    "when",
    "where",
    "which",
    "will",
    "with",
    "within",
    "year",
    "years",
}
_UNIT_DAYS = {"hour": 1.0 / 24, "day": 1.0, "week": 7.0, "month": 30.0, "year": 365.0}

# Keyword fingerprints for direct semantic matching.
# Maps rule_id -> list of keyword sets. A rule matches the document if at least
# one keyword set has ALL its keywords present in the document token set.
# Keep these tight (3-4 words) to avoid false positives while catching real topics.
_RULE_KEYWORDS: dict[str, list[set[str]]] = {
    "IN-DPDP-001": [{"breach", "notif"}, {"data", "breach"}, {"incident", "report"}, {"personal", "data", "breach"}],
    "IN-DPDP-002": [{"retent", "personal"}, {"data", "delet"}, {"data", "erase"}],
    "IN-DPDP-003": [{"consent", "data"}, {"personal", "data", "process"}, {"data", "principal"}, {"consent"}, {"data", "subject"}],
    "IN-DPDP-004": [{"data", "protect", "offic"}, {"impact", "assess"}, {"significant", "fiduciari"}],
    "IN-DPDP-005": [{"transfer", "data"}, {"cross", "border"}, {"data", "local"}],
    "IN-CERT-001": [{"cyber", "incident"}, {"breach", "report"}, {"security", "incident"}, {"incident", "report"}, {"cyber", "report"}],
    "IN-CERT-002": [{"log", "retent"}, {"audit", "log"}, {"system", "log"}, {"log", "180"}, {"log", "day"}],
    "IN-CERT-003": [{"time", "stamp"}, {"clock", "sync"}, {"ntp"}],
    "IN-GST-001":  [{"gst", "record"}, {"tax", "record"}, {"account", "book"}],
    "IN-CA-001":   [{"financial", "record"}, {"book", "account"}, {"compani", "record"}],
    "IN-CA-002":   [{"data", "local"}, {"server", "india"}, {"elect", "record", "india"}],
    "IN-RBI-001":  [{"payment", "data"}, {"transact", "data"}, {"payment", "storage"}],
    "RULE006":     [{"breach", "notif"}, {"data", "breach"}],
    "RULE005":     [{"retain", "record"}, {"retent", "period"}],
}

# --- Critical obligations that MUST appear in a compliant policy ---
# Used by Pass 2.5 to flag missing obligations.
_CRITICAL_OBLIGATIONS: dict[str, dict] = {
    "IN-DPDP-001": {
        "topic": "Data breach notification timeline",
        "must_mention": ["breach", "notif"],
        "missing_explanation": "Policy does not specify a data breach notification timeline. DPDPA 2023 Section 8(6) requires notification within 72 hours.",
        "severity": "high",
    },
    "IN-DPDP-002": {
        "topic": "Personal data retention and deletion",
        "must_mention": ["delet", "eras", "retent"],
        "missing_explanation": "Policy does not address personal data deletion/erasure obligations. DPDPA 2023 requires data deletion when consent is withdrawn or purpose is fulfilled.",
        "severity": "high",
    },
    "IN-DPDP-003": {
        "topic": "Consent for data processing",
        "must_mention": ["consent"],
        "missing_explanation": "Policy does not mention consent requirements. DPDPA 2023 requires obtaining consent before processing personal data.",
        "severity": "high",
    },
    "IN-CERT-001": {
        "topic": "Cybersecurity incident reporting to CERT-In",
        "must_mention": ["cert", "incident"],
        "missing_explanation": "Policy does not mention CERT-In incident reporting. CERT-In Directions 2022 mandate reporting cyber incidents within 6 hours.",
        "severity": "high",
    },
    "IN-CERT-002": {
        "topic": "System log retention",
        "must_mention": ["log", "retent"],
        "missing_explanation": "Policy does not address log retention. CERT-In Directions require maintaining logs for 180 days within Indian jurisdiction.",
        "severity": "medium",
    },
    "IN-CA-002": {
        "topic": "Data localization in India",
        "must_mention": ["local", "india"],
        "missing_explanation": "Policy does not address data localization. Companies Act and RBI rules require certain data to be stored in India.",
        "severity": "medium",
    },
    "IN-RBI-001": {
        "topic": "Payment data storage in India",
        "must_mention": ["payment", "india"],
        "missing_explanation": "Policy does not address payment data storage in India. RBI mandates payment system data to be stored in India.",
        "severity": "medium",
    },
}

# Weak/discretionary language patterns (vs mandatory "shall"/"must" in regulations)
_WEAK_LANGUAGE_RE = re.compile(
    r"\b(may|should|endeavour|endeavor|try|best effort|reasonable effort|where practicable|where possible)\b",
    re.IGNORECASE,
)


def _stem(word: str) -> str:
    """Minimal suffix-stripping stem (not Porter; just removes common endings)."""
    for suffix in ("ation", "ations", "ting", "tion", "ing", "ers", "ies", "ied", "es", "ed", "s"):
        if word.endswith(suffix) and len(word) - len(suffix) >= 4:
            return word[: -len(suffix)]
    return word


def _doc_stems(text: str) -> set[str]:
    """Return stemmed token set for the whole document (used for keyword matching)."""
    words = re.findall(r"[a-z]{3,}", (text or "").lower())
    return {_stem(w) for w in words if w not in _STOPWORDS}


def _limit_value(raw: str) -> float:
    return float(_NUMBER_WORDS.get(raw.lower(), raw))


def _direction(window: str) -> Optional[str]:
    """Classify the window around a limit as a deadline or a retention rule."""
    if DEADLINE_RE.search(window):
        return "deadline"
    if RETENTION_RE.search(window):
        return "retention"
    return None


def _tokens(text: str) -> set[str]:
    words = re.findall(r"[a-z]{4,}", (text or "").lower())
    normalized = set()
    for word in words:
        if word in _STOPWORDS:
            continue
        if len(word) > 4 and word.endswith("s") and not word.endswith("ss"):
            word = word[:-1]
        normalized.add(word)
    return normalized


def _sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?])\s+|\n+", text or "")
    return [part.strip() for part in parts if part.strip()]


def _latest_rules(
    repository: Repository, organisation_id: str, jurisdiction: Optional[str]
) -> dict[str, Any]:
    rows, _ = repository.list_regulatory_rules(organisation_id, limit=1000, offset=0)
    latest: dict[str, Any] = {}
    for row in rows:
        if jurisdiction and (row.jurisdiction or "").upper() != jurisdiction.upper():
            continue
        current = latest.get(row.rule_id)
        if current is None or (row.version_label or "") > (current.version_label or ""):
            latest[row.rule_id] = row
    return latest


def _rule_limits(rule: Any, direction: str) -> list[tuple[float, str, float, str]]:
    """Return ``(days, value_text, unit, snippet)`` limits for a direction."""
    text = f"{rule.title or ''}. {rule.obligation or ''}"
    limits = []
    for match in LIMIT_RE.finditer(text):
        window = text[max(0, match.start() - 40) : match.end() + 40]
        if _direction(window) != direction:
            continue
        unit = match.group("unit").lower()
        limits.append(
            (
                _limit_value(match.group("value")) * _UNIT_DAYS[unit],
                match.group("value"),
                unit,
                text[max(0, match.start() - 60) : match.end() + 60].strip(),
            )
        )
    return limits


def _related_by_rag(
    text: str, repository: Repository, organisation_id: str
) -> list[str]:
    retriever = RagRetriever(repository=repository)
    retriever.index_rules(organisation_id)
    matches = retriever.retrieve(
        text[:2000], top_k=8, organisation_id=organisation_id
    )
    return [
        match["rule_id"]
        for match in matches
        if isinstance(match.get("rule_id"), str) and not match.get("seeded")
    ]


def _get_evidence_map(organisation_id: str) -> dict[str, dict[str, Any]]:
    """Return a map of rule_id -> {source_url, clause_reference} from RuleEvidence."""
    db = local_store.SessionLocal()
    try:
        rows = db.query(RuleEvidence).filter_by(organisation_id=organisation_id).all()
        result: dict[str, dict[str, Any]] = {}
        for row in rows:
            if row.rule_id and row.rule_id not in result:
                result[row.rule_id] = {
                    "source_url": row.source_url,
                    "clause_reference": row.clause_reference,
                }
        return result
    finally:
        db.close()


def check_document(
    text: str,
    filename: str,
    source_format: str,
    repository: Repository,
    organisation_id: str,
    jurisdiction: Optional[str] = None,
    uncertainty: Optional[str] = None,
) -> dict[str, Any]:
    """Screen ``text`` and return findings as plain dicts for the API schema."""
    text, injection_hits = sanitize_untrusted_text(text)
    if injection_hits:
        notice = (
            f"Untrusted-input guard neutralized prompt-injection pattern(s): "
            f"{', '.join(injection_hits)}. Requires human review."
        )
        uncertainty = f"{uncertainty}; {notice}" if uncertainty else notice
    rules = _latest_rules(repository, organisation_id, jurisdiction)
    rag_rule_ids = _related_by_rag(text, repository, organisation_id)
    evidence_map = _get_evidence_map(organisation_id)
    findings: list[dict[str, Any]] = []
    seen: set[tuple[str, str, str]] = set()

    # --- Pass 1: numeric limit comparison (original logic, threshold lowered) ---
    for sentence in _sentences(text):
        sentence_tokens = _tokens(sentence)
        for match in LIMIT_RE.finditer(sentence):
            window = sentence[max(0, match.start() - 40) : match.end() + 40]
            direction = _direction(window)
            if direction is None:
                continue

            best_rule = None
            best_score = 0
            for rule in rules.values():
                score = len(
                    sentence_tokens & _tokens(f"{rule.title or ''} {rule.obligation or ''}")
                )
                if score > best_score:
                    best_rule, best_score = rule, score
            if best_rule is None or best_score < 1:  # lowered from 2 to 1
                continue

            unit = match.group("unit").lower()
            doc_value = match.group("value")
            doc_days = _limit_value(doc_value) * _UNIT_DAYS[unit]
            rule_limits = _rule_limits(best_rule, direction)
            key = (best_rule.rule_id, sentence[:200], direction)
            if key in seen:
                continue
            seen.add(key)

            ev = evidence_map.get(best_rule.rule_id, {})

            if not rule_limits:
                findings.append(
                    {
                        "finding_type": "related_rule",
                        "severity": Severity.medium.value,
                        "rule_id": best_rule.rule_id,
                        "rule_title": best_rule.title,
                        "jurisdiction": best_rule.jurisdiction,
                        "document_excerpt": sentence[:400],
                        "rule_excerpt": (best_rule.obligation or "")[:400],
                        "explanation": (
                            f"The document states a {direction} of {doc_value} {unit}(s); "
                            f"{best_rule.rule_id} has no comparable numeric limit. "
                            "Review the obligation manually."
                        ),
                        "requires_human_review": True,
                        "source_url": ev.get("source_url"),
                        "clause_reference": ev.get("clause_reference"),
                    }
                )
                continue

            rule_days, rule_value, rule_unit, rule_snippet = (
                max(rule_limits, key=lambda item: item[0])
                if direction == "retention"
                else min(rule_limits, key=lambda item: item[0])
            )
            breached = (
                doc_days > rule_days + 1e-9
                if direction == "deadline"
                else doc_days < rule_days - 1e-9
            )
            if breached:
                comparison = (
                    "longer than the rule allows for a deadline"
                    if direction == "deadline"
                    else "shorter than the rule's minimum retention period"
                )
                explanation = (
                    f"The document sets {doc_value} {unit}(s); {best_rule.rule_id} sets "
                    f"{rule_value} {rule_unit}(s). The document's period is {comparison}."
                )
            else:
                explanation = (
                    f"The document sets {doc_value} {unit}(s); {best_rule.rule_id} sets "
                    f"{rule_value} {rule_unit}(s). On these excerpts the limit appears "
                    "within the rule, but the full document still needs review."
                )
            findings.append(
                {
                    "finding_type": "limit_breach" if breached else "related_rule",
                    "severity": (
                        Severity.high.value if breached else Severity.low.value
                    ),
                    "rule_id": best_rule.rule_id,
                    "rule_title": best_rule.title,
                    "jurisdiction": best_rule.jurisdiction,
                    "document_excerpt": sentence[:400],
                    "rule_excerpt": rule_snippet or (best_rule.obligation or "")[:400],
                    "explanation": explanation,
                    "requires_human_review": True,
                    "source_url": ev.get("source_url"),
                    "clause_reference": ev.get("clause_reference"),
                }
            )

    # --- Pass 2: direct keyword matching (catches obligations with no numeric limits) ---
    matched_ids_pass1 = {f["rule_id"] for f in findings}
    doc_stem_set = _doc_stems(text)
    for rule_id, keyword_groups in _RULE_KEYWORDS.items():
        if rule_id in matched_ids_pass1:
            continue
        rule = rules.get(rule_id)
        if rule is None:
            continue
        matched_group: Optional[set[str]] = None
        for group in keyword_groups:
            if group.issubset(doc_stem_set):
                matched_group = group
                break
        if matched_group is None:
            continue
        ev = evidence_map.get(rule_id, {})
        keyword_str = ", ".join(sorted(matched_group))

        # --- Check for weak/discretionary language around the matched topic ---
        weak_language_flag = False
        weak_terms_found: list[str] = []
        for sentence in _sentences(text):
            sentence_stems = _doc_stems(sentence)
            if matched_group.issubset(sentence_stems):
                weak_matches = _WEAK_LANGUAGE_RE.findall(sentence)
                if weak_matches:
                    weak_language_flag = True
                    weak_terms_found.extend(weak_matches)

        if weak_language_flag:
            unique_weak = sorted(set(t.lower() for t in weak_terms_found))
            explanation = (
                f"Document mentions this topic (keywords: {keyword_str}) but uses "
                f"discretionary language ({', '.join(unique_weak)}). "
                f"The regulation uses mandatory language (shall/must). "
                f"Review whether the policy commitment is strong enough to satisfy the obligation."
            )
            severity = Severity.medium.value
        else:
            explanation = (
                f"Document contains topics matching this rule (keywords: {keyword_str}). "
                f"Review whether the obligation applies and whether the document's "
                f"policy statements satisfy it."
            )
            severity = Severity.medium.value

        findings.append(
            {
                "finding_type": "related_rule",
                "severity": severity,
                "rule_id": rule_id,
                "rule_title": rule.title,
                "jurisdiction": rule.jurisdiction,
                "document_excerpt": None,
                "rule_excerpt": (rule.obligation or "")[:400],
                "explanation": explanation,
                "requires_human_review": True,
                "source_url": ev.get("source_url"),
                "clause_reference": ev.get("clause_reference"),
            }
        )
        matched_ids_pass1.add(rule_id)

    # --- Pass 2.5: Missing obligation detection ---
    matched_ids_pass2 = {f["rule_id"] for f in findings}
    for rule_id, obligation in _CRITICAL_OBLIGATIONS.items():
        if rule_id in matched_ids_pass2:
            continue
        rule = rules.get(rule_id)
        if rule is None:
            continue
        # Check if ANY of the must_mention stems exist in the document
        stems_found = any(stem in doc_stem_set for stem in obligation["must_mention"])
        if stems_found:
            continue
        ev = evidence_map.get(rule_id, {})
        severity_val = (
            Severity.high.value if obligation["severity"] == "high"
            else Severity.medium.value
        )
        findings.append(
            {
                "finding_type": "missing_obligation",
                "severity": severity_val,
                "rule_id": rule_id,
                "rule_title": rule.title,
                "jurisdiction": rule.jurisdiction,
                "document_excerpt": None,
                "rule_excerpt": (rule.obligation or "")[:400],
                "explanation": obligation["missing_explanation"],
                "requires_human_review": True,
                "source_url": ev.get("source_url"),
                "clause_reference": ev.get("clause_reference"),
            }
        )
        matched_ids_pass2.add(rule_id)

    # --- Pass 3: RAG supplementary matches ---
    matched_ids = {finding["rule_id"] for finding in findings}
    for rule_id in rag_rule_ids:
        if len(matched_ids) >= 15:
            break
        rule = rules.get(rule_id)
        if rule is None or rule_id in matched_ids:
            continue
        matched_ids.add(rule_id)
        ev = evidence_map.get(rule_id, {})
        findings.append(
            {
                "finding_type": "related_rule",
                "severity": Severity.low.value,
                "rule_id": rule_id,
                "rule_title": rule.title,
                "jurisdiction": rule.jurisdiction,
                "document_excerpt": None,
                "rule_excerpt": (rule.obligation or "")[:400],
                "explanation": (
                    "Retrieved by RAG as potentially relevant to this document. "
                    "Review whether the obligation applies."
                ),
                "requires_human_review": True,
                "source_url": ev.get("source_url"),
                "clause_reference": ev.get("clause_reference"),
            }
        )

    _FINDING_ORDER = {"missing_obligation": 0, "limit_breach": 1, "related_rule": 2}
    findings.sort(key=lambda item: _FINDING_ORDER.get(item["finding_type"], 3))
    return {
        "check_id": str(uuid.uuid4()),
        "filename": filename,
        "source_format": source_format,
        "character_count": len(text),
        "rules_considered": len(rules),
        "findings": findings,
        "uncertainty": uncertainty,
        "requires_human_review": True,
        "disclaimer": DISCLAIMER,
        "analysis_mode": "deterministic",
        "fallback_banner": "Offline: deterministic fallback",
    }


__all__ = ["DISCLAIMER", "check_document"]
