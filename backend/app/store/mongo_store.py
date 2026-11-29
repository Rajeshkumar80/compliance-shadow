"""MongoDB store implementation."""

from __future__ import annotations

from typing import Any, Optional

from pymongo.collection import Collection
from pymongo.database import Database

from app.config import get_settings
from app.repository.mongo_client import (
    close_client,
    ensure_mongo_indexes,
    get_client,
    get_db,
)
from app.store.interfaces import Store


class MongoStore(Store):
    """MongoDB-backed store."""

    def __init__(self) -> None:
        self._settings = get_settings()
        self._client: Optional[Any] = None
        self._db: Optional[Database] = None

    def connect(self) -> None:
        if self._client is None:
            self._client = get_client()
            self._db = get_db()
            if self._db is not None:
                ensure_mongo_indexes(self._db)

    def _ensure_indexes(self) -> None:
        if self._db is None:
            return
        ensure_mongo_indexes(self._db)

    def close(self) -> None:
        close_client()
        self._client = None
        self._db = None

    def health_check(self) -> bool:
        try:
            if self._client is None:
                return False
            self._client.admin.command("ping")
            return True
        except Exception:
            return False

    def _col(self, name: str) -> Collection:
        assert self._db is not None, "Store not connected"
        return self._db[name]

    # Rules
    def upsert_rule(self, rule: dict[str, Any]) -> None:
        doc = dict(rule)
        doc.setdefault("rule_id", doc["id"])
        self._col("rules").update_one({"id": doc["id"]}, {"$set": doc}, upsert=True)

    def get_rule(self, rule_id: str) -> Optional[dict[str, Any]]:
        doc = self._col("rules").find_one({"id": rule_id}, {"_id": 0})
        return doc

    def list_rules(
        self,
        filters: Optional[dict[str, Any]] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[dict[str, Any]]:
        query = filters or {}
        cursor = self._col("rules").find(query, {"_id": 0}).skip(offset).limit(limit)
        return list(cursor)

    def count_rules(self, filters: Optional[dict[str, Any]] = None) -> int:
        query = filters or {}
        return self._col("rules").count_documents(query)

    # Documents
    def upsert_document(self, doc: dict[str, Any]) -> None:
        self._col("documents").update_one({"id": doc["id"]}, {"$set": doc}, upsert=True)

    def get_document(self, doc_id: str) -> Optional[dict[str, Any]]:
        return self._col("documents").find_one({"id": doc_id}, {"_id": 0})

    # Findings
    def upsert_finding(self, finding: dict[str, Any]) -> None:
        self._col("findings").update_one(
            {"id": finding["id"]}, {"$set": finding}, upsert=True
        )

    def list_findings(
        self,
        document_id: Optional[str] = None,
        scan_id: Optional[str] = None,
    ) -> list[dict[str, Any]]:
        query: dict[str, Any] = {}
        if document_id:
            query["document_id"] = document_id
        if scan_id:
            query["scan_id"] = scan_id
        return list(self._col("findings").find(query, {"_id": 0}))

    # Reviews
    def upsert_review(self, review: dict[str, Any]) -> None:
        self._col("reviews").update_one(
            {"finding_id": review["finding_id"]}, {"$set": review}, upsert=True
        )

    def get_review(self, finding_id: str) -> Optional[dict[str, Any]]:
        return self._col("reviews").find_one({"finding_id": finding_id}, {"_id": 0})

    # Scans
    def upsert_scan(self, scan: dict[str, Any]) -> None:
        self._col("scans").update_one({"id": scan["id"]}, {"$set": scan}, upsert=True)

    def get_scan(self, scan_id: str) -> Optional[dict[str, Any]]:
        return self._col("scans").find_one({"id": scan_id}, {"_id": 0})


__all__ = ["MongoStore"]