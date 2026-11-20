"""Embedders: ``LocalHashEmbedder`` (always available, deterministic) and an
import-guarded ``SentenceTransformersEmbedder``.

``LocalHashEmbedder`` produces a deterministic 384-dim normalized bag-of-
hashed-tokens vector using SHA-256, so identical text always yields the
identical vector with no model download and no network.

``SentenceTransformersEmbedder`` wraps ``sentence-transformers`` and is only
usable when that (heavy, optional) package imports successfully; it is never
required and is excluded from backend requirements.

``get_embedder()`` selects sentence-transformers when importable, else the
local hash embedder.
"""

from __future__ import annotations

import hashlib
import math
import re
from typing import Protocol, Sequence, runtime_checkable

_DIMENSION = 384
_TOKEN = re.compile(r"\w{1,32}", re.UNICODE)


def _sentence_transformers_available() -> bool:
    try:
        import sentence_transformers  # noqa: F401
    except ImportError:
        return False
    return True


@runtime_checkable
class Embedder(Protocol):
    """Anything that can embed text into a fixed-dimension vector."""

    dimension: int

    def embed(self, text: str) -> list[float]: ...

    def embed_batch(self, texts: Sequence[str]) -> list[list[float]]: ...


class LocalHashEmbedder:
    """Deterministic 384-dim normalized hashed-bag-of-words embedder.

    Always available, offline, and stable across runs/processes for the same
    input text.
    """

    dimension: int = _DIMENSION

    def embed(self, text: str) -> list[float]:
        vector = [0.0] * _DIMENSION
        for token in _TOKEN.findall(text.lower()):
            digest = hashlib.sha256(token.encode("utf-8")).digest()
            index = int.from_bytes(digest[:4], "big") % _DIMENSION
            vector[index] += 1.0
            bigram_index = int.from_bytes(digest[4:8], "big") % _DIMENSION
            vector[bigram_index] += 0.5
        norm = math.sqrt(sum(component * component for component in vector))
        if norm > 0.0:
            vector = [component / norm for component in vector]
        return vector

    def embed_batch(self, texts: Sequence[str]) -> list[list[float]]:
        return [self.embed(text) for text in texts]


class SentenceTransformersEmbedder:
    """Optional sentence-transformers embedder (import-guarded).

    Raises ``RuntimeError`` at construction when the package is not installed,
    so callers must select it only via :func:`get_embedder`.
    """

    def __init__(self, model_name: str = "all-MiniLM-L6-v2") -> None:
        try:
            from sentence_transformers import SentenceTransformer
        except ImportError as exc:  # pragma: no cover - optional heavy dep
            raise RuntimeError(
                "sentence-transformers is not installed; use LocalHashEmbedder"
            ) from exc
        self._model = SentenceTransformer(model_name)
        self.dimension = int(self._model.get_sentence_embedding_dimension())

    def embed(self, text: str) -> list[float]:
        return [float(component) for component in self._model.encode(text, normalize_embeddings=True)]

    def embed_batch(self, texts: Sequence[str]) -> list[list[float]]:
        vectors = self._model.encode(list(texts), normalize_embeddings=True)
        return [[float(c) for c in vector] for vector in vectors]


def get_embedder() -> Embedder:
    """Return the best available embedder (no network at selection time)."""
    if _sentence_transformers_available():
        try:
            return SentenceTransformersEmbedder()
        except Exception:  # model load can fail offline; fall back
            pass
    return LocalHashEmbedder()
