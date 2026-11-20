"""Tests for the pinecone subsystem (embedders + vector stores)."""

import math

from app.config import Settings
from app.pinecone.client import (
    InMemoryVectorStore,
    get_vector_store,
)
from app.pinecone.embeddings import LocalHashEmbedder, get_embedder


# ----------------------------------------------------------------------
# LocalHashEmbedder
# ----------------------------------------------------------------------


def test_local_hash_embedder_is_deterministic_and_normalized():
    embedder = LocalHashEmbedder()
    a = embedder.embed("Exporters shall maintain valid export documentation.")
    b = embedder.embed("Exporters shall maintain valid export documentation.")
    assert a == b
    assert len(a) == 384
    norm = math.sqrt(sum(x * x for x in a))
    assert abs(norm - 1.0) < 1e-9


def test_local_hash_embedder_similar_text_scores_higher():
    embedder = LocalHashEmbedder()
    target = embedder.embed("shipping bill filing before departure")
    near = embedder.embed("The shipping bill shall be filed with customs before departure.")
    far = embedder.embed("Random unrelated text about cooking recipes and soup.")
    s_near = sum(x * y for x, y in zip(target, near))
    s_far = sum(x * y for x, y in zip(target, far))
    assert s_near > s_far


def test_embed_batch_matches_embed():
    embedder = LocalHashEmbedder()
    batch = embedder.embed_batch(["alpha", "beta"])
    assert batch[0] == embedder.embed("alpha")
    assert batch[1] == embedder.embed("beta")


def test_get_embedder_returns_local_hash_without_sentence_transformers():
    embedder = get_embedder()
    # sentence-transformers is not a backend dependency, so the local hash
    # embedder is the expected default in this environment.
    assert embedder.dimension in (384,)


# ----------------------------------------------------------------------
# InMemoryVectorStore
# ----------------------------------------------------------------------


def test_inmemory_vector_store_roundtrip():
    embedder = LocalHashEmbedder()
    store = InMemoryVectorStore()
    store.upsert(
        ["clause-a", "clause-b"],
        [
            embedder.embed("Exporters shall maintain valid export documentation."),
            embedder.embed("The shipping bill shall be filed with customs."),
        ],
        [{"rule_id": "R1"}, {"rule_id": "R2"}],
    )
    assert store.count() == 2

    matches = store.query(embedder.embed("export documentation duties"), k=2)
    assert len(matches) == 2
    assert matches[0]["metadata"]["rule_id"] == "R1"
    assert all(m["id"] in ("clause-a", "clause-b") for m in matches)

    store.delete(["clause-a"])
    assert store.count() == 1
    assert [m["id"] for m in store.query(embedder.embed("export"), k=5)] == ["clause-b"]


def test_inmemory_vector_store_deterministic_ordering():
    embedder = LocalHashEmbedder()
    store = InMemoryVectorStore()
    vector = embedder.embed("same text")
    store.upsert(["b-id", "a-id"], [vector, vector], [{}, {}])
    matches = store.query(vector, k=2)
    assert [m["id"] for m in matches] == ["a-id", "b-id"]  # tie broken by id


def test_get_vector_store_inmemory_without_key_or_package():
    settings = Settings(pinecone_api_key=None)
    store = get_vector_store(settings)
    assert type(store).__name__ == "InMemoryVectorStore"
