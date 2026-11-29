"""Repository factory.

Returns the correct ``Repository`` implementation based on ``DATA_BACKEND``:

- ``"local"`` (default) → :class:`~app.repository.local_repository.LocalRepository`
  backed by SQLAlchemy / SQLite. No external services required.
- ``"mongo"`` → :class:`~app.db.mongo_repository.SyncMongoRepository`
  backed by MongoDB via Motor. Requires MONGO_URI; an unreachable MongoDB is
  logged once and the request falls back to SQLite instead of failing.
  deferred behind this interface and will be unlocked in a future phase.

The ``get_repository`` FastAPI dependency calls this factory and returns a
repository bound to the current request's database session.
"""

from __future__ import annotations

import logging
import threading
from typing import TYPE_CHECKING, Optional

from fastapi import Depends

from app.config import Settings, get_settings
from app.db.local_store import get_db
from app.repository.repository import Repository

if TYPE_CHECKING:
    from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)

_mongo_repository: Optional[Repository] = None
_mongo_unavailable = False
_mongo_lock = threading.Lock()


def get_mongo_repository(settings: Settings) -> Optional[Repository]:
    """Return the shared Mongo repository, or ``None`` when unreachable.

    The connection is probed once; later requests reuse the same background
    event loop and Motor client. A failure is logged and never retried, so a
    missing MongoDB degrades to SQLite instead of adding a timeout per request.
    """
    global _mongo_repository, _mongo_unavailable
    if _mongo_unavailable or not settings.mongo_uri:
        return None
    if _mongo_repository is not None:
        return _mongo_repository
    with _mongo_lock:
        if _mongo_repository is not None:
            return _mongo_repository
        if _mongo_unavailable:
            return None
        try:
            from app.db.mongo_repository import SyncMongoRepository

            repository = SyncMongoRepository(settings.mongo_uri)
            repository.ping()
            _mongo_repository = repository
            logger.info("data backend: mongo")
            return repository
        except Exception as exc:  # noqa: BLE001 - fallback is the contract
            _mongo_unavailable = True
            logger.warning(
                "MongoDB unavailable (%s); falling back to SQLite", exc
            )
            return None


def create_worker_repository() -> Repository:
    """Repository for background jobs (no FastAPI request session)."""
    settings = get_settings()
    if settings.data_backend.lower() == "mongo":
        repository = get_mongo_repository(settings)
        if repository is not None:
            return repository

    from app.db import local_store
    from app.repository.local_repository import LocalRepository

    return LocalRepository(session=local_store.SessionLocal())


def get_repository(
    settings: Settings = Depends(get_settings),
    db: "Session" = Depends(get_db),
) -> Repository:
    """FastAPI dependency — yields a ``Repository`` for the current request."""
    backend = settings.data_backend.lower()
    if backend == "mongo":
        repository = get_mongo_repository(settings)
        if repository is not None:
            return repository
        logger.warning("data backend: sqlite (fallback)")
    elif backend != "local":
        raise NotImplementedError(
            f"Backend {backend!r} not supported. Use 'local' or 'mongo'."
        )

    from app.repository.local_repository import LocalRepository

    return LocalRepository(session=db)


__all__ = [
    "create_worker_repository",
    "get_mongo_repository",
    "get_repository",
]
