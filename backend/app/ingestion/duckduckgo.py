"""DuckDuckGo JSON search client with a seeded offline fallback.

Uses the public instant-answer endpoint:

    https://api.duckduckgo.com/?q={query}&format=json&no_html=1&skip_disambig=1

``RelatedTopics`` entries are parsed into ``{title, url, snippet,
publication_date, authority, seeded}`` records. On any httpx error, or when
the response yields no results, the client returns a deterministic seeded list
of DGFT/CBIC sample sources (gov.in URLs) so the ingestion flow works entirely
offline. Seeded results are always marked ``seeded=True``.
"""

from __future__ import annotations

import logging
from typing import Any, Optional

import httpx

from app.config import Settings, get_settings

logger = logging.getLogger(__name__)

SEARCH_ENDPOINT = "https://api.duckduckgo.com/"
_REQUEST_TIMEOUT = 10.0

# Deterministic offline fallback: Indian trade-regulatory sources.
SEED_SOURCES: list[dict[str, Any]] = [
    {
        "title": "DGFT Policy Circular 12/2024 - Export Documentation Requirements",
        "url": "https://www.dgft.gov.in/CP/?q=policy-circular-12-2024",
        "snippet": (
            "Directorate General of Foreign Trade policy circular on "
            "documentation requirements for export shipments."
        ),
        "publication_date": "2024-03-01",
        "authority": "DGFT",
    },
    {
        "title": "CBIC Circular 04/2024 - Customs - Levy of Social Welfare Surcharge",
        "url": "https://www.cbic.gov.in/resources-circulars/circular-04-2024",
        "snippet": (
            "Central Board of Indirect Taxes and Customs circular clarifying "
            "levy of social welfare surcharge on imported goods."
        ),
        "publication_date": "2024-02-10",
        "authority": "CBIC",
    },
    {
        "title": "DGFT Trade Notice 03/2024 - Advance Authorisation Scheme",
        "url": "https://www.dgft.gov.in/CP/?q=trade-notice-03-2024",
        "snippet": (
            "Trade notice on procedural updates to the advance authorisation "
            "scheme for exporters."
        ),
        "publication_date": "2024-01-22",
        "authority": "DGFT",
    },
    {
        "title": "CBIC Instruction - Risk-Based Interception of Export Cargo",
        "url": "https://www.cbic.gov.in/resources-circulars/instruction-risk-export",
        "snippet": (
            "Instruction to field formations on risk-based interception of "
            "export cargo and documentation review."
        ),
        "publication_date": "2023-12-05",
        "authority": "CBIC",
    },
    {
        "title": "DGFT Notification 58/2023 - Amendment to Export Policy",
        "url": "https://www.dgft.gov.in/CP/?q=notification-58-2023",
        "snippet": (
            "Notification amending the export policy for specified goods."
        ),
        "publication_date": "2023-11-14",
        "authority": "DGFT",
    },
    {
        "title": "CBIC Circular 19/2023 - GST Refund for Export of Services",
        "url": "https://www.cbic.gov.in/resources-circulars/circular-19-2023",
        "snippet": (
            "Circular on procedure for claim of GST refund in respect of "
            "export of services."
        ),
        "publication_date": "2023-10-02",
        "authority": "CBIC",
    },
]


def _parse_payload(payload: dict[str, Any]) -> list[dict[str, Any]]:
    """Parse ``RelatedTopics`` (flattening nested ``Topics``) into results."""
    results: list[dict[str, Any]] = []

    def _walk(topics: list[dict[str, Any]]) -> None:
        for topic in topics:
            nested = topic.get("Topics")
            if isinstance(nested, list):
                _walk(nested)
                continue
            url = topic.get("FirstURL")
            text = topic.get("Text") or ""
            if not url:
                continue
            title = text.split(" - ")[0].strip() or url
            results.append(
                {
                    "title": title,
                    "url": url,
                    "snippet": text,
                    "publication_date": None,
                    "authority": None,
                    "seeded": False,
                }
            )

    _walk(payload.get("RelatedTopics", []) or [])
    return results


class DuckDuckGoClient:
    """Search client that degrades to seeded results when offline."""

    def __init__(
        self,
        settings: Optional[Settings] = None,
        transport: Optional[httpx.BaseTransport] = None,
    ) -> None:
        self._settings = settings or get_settings()
        self._transport = transport

    def search(
        self,
        query: str,
        max_results: Optional[int] = None,
        region: Optional[str] = None,
    ) -> list[dict[str, Any]]:
        """Search DuckDuckGo; return seeded results on error or empty response."""
        limit = max_results or self._settings.duckduckgo_max_results
        kl = region or self._settings.duckduckgo_region
        try:
            with httpx.Client(timeout=_REQUEST_TIMEOUT, transport=self._transport) as client:
                response = client.get(
                    SEARCH_ENDPOINT,
                    params={
                        "q": query,
                        "format": "json",
                        "no_html": 1,
                        "skip_disambig": 1,
                        "kl": kl,
                    },
                )
                response.raise_for_status()
                payload = response.json()
        except (httpx.HTTPError, ValueError) as exc:
            logger.info("DuckDuckGo search failed (%s); using seeded results", exc)
            return self.seeded(query, limit)

        results = _parse_payload(payload) if isinstance(payload, dict) else []
        if not results:
            logger.info("DuckDuckGo returned no results; using seeded results")
            return self.seeded(query, limit)
        return results[:limit]

    @staticmethod
    def seeded(query: str, max_results: int) -> list[dict[str, Any]]:
        """Deterministic seeded results (DGFT/CBIC samples with gov.in URLs)."""
        results = []
        for source in SEED_SOURCES:
            results.append(
                {
                    "title": source["title"],
                    "url": source["url"],
                    "snippet": source["snippet"],
                    "publication_date": source["publication_date"],
                    "authority": source["authority"],
                    "seeded": True,
                }
            )
        return results[:max_results]
