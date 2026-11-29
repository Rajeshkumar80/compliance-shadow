"""Source sync orchestration.

``sync_sources`` runs the configured DuckDuckGo queries, fetches each
discovered document, and stores a ``SourceDocument`` plus a first
``DocumentVersion`` through the repository. It is designed to run as a
FastAPI ``BackgroundTask`` (synchronous, returns a count). With no network
the DuckDuckGo client and document fetcher both degrade to seeded data, so
the sync completes offline and deterministically.
"""

from __future__ import annotations

import hashlib
import logging
from datetime import datetime
from typing import Any, Optional

from app.config import Settings, get_settings
from app.repository.repository import Repository
from app.ingestion.document_fetch import fetch_url
from app.ingestion.duckduckgo import DuckDuckGoClient

logger = logging.getLogger(__name__)

# Queries run by default on each sync.
DEFAULT_QUERIES = [
    "DGFT export policy notification",
    "CBIC customs circular",
    "DGFT trade notice",
]


def sync_sources(
    repository: Repository,
    settings: Optional[Settings] = None,
    organisation_id: str = "ORG001",
    queries: Optional[list[str]] = None,
    fetcher: Any = fetch_url,
    client: Optional[DuckDuckGoClient] = None,
) -> int:
    """Run configured queries; store SourceDocument + DocumentVersion rows.

    Returns the number of documents stored (seeded or live).
    """
    settings = settings or get_settings()
    client = client or DuckDuckGoClient(settings=settings)
    count = 0

    for query in queries or DEFAULT_QUERIES:
        for result in client.search(query):
            fetched = fetcher(result["url"])
            content_hash = "sha256:" + hashlib.sha256(
                fetched.text.encode("utf-8")
            ).hexdigest()

            document = repository.create_source_document(
                organisation_id,
                {
                    "source_url": result["url"],
                    "authority": result.get("authority"),
                    "title": result.get("title"),
                    "publication_date": result.get("publication_date"),
                    "content_hash": content_hash,
                    "duckduckgo_query": query,
                },
            )
            repository.create_document_version(
                organisation_id,
                document.source_id,
                {
                    "version_label": "v1",
                    "retrieval_timestamp": datetime.utcnow(),
                    "extraction_status": "complete",
                },
            )
            count += 1
            logger.debug("synced source %s from query %r", result["url"], query)

    return count
