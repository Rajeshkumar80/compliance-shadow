"""Store interfaces for MongoDB and SQLite implementations."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Optional


class Store(ABC):
    """Abstract store interface."""

    @abstractmethod
    def connect(self) -> None:
        """Initialize connection."""

    @abstractmethod
    def close(self) -> None:
        """Close connection."""

    @abstractmethod
    def health_check(self) -> bool:
        """Check if store is healthy."""

    # Rules
    @abstractmethod
    def upsert_rule(self, rule: dict[str, Any]) -> None:
        """Insert or update a rule."""

    @abstractmethod
    def get_rule(self, rule_id: str) -> Optional[dict[str, Any]]:
        """Get rule by ID."""

    @abstractmethod
    def list_rules(
        self,
        filters: Optional[dict[str, Any]] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[dict[str, Any]]:
        """List rules with optional filters."""

    @abstractmethod
    def count_rules(self, filters: Optional[dict[str, Any]] = None) -> int:
        """Count rules matching filters."""

    # Documents
    @abstractmethod
    def upsert_document(self, doc: dict[str, Any]) -> None:
        """Insert or update a document."""

    @abstractmethod
    def get_document(self, doc_id: str) -> Optional[dict[str, Any]]:
        """Get document by ID."""

    # Findings
    @abstractmethod
    def upsert_finding(self, finding: dict[str, Any]) -> None:
        """Insert or update a finding."""

    @abstractmethod
    def list_findings(
        self,
        document_id: Optional[str] = None,
        scan_id: Optional[str] = None,
    ) -> list[dict[str, Any]]:
        """List findings."""

    # Reviews
    @abstractmethod
    def upsert_review(self, review: dict[str, Any]) -> None:
        """Insert or update a review."""

    @abstractmethod
    def get_review(self, finding_id: str) -> Optional[dict[str, Any]]:
        """Get review for a finding."""

    # Scans
    @abstractmethod
    def upsert_scan(self, scan: dict[str, Any]) -> None:
        """Insert or update a scan."""

    @abstractmethod
    def get_scan(self, scan_id: str) -> Optional[dict[str, Any]]:
        """Get scan by ID."""


__all__ = ["Store"]