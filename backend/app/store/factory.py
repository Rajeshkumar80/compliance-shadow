"""Store factory: picks MongoDB when MONGO_URI is set, else SQLite."""

from __future__ import annotations

import logging

from app.config import get_settings
from app.store.interfaces import Store
from app.store.mongo_store import MongoStore
from app.store.sqlite_store import SQLiteStore

logger = logging.getLogger(__name__)

_store_instance: Store | None = None


def get_store_mode() -> str:
    """Return active storage backend label."""
    settings = get_settings()
    return "mongodb" if settings.mongo_uri else "sqlite (dev-only)"


def get_store() -> Store:
    """Return the configured store instance (singleton)."""
    global _store_instance
    if _store_instance is not None:
        return _store_instance

    settings = get_settings()
    if settings.mongo_uri:
        _store_instance = MongoStore()
    else:
        logger.warning("MONGO_URI is unset; using SQLite store (dev-only fallback).")
        _store_instance = SQLiteStore()

    _store_instance.connect()
    return _store_instance


def close_store() -> None:
    """Close the store connection."""
    global _store_instance
    if _store_instance is not None:
        _store_instance.close()
        _store_instance = None


__all__ = ["get_store", "get_store_mode", "close_store"]