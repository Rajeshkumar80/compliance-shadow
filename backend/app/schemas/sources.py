"""Source document schemas (DuckDuckGo-discovered regulatory sources)."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class SourceDocument(BaseModel):
    source_id: str
    source_url: str
    authority: Optional[str] = None
    title: Optional[str] = None
    publication_date: Optional[str] = None
    content_hash: Optional[str] = None
    duckduckgo_query: Optional[str] = None
    created_at: Optional[datetime] = None


class SourceSyncResponse(BaseModel):
    """Returned by POST /sources/sync (202 Accepted)."""

    job_id: str
