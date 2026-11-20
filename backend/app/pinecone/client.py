"""Vector stores: a ``VectorStore`` protocol with an import-guarded
``PineconeVectorStore`` and a fully-offline ``InMemoryVectorStore``.

Selection rule (``get_vector_store``): Pinecone is used only when
``PINECONE_API_KEY`` is set *and* the ``pinecone`` package imports
successfully; every other case gets ``InMemoryVectorStore`` (deterministic
cosine similarity over an in-process list).
"""

from __future__ import annotations

import math
from typing import Any, Optional, Protocol, Sequence, runtime_checkable

from app.config import Settings, get_settings


def _pinecone_available() -> bool:
    try:
        import pinecone  # noqa: F401
    except ImportError:
        return False
    return True


@runtime_checkable
class VectorStore(Protocol):
    """Minimal vector-store interface used by the RAG retriever."""

    def upsert(
        self,
        ids: Sequence[str],
        vectors: Sequence[Sequence[float]],
        metadata: Optional[Sequence[dict[str, Any]]] = None,
    ) -> None: ...

    def query(
        self, vector: Sequence[float], k: int = 5
    ) -> list[dict[str, Any]]: ...

    def delete(self, ids: Sequence[str]) -> None: ...


def _cosine(a: Sequence[float], b: Sequence[float]) -> float:
    if len(a) != len(b):
        raise ValueError("vector dimension mismatch")
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (norm_a * norm_b)


class InMemoryVectorStore:
    """Deterministic in-process vector store (offline fallback).

    Stores ``(id, vector, metadata)`` records; ``query`` ranks by cosine
    similarity with ties broken by id so results are deterministic.
    """

    def __init__(self) -> None:
        self._records: list[dict[str, Any]] = []

    def upsert(
        self,
        ids: Sequence[str],
        vectors: Sequence[Sequence[float]],
        metadata: Optional[Sequence[dict[str, Any]]] = None,
    ) -> None:
        for i, record_id in enumerate(ids):
            record = {
                "id": record_id,
                "vector": list(vectors[i]),
                "metadata": dict(metadata[i]) if metadata else {},
            }
            existing = next((r for r in self._records if r["id"] == record_id), None)
            if existing is not None:
                existing.update(record)
            else:
                self._records.append(record)

    def query(self, vector: Sequence[float], k: int = 5) -> list[dict[str, Any]]:
        scored = [
            {
                "id": record["id"],
                "score": _cosine(vector, record["vector"]),
                "metadata": record["metadata"],
            }
            for record in self._records
        ]
        scored.sort(key=lambda match: (-match["score"], match["id"]))
        return scored[:k]

    def delete(self, ids: Sequence[str]) -> None:
        drop = set(ids)
        self._records = [r for r in self._records if r["id"] not in drop]

    def count(self) -> int:
        return len(self._records)


class PineconeVectorStore:
    """Real Pinecone client (import-guarded; requires ``pinecone`` package)."""

    def __init__(self, api_key: str, index_name: str, environment: str) -> None:
        try:
            import pinecone
        except ImportError as exc:  # pragma: no cover - optional heavy dep
            raise RuntimeError(
                "pinecone package is not installed; use InMemoryVectorStore"
            ) from exc
        self._index_name = index_name
        self._client = pinecone.Pinecone(api_key=api_key)
        self._environment = environment

    def _index(self) -> Any:
        return self._client.Index(self._index_name)

    def upsert(
        self,
        ids: Sequence[str],
        vectors: Sequence[Sequence[float]],
        metadata: Optional[Sequence[dict[str, Any]]] = None,
    ) -> None:
        items = [
            {
                "id": record_id,
                "values": list(vector),
                "metadata": dict(metadata[i]) if metadata else {},
            }
            for i, (record_id, vector) in enumerate(zip(ids, vectors))
        ]
        if items:
            self._index().upsert(vectors=items)

    def query(self, vector: Sequence[float], k: int = 5) -> list[dict[str, Any]]:
        response = self._index().query(
            vector=list(vector), top_k=k, include_metadata=True
        )
        matches = []
        for match in response.get("matches", []):
            matches.append(
                {
                    "id": match["id"],
                    "score": float(match.get("score", 0.0)),
                    "metadata": match.get("metadata", {}),
                }
            )
        return matches

    def delete(self, ids: Sequence[str]) -> None:
        if ids:
            self._index().delete(ids=list(ids))


def get_vector_store(settings: Optional[Settings] = None) -> VectorStore:
    """Select the vector store: Pinecone only with a key *and* the package."""
    settings = settings or get_settings()
    if settings.pinecone_api_key and _pinecone_available():
        try:
            return PineconeVectorStore(
                api_key=settings.pinecone_api_key,
                index_name=settings.pinecone_index_name,
                environment=settings.pinecone_environment,
            )
        except Exception:
            pass
    return InMemoryVectorStore()
