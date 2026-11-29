"""Vector store tests (Chroma path). Pinecone tests skipped when key absent."""

from __future__ import annotations

import os
import tempfile
from typing import Any

import pytest

from app.store.vector import ChromaStore, PineconeStore, get_test_embedder


@pytest.fixture
def chroma_path() -> str:
    """Temporary ChromaDB path."""
    # Chroma keeps Windows file handles open; don't fail teardown on cleanup.
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmpdir:
        yield os.path.join(tmpdir, "chroma")


@pytest.fixture
def chroma_store(chroma_path: str):
    """ChromaStore with temporary path."""
    store = ChromaStore(path=chroma_path)
    yield store
    store.close()


class TestChromaStore:
    """Tests for ChromaStore."""

    def test_upsert_and_query(self, chroma_store: ChromaStore) -> None:
        chroma_store.upsert(
            "rule-1",
            "GST invoice must contain supplier GSTIN",
            {"authority": "CBIC", "category": "tax", "rule_id": "IN-CBIC-0001"},
        )
        chroma_store.upsert(
            "rule-2",
            "TDS must be deducted at specified rates",
            {"authority": "Income Tax", "category": "tax", "rule_id": "IN-IT-0001"},
        )

        results = chroma_store.query("GST invoice requirements", k=2)
        assert len(results) == 2
        assert results[0]["id"] == "rule-1"
        assert "CBIC" in results[0]["metadata"]["authority"]

    def test_query_with_filters(self, chroma_store: ChromaStore) -> None:
        chroma_store.upsert(
            "rule-1",
            "GST invoice must contain supplier GSTIN",
            {"authority": "CBIC", "category": "tax"},
        )
        chroma_store.upsert(
            "rule-2",
            "RBI KYC norms for banks",
            {"authority": "RBI", "category": "financial"},
        )

        results = chroma_store.query("tax compliance", k=5, filters={"category": "tax"})
        assert len(results) == 1
        assert results[0]["metadata"]["category"] == "tax"

    def test_delete(self, chroma_store: ChromaStore) -> None:
        chroma_store.upsert(
            "rule-1",
            "Test rule",
            {"authority": "CBIC"},
        )
        results = chroma_store.query("test", k=5)
        assert len(results) == 1

        chroma_store.delete("rule-1")
        results = chroma_store.query("test", k=5)
        assert len(results) == 0

    def test_close(self, chroma_store: ChromaStore) -> None:
        chroma_store.close()  # Should not raise


class TestPineconeStore:
    """PineconeStore tests - skipped when PINECONE_API_KEY not set."""

    @pytest.mark.skipif(
        not os.getenv("PINECONE_API_KEY"),
        reason="PINECONE_API_KEY not set",
    )
    def test_pinecone_upsert_and_query(self) -> None:
        store = PineconeStore()
        try:
            store.upsert(
                "test-1",
                "Test document",
                {"authority": "TEST"},
            )
            results = store.query("test", k=1)
            assert len(results) >= 1
        finally:
            store.close()


class TestTestEmbedder:
    """Tests for deterministic test embedder."""

    def test_embed_deterministic(self) -> None:
        embedder = get_test_embedder()
        vec1 = embedder.embed_query("same text")
        vec2 = embedder.embed_query("same text")
        assert vec1 == vec2

    def test_embed_different_texts(self) -> None:
        embedder = get_test_embedder()
        vec1 = embedder.embed_query("text one")
        vec2 = embedder.embed_query("text two")
        assert vec1 != vec2

    def test_embed_dimension(self) -> None:
        embedder = get_test_embedder()
        vec = embedder.embed_query("test")
        assert len(vec) == 384


__all__ = []