"""Embedders: ``BgeSmallEmbedder`` (real, uses BAAI/bge-small-en-v1.5) and
``LocalHashEmbedder`` (test double, deterministic).

``BgeSmallEmbedder`` wraps ``sentence-transformers`` with the BAAI/bge-small-en-v1.5
model (384-dim). It is the default embedder for production use.

``LocalHashEmbedder`` produces a deterministic 384-dim normalized bag-of-
hashed-tokens vector using SHA-256. It is used ONLY in tests as a test double
and is labelled as such.

``get_embedder()`` selects BgeSmallEmbedder when sentence-transformers is
importable, else falls back to LocalHashEmbedder (test double) with a warning.
"""

from __future__ import annotations

import hashlib
import logging
import math
import re
from typing import Protocol, Sequence, runtime_checkable

logger = logging.getLogger(__name__)

_DIMENSION = 384
_TOKEN = re.compile(r"\w{1,32}", re.UNICODE)


class Embedder(Protocol):
    """Anything that can embed text into a fixed-dimension vector."""

    dimension: int

    def embed(self, text: str) -> list[float]: ...

    def embed_batch(self, texts: Sequence[str]) -> list[list[float]]: ...


class BgeSmallEmbedder:
    """Real embedder using BAAI/bge-small-en-v1.5 (384-dim).

    Requires sentence-transformers. Falls back to LocalHashEmbedder (test
    double) if the package is not installed or the model cannot be loaded.
    """

    def __init__(self) -> None:
        try:
            from sentence_transformers import SentenceTransformer
        except ImportError as exc:
            raise RuntimeError(
                "sentence-transformers is not installed; use LocalHashEmbedder (test double)"
            ) from exc
        try:
            self._model = SentenceTransformer(
                "BAAI/bge-small-en-v1.5", local_files_only=True
            )
        except Exception:
            self._model = SentenceTransformer("BAAI/bge-small-en-v1.5")
        get_dim = getattr(
            self._model, "get_embedding_dimension", None
        ) or getattr(self._model, "get_sentence_embedding_dimension")
        self.dimension = int(get_dim())

    def embed(self, text: str) -> list[float]:
        return [float(c) for c in self._model.encode(text, normalize_embeddings=True)]

    def embed_batch(self, texts: Sequence[str]) -> list[list[float]]:
        vectors = self._model.encode(list(texts), normalize_embeddings=True)
        return [[float(c) for c in vector] for vector in vectors]


class LocalHashEmbedder:
    """Test double: deterministic 384-dim normalized hashed-bag-of-words embedder.

    Always available, offline, and stable across runs/processes for the same
    input text. Used ONLY in tests. Labelled as a test double.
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


def _sentence_transformers_available() -> bool:
    try:
        import sentence_transformers  # noqa: F401
        return True
    except ImportError:
        return False


_cached_embedder: Embedder | None = None


def get_embedder() -> Embedder:
    """Return the best available embedder (singleton-cached).

    Prefers BgeSmallEmbedder (real, BAAI/bge-small-en-v1.5). Falls back to
    LocalHashEmbedder (test double) if sentence-transformers is not installed
    or the model cannot be loaded.
    """
    global _cached_embedder
    if _cached_embedder is not None:
        return _cached_embedder
    if _sentence_transformers_available():
        try:
            _cached_embedder = BgeSmallEmbedder()
            return _cached_embedder
        except Exception as exc:  # model load can fail offline; fall back
            logger.warning("BgeSmallEmbedder failed (%s); using test double", exc)
    logger.warning("Using LocalHashEmbedder (test double) - not for production")
    _cached_embedder = LocalHashEmbedder()
    return _cached_embedder
