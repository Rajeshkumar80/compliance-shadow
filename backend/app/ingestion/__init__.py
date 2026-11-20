"""Ingestion subsystem: DuckDuckGo source discovery, document fetching, sync."""

from app.ingestion.duckduckgo import DuckDuckGoClient
from app.ingestion.document_fetch import FetchedDocument, fetch_url, redact_secrets
from app.ingestion.source_sync import sync_sources

__all__ = [
    "DuckDuckGoClient",
    "FetchedDocument",
    "fetch_url",
    "redact_secrets",
    "sync_sources",
]
