"""Store factory: picks MongoDB when MONGO_URI is set, else SQLite."""

from __future__ import annotations

import logging

from app.config import get_settings
from app.repository.mongo_client import ping_mongo
from app.store.interfaces import Store
from app.store.mongo_store import MongoStore
from app.store.sqlite_store import SQLiteStore

logger = logging.getLogger(__name__)

_store_instance: Store | None = None
_active_mode: str = "sqlite (dev-only)"


def get_store_mode() -> str:
    """Return active storage backend label."""
    settings = get_settings()
    if not settings.mongo_uri:
        return "sqlite (dev-only)"
    return _active_mode if _store_instance is not None else "mongodb"


def get_store() -> Store:
    """Return the configured store instance (singleton)."""
    global _store_instance, _active_mode
    if _store_instance is not None:
        return _store_instance

    settings = get_settings()
    if settings.mongo_uri:
        ok, detail = ping_mongo()
        if ok:
            logger.info("MongoDB connected: %s", detail)
            _store_instance = MongoStore()
            _active_mode = "mongodb"
        else:
            logger.warning("MongoDB unreachable (%s); using SQLite (dev-only fallback).", detail)
            _store_instance = SQLiteStore()
            _active_mode = "sqlite (dev-only)"
    else:
        logger.warning("MONGO_URI is unset; using SQLite store (dev-only fallback).")
        _store_instance = SQLiteStore()
        _active_mode = "sqlite (dev-only)"

    _store_instance.connect()
    return _store_instance


def close_store() -> None:
    """Close the store connection."""
    global _store_instance
    if _store_instance is not None:
        _store_instance.close()
        _store_instance = None


__all__ = ["get_store", "get_store_mode", "close_store"]