"""SQLite store implementation (dev fallback)."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any, Optional

from app.config import get_settings
from app.store.interfaces import Store


class SQLiteStore(Store):
    """SQLite-backed store for local development."""

    def __init__(self) -> None:
        self._settings = get_settings()
        self._conn: Optional[sqlite3.Connection] = None
        self._db_path = Path(self._settings.sqlite_path)

    def connect(self) -> None:
        if self._conn is None:
            self._db_path.parent.mkdir(parents=True, exist_ok=True)
            self._conn = sqlite3.connect(str(self._db_path), check_same_thread=False)
            self._conn.row_factory = sqlite3.Row
            self._init_schema()

    def _init_schema(self) -> None:
        assert self._conn is not None
        cur = self._conn.cursor()
        cur.executescript(
            """
            CREATE TABLE IF NOT EXISTS rules (
                id TEXT PRIMARY KEY,
                data TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_rules_authority ON rules (json_extract(data, '$.authority'));
            CREATE INDEX IF NOT EXISTS idx_rules_category ON rules (json_extract(data, '$.category'));

            CREATE TABLE IF NOT EXISTS documents (
                id TEXT PRIMARY KEY,
                data TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_documents_profile ON documents (json_extract(data, '$.profile_id'));

            CREATE TABLE IF NOT EXISTS findings (
                id TEXT PRIMARY KEY,
                data TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_findings_doc ON findings (json_extract(data, '$.document_id'));
            CREATE INDEX IF NOT EXISTS idx_findings_scan ON findings (json_extract(data, '$.scan_id'));
            CREATE INDEX IF NOT EXISTS idx_findings_rule ON findings (json_extract(data, '$.rule_id'));

            CREATE TABLE IF NOT EXISTS reviews (
                finding_id TEXT PRIMARY KEY,
                data TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS scans (
                id TEXT PRIMARY KEY,
                data TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_scans_profile ON scans (json_extract(data, '$.profile_id'));
            """
        )
        self._conn.commit()

    def close(self) -> None:
        if self._conn is not None:
            self._conn.close()
            self._conn = None

    def health_check(self) -> bool:
        try:
            if self._conn is None:
                return False
            self._conn.execute("SELECT 1")
            return True
        except Exception:
            return False

    def _row_to_dict(self, row: sqlite3.Row) -> dict[str, Any]:
        return json.loads(row["data"])

    # Rules
    def upsert_rule(self, rule: dict[str, Any]) -> None:
        assert self._conn is not None
        self._conn.execute(
            "INSERT OR REPLACE INTO rules (id, data) VALUES (?, ?)",
            (rule["id"], json.dumps(rule)),
        )
        self._conn.commit()

    def get_rule(self, rule_id: str) -> Optional[dict[str, Any]]:
        assert self._conn is not None
        row = self._conn.execute(
            "SELECT data FROM rules WHERE id = ?", (rule_id,)
        ).fetchone()
        return self._row_to_dict(row) if row else None

    def list_rules(
        self,
        filters: Optional[dict[str, Any]] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[dict[str, Any]]:
        assert self._conn is not None
        query = "SELECT data FROM rules"
        params: list[Any] = []
        if filters:
            clauses = []
            for key, value in filters.items():
                clauses.append(f"json_extract(data, '$.{key}') = ?")
                params.append(value)
            if clauses:
                query += " WHERE " + " AND ".join(clauses)
        query += " LIMIT ? OFFSET ?"
        params.extend([limit, offset])
        rows = self._conn.execute(query, params).fetchall()
        return [self._row_to_dict(r) for r in rows]

    def count_rules(self, filters: Optional[dict[str, Any]] = None) -> int:
        assert self._conn is not None
        query = "SELECT COUNT(*) FROM rules"
        params: list[Any] = []
        if filters:
            clauses = []
            for key, value in filters.items():
                clauses.append(f"json_extract(data, '$.{key}') = ?")
                params.append(value)
            if clauses:
                query += " WHERE " + " AND ".join(clauses)
        row = self._conn.execute(query, params).fetchone()
        return row[0] if row else 0

    # Documents
    def upsert_document(self, doc: dict[str, Any]) -> None:
        assert self._conn is not None
        self._conn.execute(
            "INSERT OR REPLACE INTO documents (id, data) VALUES (?, ?)",
            (doc["id"], json.dumps(doc)),
        )
        self._conn.commit()

    def get_document(self, doc_id: str) -> Optional[dict[str, Any]]:
        assert self._conn is not None
        row = self._conn.execute(
            "SELECT data FROM documents WHERE id = ?", (doc_id,)
        ).fetchone()
        return self._row_to_dict(row) if row else None

    # Findings
    def upsert_finding(self, finding: dict[str, Any]) -> None:
        assert self._conn is not None
        self._conn.execute(
            "INSERT OR REPLACE INTO findings (id, data) VALUES (?, ?)",
            (finding["id"], json.dumps(finding)),
        )
        self._conn.commit()

    def list_findings(
        self,
        document_id: Optional[str] = None,
        scan_id: Optional[str] = None,
    ) -> list[dict[str, Any]]:
        assert self._conn is not None
        query = "SELECT data FROM findings"
        params: list[Any] = []
        clauses = []
        if document_id:
            clauses.append("json_extract(data, '$.document_id') = ?")
            params.append(document_id)
        if scan_id:
            clauses.append("json_extract(data, '$.scan_id') = ?")
            params.append(scan_id)
        if clauses:
            query += " WHERE " + " AND ".join(clauses)
        rows = self._conn.execute(query, params).fetchall()
        return [self._row_to_dict(r) for r in rows]

    # Reviews
    def upsert_review(self, review: dict[str, Any]) -> None:
        assert self._conn is not None
        self._conn.execute(
            "INSERT OR REPLACE INTO reviews (finding_id, data) VALUES (?, ?)",
            (review["finding_id"], json.dumps(review)),
        )
        self._conn.commit()

    def get_review(self, finding_id: str) -> Optional[dict[str, Any]]:
        assert self._conn is not None
        row = self._conn.execute(
            "SELECT data FROM reviews WHERE finding_id = ?", (finding_id,)
        ).fetchone()
        return self._row_to_dict(row) if row else None

    # Scans
    def upsert_scan(self, scan: dict[str, Any]) -> None:
        assert self._conn is not None
        self._conn.execute(
            "INSERT OR REPLACE INTO scans (id, data) VALUES (?, ?)",
            (scan["id"], json.dumps(scan)),
        )
        self._conn.commit()

    def get_scan(self, scan_id: str) -> Optional[dict[str, Any]]:
        assert self._conn is not None
        row = self._conn.execute(
            "SELECT data FROM scans WHERE id = ?", (scan_id,)
        ).fetchone()
        return self._row_to_dict(row) if row else None


__all__ = ["SQLiteStore"]