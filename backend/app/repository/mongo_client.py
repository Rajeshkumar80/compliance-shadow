"""Single MongoDB client factory, index bootstrap, and rule seeder.

Nothing else in the codebase should instantiate ``pymongo.MongoClient``.
Reads ``MONGO_URI`` and ``MONGO_DB`` (default ``compliance_shadow``) from env / ``.env``
via ``get_settings()``, and masks credentials in all log output.
"""

from __future__ import annotations

import json
import logging
import re
from pathlib import Path
from typing import Any, Optional

from pymongo import ASCENDING, MongoClient
from pymongo.database import Database

from app.config import get_settings

logger = logging.getLogger(__name__)

_client: Optional[MongoClient] = None
_DEFAULT_REG_DIR = Path(__file__).resolve().parents[3] / "rules" / "regulations"


def mask_mongo_uri(uri: Optional[str]) -> str:
    """Return a log-safe URI like ``mongodb+srv://***@host`` without credentials."""
    if not uri:
        return "<unset>"
    match = re.match(r"^([a-zA-Z0-9+.-]+://)(?:[^@/]+@)?([^/?]+)", uri.strip())
    if not match:
        return "<masked>"
    scheme, host = match.groups()
    return f"{scheme}***@{host}"


def get_client() -> Optional[MongoClient]:
    """Return the singleton ``MongoClient`` if ``MONGO_URI`` is configured, else ``None``."""
    global _client
    if _client is not None:
        return _client

    settings = get_settings()
    if not settings.mongo_uri:
        logger.warning("MONGO_URI is unset; using SQLite (dev-only).")
        return None

    _client = MongoClient(
        settings.mongo_uri,
        serverSelectionTimeoutMS=5000,
        tz_aware=True,
        retryWrites=True,
    )
    return _client


def get_db() -> Optional[Database]:
    """Return the configured MongoDB database, or ``None`` when ``MONGO_URI`` is unset."""
    client = get_client()
    if client is None:
        return None
    settings = get_settings()
    return client[settings.mongo_db]


def close_client() -> None:
    """Close and reset the singleton ``MongoClient``."""
    global _client
    if _client is not None:
        _client.close()
        _client = None


def ping_mongo() -> tuple[bool, str]:
    """Ping MongoDB with a 5-second timeout. Returns ``(ok, detail)`` without leaking URI."""
    settings = get_settings()
    if not settings.mongo_uri:
        return False, "MONGO_URI is unset (dev-only SQLite fallback)"
    try:
        client = get_client()
        assert client is not None
        client.admin.command("ping")
        return True, f"Connected to {mask_mongo_uri(settings.mongo_uri)}"
    except Exception as exc:  # noqa: BLE001
        return False, f"{type(exc).__name__}: {exc} ({mask_mongo_uri(settings.mongo_uri)})"


def ensure_mongo_indexes(db: Database) -> dict[str, list[str]]:
    """Create all required collection indexes idempotently."""
    created: dict[str, list[str]] = {}

    created["rules"] = [
        db["rules"].create_index([("rule_id", ASCENDING)], unique=True),
        db["rules"].create_index([("authority", ASCENDING), ("category", ASCENDING)]),
        db["rules"].create_index([("applies_to", ASCENDING)]),
    ]
    created["documents"] = [
        db["documents"].create_index([("document_id", ASCENDING)], unique=True),
    ]
    created["findings"] = [
        db["findings"].create_index([("document_id", ASCENDING), ("status", ASCENDING)]),
    ]
    created["reviews"] = [
        db["reviews"].create_index([("finding_id", ASCENDING)]),
    ]
    created["runs"] = [
        db["runs"].create_index([("run_id", ASCENDING)], unique=True),
    ]
    created["regulatory_limits"] = [
        db["regulatory_limits"].create_index([("limit_id", ASCENDING)], unique=True),
        db["regulatory_limits"].create_index([("authority", ASCENDING), ("metric", ASCENDING)]),
    ]
    return created


def seed_rules_to_mongo(
    db: Database, reg_dir: Optional[Path] = None
) -> dict[str, int]:
    """Idempotently upsert regulation rules from ``rules/regulations/*.json`` by ``rule_id``."""
    directory = reg_dir or _DEFAULT_REG_DIR
    inserted = 0
    updated = 0
    skipped = 0

    for json_file in sorted(directory.glob("*.json")):
        if json_file.name.startswith("_"):
            continue
        try:
            data = json.loads(json_file.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            skipped += 1
            continue
        if not isinstance(data, list):
            continue

        for item in data:
            if not isinstance(item, dict):
                skipped += 1
                continue
            rule_id = item.get("rule_id") or item.get("id")
            if not rule_id:
                skipped += 1
                continue
            doc = dict(item)
            doc["rule_id"] = rule_id
            doc.setdefault("id", rule_id)
            res = db["rules"].update_one(
                {"rule_id": rule_id},
                {"$set": doc},
                upsert=True,
            )
            if res.upserted_id is not None:
                inserted += 1
            elif res.modified_count > 0:
                updated += 1

    return {
        "inserted": inserted,
        "updated": updated,
        "skipped": skipped,
        "total_in_collection": db["rules"].count_documents({}),
    }


__all__ = [
    "close_client",
    "ensure_mongo_indexes",
    "get_client",
    "get_db",
    "mask_mongo_uri",
    "ping_mongo",
    "seed_rules_to_mongo",
]
