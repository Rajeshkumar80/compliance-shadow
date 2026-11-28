"""Scrape candidate rules from DuckDuckGo into the rule library.

Search results are turned into *candidate* rules: status ``candidate``, no
inferred effective date, and the source URL + snippet stored as evidence.
They must be reviewed before anyone relies on them. DuckDuckGo's instant-answer
API is not the full web index and snippets are short, so this is a starting
point for the library, not complete coverage of any jurisdiction's law.
"""

from __future__ import annotations

import hashlib
from typing import Any, Optional

from app.ingestion.duckduckgo import DuckDuckGoClient

# One search pass per jurisdiction. India gets the bulk; other jurisdictions
# are best-effort and only kept when the search returns real (non-seeded)
# results, so seeded Indian fallbacks are never relabelled as foreign law.
DEFAULT_QUERIES: dict[str, list[str]] = {
    "IN": [
        "DGFT export import policy notification India",
        "CBIC customs circular notification India",
        "GST refund rules India",
        "RBI master direction compliance India",
        "India data protection rules notification",
    ],
    "EU": ["EU customs union regulation obligations"],
    "US": ["US customs and export control regulation"],
}


def _candidate(result: dict[str, Any], jurisdiction: str) -> dict[str, Any]:
    url = (result.get("url") or "").strip()
    title = (result.get("title") or url).strip()[:200]
    snippet = (result.get("snippet") or "").strip()[:600]
    rule_id = "SCRAPE-" + hashlib.sha1(url.encode("utf-8")).hexdigest()[:8].upper()
    return {
        "rule": {
            "rule_id": rule_id,
            "version_label": "v1",
            "title": title or url,
            "obligation": snippet or title,
            "effective_date": None,
            "jurisdiction": jurisdiction,
            "status": "candidate",
        },
        "evidence": {
            "document_version": "web",
            "page": None,
            "clause_reference": None,
            "supporting_excerpt": snippet or title,
            "source_url": url,
        },
        "seeded": bool(result.get("seeded")),
    }


def scrape_candidates(
    queries: Optional[dict[str, list[str]]] = None,
    client: Optional[DuckDuckGoClient] = None,
    per_query: int = 5,
) -> list[dict[str, Any]]:
    """Return deduplicated candidate rules from DuckDuckGo (or its fallback)."""
    client = client or DuckDuckGoClient()
    found: dict[str, dict[str, Any]] = {}
    for jurisdiction, search_terms in (queries or DEFAULT_QUERIES).items():
        for term in search_terms:
            for result in client.search(term, max_results=per_query):
                if not (result.get("url") or "").startswith("http"):
                    continue
                if result.get("seeded") and jurisdiction != "IN":
                    continue
                candidate = _candidate(result, jurisdiction)
                found[candidate["rule"]["rule_id"]] = candidate
    return list(found.values())


__all__ = ["DEFAULT_QUERIES", "scrape_candidates"]
