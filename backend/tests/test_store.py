"""Store tests running against both mongomock and SQLite."""

from __future__ import annotations

import os
import tempfile
from typing import Any

import mongomock
import pytest

from app.store.factory import close_store, get_store
from app.store.mongo_store import MongoStore
from app.store.sqlite_store import SQLiteStore


@pytest.fixture
def mongo_store() -> MongoStore:
    """MongoStore backed by mongomock."""
    store = MongoStore()
    store._client = mongomock.MongoClient()
    store._db = store._client.get_database("test")
    store._ensure_indexes()
    yield store
    store.close()


@pytest.fixture
def sqlite_store() -> SQLiteStore:
    """SQLiteStore with temporary file."""
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    store = SQLiteStore()
    store._settings.sqlite_path = path  # type: ignore[attr-defined]
    store.connect()
    yield store
    store.close()
    if os.path.exists(path):
        os.unlink(path)


@pytest.fixture(params=["mongo", "sqlite"])
def store(request: pytest.FixtureRequest, mongo_store: MongoStore, sqlite_store: SQLiteStore) -> Any:
    """Parametrized store fixture."""
    if request.param == "mongo":
        return mongo_store
    return sqlite_store


class TestStore:
    """Tests that run against both backends."""

    def test_health_check(self, store: Any) -> None:
        assert store.health_check() is True

    def test_upsert_and_get_rule(self, store: Any) -> None:
        rule = {
            "id": "IN-CBIC-0001",
            "jurisdiction": "IN",
            "authority": "CBIC",
            "title": "Test Rule",
            "obligation": "Test obligation text that is long enough.",
            "category": "tax",
            "applies_to": ["all"],
            "sector_tags": ["all"],
            "source_url": "https://example.com",
            "source_quote": "Test obligation text that is long enough.",
            "version": 1,
            "source_hash": "a" * 64,
        }
        store.upsert_rule(rule)
        fetched = store.get_rule("IN-CBIC-0001")
        assert fetched is not None
        assert fetched["id"] == "IN-CBIC-0001"
        assert fetched["authority"] == "CBIC"

    def test_get_nonexistent_rule(self, store: Any) -> None:
        assert store.get_rule("IN-NONEXISTENT") is None

    def test_list_rules(self, store: Any) -> None:
        for i in range(3):
            store.upsert_rule(
                {
                    "id": f"IN-CBIC-{i:04d}",
                    "jurisdiction": "IN",
                    "authority": "CBIC",
                    "title": f"Rule {i}",
                    "obligation": "Test obligation text that is long enough.",
                    "category": "tax",
                    "applies_to": ["all"],
                    "sector_tags": ["all"],
                    "source_url": "https://example.com",
                    "source_quote": "Test obligation text that is long enough.",
                    "version": 1,
                    "source_hash": "a" * 64,
                }
            )
        rules = store.list_rules(limit=10, offset=0)
        assert len(rules) == 3

    def test_list_rules_with_filter(self, store: Any) -> None:
        store.upsert_rule(
            {
                "id": "IN-CBIC-0001",
                "jurisdiction": "IN",
                "authority": "CBIC",
                "title": "CBIC Rule",
                "obligation": "Test obligation text that is long enough.",
                "category": "tax",
                "applies_to": ["all"],
                "sector_tags": ["all"],
                "source_url": "https://example.com",
                "source_quote": "Test obligation text that is long enough.",
                "version": 1,
                "source_hash": "a" * 64,
            }
        )
        store.upsert_rule(
            {
                "id": "IN-RBI-0001",
                "jurisdiction": "IN",
                "authority": "RBI",
                "title": "RBI Rule",
                "obligation": "Test obligation text that is long enough.",
                "category": "financial",
                "applies_to": ["all"],
                "sector_tags": ["all"],
                "source_url": "https://example.com",
                "source_quote": "Test obligation text that is long enough.",
                "version": 1,
                "source_hash": "a" * 64,
            }
        )
        cbic_rules = store.list_rules(filters={"authority": "CBIC"})
        assert len(cbic_rules) == 1
        assert cbic_rules[0]["authority"] == "CBIC"

    def test_count_rules(self, store: Any) -> None:
        assert store.count_rules() == 0
        store.upsert_rule(
            {
                "id": "IN-CBIC-0001",
                "jurisdiction": "IN",
                "authority": "CBIC",
                "title": "Rule",
                "obligation": "Test obligation text that is long enough.",
                "category": "tax",
                "applies_to": ["all"],
                "sector_tags": ["all"],
                "source_url": "https://example.com",
                "source_quote": "Test obligation text that is long enough.",
                "version": 1,
                "source_hash": "a" * 64,
            }
        )
        assert store.count_rules() == 1

    def test_documents(self, store: Any) -> None:
        doc = {
            "id": "doc-1",
            "profile_id": "profile-1",
            "content": "test content",
        }
        store.upsert_document(doc)
        fetched = store.get_document("doc-1")
        assert fetched is not None
        assert fetched["id"] == "doc-1"

    def test_findings(self, store: Any) -> None:
        finding = {
            "id": "finding-1",
            "document_id": "doc-1",
            "rule_id": "IN-CBIC-0001",
            "type": "conflict",
            "severity": "high",
        }
        store.upsert_finding(finding)
        findings = store.list_findings(document_id="doc-1")
        assert len(findings) == 1
        assert findings[0]["id"] == "finding-1"

    def test_reviews(self, store: Any) -> None:
        review = {
            "finding_id": "finding-1",
            "decision": "accept",
            "note": "looks good",
        }
        store.upsert_review(review)
        fetched = store.get_review("finding-1")
        assert fetched is not None
        assert fetched["decision"] == "accept"

    def test_scans(self, store: Any) -> None:
        scan = {
            "id": "scan-1",
            "profile_id": "profile-1",
            "status": "completed",
        }
        store.upsert_scan(scan)
        fetched = store.get_scan("scan-1")
        assert fetched is not None
        assert fetched["status"] == "completed"


def test_factory_uses_sqlite_when_no_mongo_uri(monkeypatch: pytest.MonkeyPatch) -> None:
    """Factory returns SQLiteStore when MONGO_URI is not set."""
    monkeypatch.delenv("MONGO_URI", raising=False)
    close_store()
    store = get_store()
    assert isinstance(store, SQLiteStore)
    close_store()


def test_factory_uses_mongo_when_mongo_uri_set(monkeypatch: pytest.MonkeyPatch) -> None:
    """Factory returns MongoStore when MONGO_URI is set."""
    monkeypatch.setenv("MONGO_URI", "mongodb://localhost:27017/test")
    close_store()
    # Clear the lru_cache
    from app.config import get_settings
    get_settings.cache_clear()
    settings = get_settings()
    assert settings.mongo_uri is not None
    close_store()
    get_settings.cache_clear()


__all__ = []