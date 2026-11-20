"""RAG retriever: vector similarity over indexed policy clauses, backed by
repository rules, with a seeded clause fallback.

``RagRetriever.index_rules`` reads ``RegulatoryRule`` (+ ``RuleEvidence``)
rows through the repository and upserts an embedding per clause
(``id = rule:<rule_id>:<version>``). ``retrieve`` embeds the query, queries
the vector store, and returns the top-k clauses with ``rule_id`` and
``rule_version``. When the vector store is a no-op / empty (nothing indexed,
nothing reachable), retrieval falls back to the deterministic seeded clauses
so the flow always returns usable citations.
"""

from __future__ import annotations

from typing import Any, Optional, Sequence

from app.hana.repository import Repository
from app.pinecone.client import VectorStore, get_vector_store
from app.pinecone.embeddings import Embedder, LocalHashEmbedder

# Deterministic fallback clauses (mirror the DB seed in app.db.local_store).
SEEDED_CLAUSES: list[dict[str, Any]] = [
    {
        "rule_id": "RULE001",
        "rule_version": "v1",
        "title": "Maintain valid export documentation",
        "clause_reference": "3.2",
        "document_version": "v1",
        "page": 4,
        "excerpt": (
            "Exporters shall maintain valid export documentation for each "
            "shipment."
        ),
        "score": None,
        "seeded": True,
    },
    {
        "rule_id": "RULE002",
        "rule_version": "v1",
        "title": "Retain records for three years",
        "clause_reference": "5.1",
        "document_version": "v1",
        "page": 7,
        "excerpt": (
            "Export documents shall be retained for not less than three "
            "years from the date of export."
        ),
        "score": None,
        "seeded": True,
    },
    {
        "rule_id": "RULE003",
        "rule_version": "v1",
        "title": "Shipping bill filed before departure",
        "clause_reference": "2.4",
        "document_version": "v1",
        "page": 3,
        "excerpt": (
            "The shipping bill shall be filed with customs before the "
            "departure of the export vessel or aircraft."
        ),
        "score": None,
        "seeded": True,
    },
]


class RagRetriever:
    """Top-k policy-clause retrieval combining vector search + repository."""

    def __init__(
        self,
        repository: Optional[Repository] = None,
        embedder: Optional[Embedder] = None,
        vector_store: Optional[VectorStore] = None,
    ) -> None:
        self._repository = repository
        self._embedder: Embedder = embedder or LocalHashEmbedder()
        self._store: VectorStore = vector_store or get_vector_store()

    # ------------------------------------------------------------------
    # Indexing
    # ------------------------------------------------------------------

    def index_rules(self, organisation_id: str) -> int:
        """Embed and upsert every rule clause for the organisation."""
        if self._repository is None:
            return 0
        rules, _total = self._repository.list_regulatory_rules(
            organisation_id, limit=1000, offset=0
        )
        ids: list[str] = []
        vectors: list[list[float]] = []
        metadata: list[dict[str, Any]] = []
        for rule in rules:
            version = getattr(rule, "version_label", None) or "v1"
            text = " ".join(
                part
                for part in (getattr(rule, "title", None), getattr(rule, "obligation", None))
                if part
            )
            if not text.strip():
                continue
            ids.append(f"rule:{rule.rule_id}:{version}")
            vectors.append(self._embedder.embed(text))
            metadata.append(
                {
                    "rule_id": rule.rule_id,
                    "rule_version": version,
                    "title": getattr(rule, "title", None),
                    "jurisdiction": getattr(rule, "jurisdiction", None),
                    "text": text,
                }
            )
        if ids:
            self._store.upsert(ids, vectors, metadata)
        return len(ids)

    # ------------------------------------------------------------------
    # Retrieval
    # ------------------------------------------------------------------

    def retrieve(
        self,
        query: str,
        top_k: int = 5,
        organisation_id: Optional[str] = None,
    ) -> list[dict[str, Any]]:
        """Return top-k clauses (``rule_id`` + ``rule_version`` + excerpt)."""
        vector = self._embedder.embed(query)
        matches = self._query_store(vector, top_k)
        if not matches:
            return SEEDED_CLAUSES[:top_k]

        results: list[dict[str, Any]] = []
        for match in matches:
            metadata = match.get("metadata", {}) or {}
            results.append(
                {
                    "rule_id": metadata.get("rule_id"),
                    "rule_version": metadata.get("rule_version"),
                    "title": metadata.get("title"),
                    "clause_reference": metadata.get("clause_reference"),
                    "excerpt": metadata.get("text"),
                    "score": match.get("score"),
                    "seeded": False,
                }
            )
        return results

    def _query_store(
        self, vector: Sequence[float], k: int
    ) -> list[dict[str, Any]]:
        """Query the vector store, swallowing any backend failure."""
        try:
            matches = self._store.query(vector, k=k)
        except Exception:
            return []
        return [m for m in matches if (m.get("score") or 0.0) > 0.0]
