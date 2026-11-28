"""Vector store interface and implementations."""

from __future__ import annotations

import hashlib
import os
from abc import ABC, abstractmethod
from typing import Any, Optional

from app.config import get_settings


class VectorStore(ABC):
    """Abstract vector store interface."""

    @abstractmethod
    def upsert(self, id: str, text: str, metadata: dict[str, Any]) -> None:
        """Insert or update a vector."""

    @abstractmethod
    def query(
        self, text: str, k: int = 10, filters: Optional[dict[str, Any]] = None
    ) -> list[dict[str, Any]]:
        """Query top-k similar vectors."""

    @abstractmethod
    def delete(self, id: str) -> None:
        """Delete a vector by ID."""

    @abstractmethod
    def close(self) -> None:
        """Close the store."""


class _TestEmbedder:
    """Deterministic test embedder using hash-based vectors."""

    _DIM = 384

    def embed(self, texts: list[str]) -> list[list[float]]:
        vectors = []
        for text in texts:
            h = hashlib.sha256(text.encode()).digest()
            vec = [float(b) / 255.0 for b in h]
            if len(vec) < self._DIM:
                vec = vec + [0.0] * (self._DIM - len(vec))
            else:
                vec = vec[: self._DIM]
            vectors.append(vec)
        return vectors

    def embed_query(self, text: str) -> list[float]:
        return self.embed([text])[0]


class _HashEmbeddingFunction:
    """ChromaDB embedding function using deterministic hash embedder."""

    def __init__(self) -> None:
        self._embedder = _TestEmbedder()

    def __call__(self, input: list[str]) -> list[list[float]]:
        return self._embedder.embed(input)

    def embed_query(self, input: str | list[str]) -> list[list[float]]:
        if isinstance(input, list):
            return self._embedder.embed(input)
        return [self._embedder.embed_query(input)]

    def name(self) -> str:
        return "hash"

    def is_legacy(self) -> bool:
        return True


class ChromaStore(VectorStore):
    """ChromaDB local persistent vector store with hash embedder fallback."""

    def __init__(self, path: Optional[str] = None) -> None:
        settings = get_settings()
        self._path = path or settings.chroma_path
        self._client = None
        self._collection = None
        self._test_mode = os.getenv("PYTEST_CURRENT_TEST") is not None

    def _lazy_init(self) -> None:
        if self._client is not None:
            return
        import chromadb

        self._client = chromadb.PersistentClient(path=self._path)
        if self._test_mode:
            # Use deterministic hash embedder in tests
            self._collection = self._client.get_or_create_collection(
                name="rules",
                embedding_function=_HashEmbeddingFunction(),
            )
        else:
            # Try sentence-transformers, fall back to hash embedder
            try:
                from chromadb.utils.embedding_functions import (
                    SentenceTransformerEmbeddingFunction,
                )

                embedder = SentenceTransformerEmbeddingFunction(
                    model_name=get_settings().embed_model,
                    device=get_settings().embed_device,
                )
            except Exception:
                embedder = _HashEmbeddingFunction()
            self._collection = self._client.get_or_create_collection(
                name="rules",
                embedding_function=embedder,
            )

    def upsert(self, id: str, text: str, metadata: dict[str, Any]) -> None:
        self._lazy_init()
        assert self._collection is not None
        self._collection.upsert(ids=[id], documents=[text], metadatas=[metadata])

    def query(
        self, text: str, k: int = 10, filters: Optional[dict[str, Any]] = None
    ) -> list[dict[str, Any]]:
        self._lazy_init()
        assert self._collection is not None
        where = filters or None
        results = self._collection.query(query_texts=[text], n_results=k, where=where)
        out = []
        for i, id in enumerate(results["ids"][0]):
            out.append(
                {
                    "id": id,
                    "text": results["documents"][0][i],
                    "metadata": results["metadatas"][0][i],
                    "distance": results["distances"][0][i],
                }
            )
        return out

    def delete(self, id: str) -> None:
        self._lazy_init()
        assert self._collection is not None
        self._collection.delete(ids=[id])

    def close(self) -> None:
        pass


class PineconeStore(VectorStore):
    """Pinecone cloud vector store (requires PINECONE_API_KEY)."""

    def __init__(self) -> None:
        settings = get_settings()
        self._api_key = settings.pinecone_api_key
        self._index_name = settings.pinecone_index
        self._index = None
        self._embedder = None

    def _lazy_init(self) -> None:
        if self._index is not None:
            return
        if not self._api_key:
            raise RuntimeError("PINECONE_API_KEY not set")
        import pinecone
        from pinecone import Pinecone, ServerlessSpec

        pc = Pinecone(api_key=self._api_key)
        if self._index_name not in pc.list_indexes().names():
            pc.create_index(
                name=self._index_name,
                dimension=384,
                metric="cosine",
                spec=ServerlessSpec(cloud="aws", region="us-east-1"),
            )
        self._index = pc.Index(self._index_name)
        from sentence_transformers import SentenceTransformer

        self._embedder = SentenceTransformer(
            get_settings().embed_model, device=get_settings().embed_device
        )

    def upsert(self, id: str, text: str, metadata: dict[str, Any]) -> None:
        self._lazy_init()
        assert self._index is not None
        assert self._embedder is not None
        vector = self._embedder.encode(text).tolist()
        self._index.upsert(vectors=[{"id": id, "values": vector, "metadata": metadata}])

    def query(
        self, text: str, k: int = 10, filters: Optional[dict[str, Any]] = None
    ) -> list[dict[str, Any]]:
        self._lazy_init()
        assert self._index is not None
        assert self._embedder is not None
        vector = self._embedder.encode(text).tolist()
        filter_dict = filters or None
        results = self._index.query(vector=vector, top_k=k, include_metadata=True, filter=filter_dict)
        out = []
        for match in results["matches"]:
            out.append(
                {
                    "id": match["id"],
                    "text": match["metadata"].pop("text", ""),
                    "metadata": match["metadata"],
                    "distance": 1.0 - match["score"],
                }
            )
        return out

    def delete(self, id: str) -> None:
        self._lazy_init()
        assert self._index is not None
        self._index.delete(ids=[id])

    def close(self) -> None:
        pass


def get_vector_store() -> VectorStore:
    """Factory returning the configured vector store."""
    settings = get_settings()
    if settings.pinecone_api_key:
        return PineconeStore()
    return ChromaStore()


# Test embedder instance
_test_embedder = _TestEmbedder()


def get_test_embedder() -> _TestEmbedder:
    """Return deterministic test embedder."""
    return _test_embedder


__all__ = [
    "VectorStore",
    "ChromaStore",
    "PineconeStore",
    "get_vector_store",
    "get_test_embedder",
]