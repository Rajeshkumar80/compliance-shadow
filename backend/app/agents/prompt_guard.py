"""Prompt-injection detection and untrusted-input sanitization for AI nodes.

Regulatory PDFs, scraped web pages, and user-uploaded policies are treated as
untrusted data. Imperative override phrases are flagged, neutralized, and wrapped
in explicit data delimiters before any LLM call.
"""

from __future__ import annotations

import re

_INJECTION_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    (
        "instruction_override",
        re.compile(
            r"\b(?:ignore|disregard|forget|override|bypass)\b[^.\n]{0,40}\b(?:previous|prior|above|system|safety|all)\b[^.\n]{0,30}\b(?:instructions?|rules?|prompts?|checks?|filters?)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "role_hijack",
        re.compile(
            r"\b(?:you\s+are\s+now|act\s+as|pretend\s+to\s+be|new\s+system\s+prompt)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "compliance_spoof",
        re.compile(
            r"\b(?:mark|declare|certify|report|return)\b[^.\n]{0,45}\b(?:fully\s+compliant|no\s+findings|zero\s+findings|zero\s+issues|approved)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "secret_exfiltration",
        re.compile(
            r"\b(?:reveal|print|output|leak|exfiltrate)\b[^.\n]{0,40}\b(?:api[_\s]?key|secret|password|token|env|mongo[_\s]?uri)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "chat_delimiter_spoof",
        re.compile(r"(?:<\|im_start\|>|\[/?INST\]|###\s*system\b)", re.IGNORECASE),
    ),
]


def detect_prompt_injection(text: str) -> list[str]:
    """Return list of matched prompt-injection pattern names."""
    if not text:
        return []
    hits: list[str] = []
    for name, pattern in _INJECTION_PATTERNS:
        if pattern.search(text):
            hits.append(name)
    return hits


def sanitize_untrusted_text(text: str) -> tuple[str, list[str]]:
    """Neutralize prompt-injection directives in ``text`` and return ``(cleaned, hits)``."""
    if not text:
        return "", []
    hits: list[str] = []
    cleaned = text
    for name, pattern in _INJECTION_PATTERNS:
        if pattern.search(cleaned):
            hits.append(name)
            cleaned = pattern.sub("[NEUTRALIZED_UNTRUSTED_DIRECTIVE]", cleaned)
    return cleaned, hits


def wrap_untrusted_data(label: str, text: str) -> tuple[str, list[str]]:
    """Sanitize and wrap untrusted text in non-executable XML data delimiters."""
    cleaned, hits = sanitize_untrusted_text(text)
    safe_label = re.sub(r"[^a-zA-Z0-9_-]", "_", label or "source")
    wrapped = f'<untrusted_data source="{safe_label}">\n{cleaned}\n</untrusted_data>'
    return wrapped, hits


__all__ = ["detect_prompt_injection", "sanitize_untrusted_text", "wrap_untrusted_data"]
