"""Reranker: ``BgeReranker`` (real, uses BAAI/bge-reranker-base) and
``LexicalReranker`` (fallback, deterministic).

``BgeReranker`` wraps ``sentence-transformers`` CrossEncoder with the
BAAI/bge-reranker-base model. It is the default reranker for production use.

``LexicalReranker`` reorders candidates by a blend of vector score and token
overlap. Used when the CrossEncoder is unavailable.

``get_reranker()`` selects BgeReranker when sentence-transformers is
importable, else falls back to LexicalReranker.
"""

from __future__ import annotations

import logging
import re
from typing import Any, Optional, Protocol, runtime_checkable

logger = logging.getLogger(__name__)


class Reranker(Protocol):
    """Anything that can rerank candidate clauses."""

    def rerank(self, query: str, candidates: list[dict[str, Any]], top_k: int) -> list[dict[str, Any]]: ...


class BgeReranker:
    """Real reranker using BAAI/bge-reranker-base."""

    def __init__(self) -> None:
        try:
            from sentence_transformers import CrossEncoder
        except ImportError as exc:
            raise RuntimeError(
                "sentence-transformers is not installed; use LexicalReranker"
            ) from exc
        try:
            self._model = CrossEncoder(
                "BAAI/bge-reranker-base", local_files_only=True
            )
        except Exception:
            self._model = CrossEncoder("BAAI/bge-reranker-base")

    def rerank(self, query: str, candidates: list[dict[str, Any]], top_k: int) -> list[dict[str, Any]]:
        if not candidates:
            return []
        pairs = [(query, c.get("excerpt", "") or "") for c in candidates]
        scores = self._model.predict(pairs)
        for c, score in zip(candidates, scores):
            c["rerank_score"] = float(score)
        candidates.sort(key=lambda c: c.get("rerank_score", 0.0), reverse=True)
        return candidates[:top_k]


class LexicalReranker:
    """Fallback reranker: blends vector score with token overlap."""

    def rerank(self, query: str, candidates: list[dict[str, Any]], top_k: int) -> list[dict[str, Any]]:
        query_tokens = set(re.findall(r"[a-z]{3,}", query.lower()))
        for c in candidates:
            text = (c.get("excerpt") or "").lower()
            text_tokens = set(re.findall(r"[a-z]{3,}", text))
            overlap = len(query_tokens & text_tokens) / max(len(query_tokens), 1)
            vector_score = c.get("score") or 0.0
            c["rerank_score"] = 0.7 * vector_score + 0.3 * overlap
        candidates.sort(key=lambda c: c.get("rerank_score", 0.0), reverse=True)
        return candidates[:top_k]


def _cross_encoder_available() -> bool:
    try:
        import sentence_transformers  # noqa: F401
        return True
    except ImportError:
        return False


_cached_reranker: Reranker | None = None


def get_reranker() -> Reranker:
    """Return the best available reranker (singleton-cached).

    Prefers BgeReranker (real, BAAI/bge-reranker-base). Falls back to
    LexicalReranker when sentence-transformers is not installed.
    """
    global _cached_reranker
    if _cached_reranker is not None:
        return _cached_reranker
    if _cross_encoder_available():
        try:
            _cached_reranker = BgeReranker()
            return _cached_reranker
        except Exception as exc:
            logger.warning("BgeReranker failed (%s); using LexicalReranker", exc)
    _cached_reranker = LexicalReranker()
    return _cached_reranker
