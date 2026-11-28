"""MongoDB store implementation."""

from __future__ import annotations

from typing import Any, Optional

from pymongo import MongoClient
from pymongo.collection import Collection
from pymongo.database import Database

from app.config import get_settings
from app.store.interfaces import Store


class MongoStore(Store):
    """MongoDB-backed store."""

    def __init__(self) -> None:
        self._settings = get_settings()
        self._client: Optional[MongoClient] = None
        self._db: Optional[Database] = None

    def connect(self) -> None:
        if self._client is None:
            self._client = MongoClient(self._settings.mongo_uri)
            self._db = self._client.get_default_database()
            self._ensure_indexes()

    def _ensure_indexes(self) -> None:
        if self._db is None:
            return
        # Rules indexes
        rules: Collection = self._db["rules"]
        rules.create_index("id", unique=True)
        rules.create_index("authority")
        rules.create_index("category")
        rules.create_index("applies_to")
        rules.create_index("sector_tags")
        # Documents indexes
        docs: Collection = self._db["documents"]
        docs.create_index("id", unique=True)
        docs.create_index("profile_id")
        # Findings indexes
        findings: Collection = self._db["findings"]
        findings.create_index("id", unique=True)
        findings.create_index("document_id")
        findings.create_index("scan_id")
        findings.create_index("rule_id")
        # Reviews indexes
        reviews: Collection = self._db["reviews"]
        reviews.create_index("finding_id", unique=True)
        # Scans indexes
        scans: Collection = self._db["scans"]
        scans.create_index("id", unique=True)
        scans.create_index("profile_id")

    def close(self) -> None:
        if self._client is not None:
            self._client.close()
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
        self._col("rules").update_one({"id": rule["id"]}, {"$set": rule}, upsert=True)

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