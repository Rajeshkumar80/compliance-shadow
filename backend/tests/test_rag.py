"""Tests for the RAG retriever (seeded fallback + indexed retrieval)."""

from app.pinecone.client import InMemoryVectorStore
from app.pinecone.embeddings import LocalHashEmbedder
from app.rag.retriever import SEEDED_CLAUSES, RagRetriever


def _retriever(repository, store=None):
    return RagRetriever(
        repository=repository,
        embedder=LocalHashEmbedder(),
        vector_store=store or InMemoryVectorStore(),
    )


def test_retriever_returns_seeded_clauses_when_store_empty(repo):
    retriever = _retriever(repo)
    results = retriever.retrieve("export documentation requirements", top_k=5)
    assert results
    assert all(r["seeded"] for r in results)
    assert any(r["rule_id"] == "RULE001" for r in results)
    first = results[0]
    assert first["rule_version"] == "v1"
    assert first["excerpt"]


def test_seeded_clauses_carry_rule_ids_and_versions():
    for clause in SEEDED_CLAUSES:
        assert clause["rule_id"]
        assert clause["rule_version"]
        assert clause["excerpt"]


def test_retriever_index_and_query_returns_indexed_rule(repo):
    repo.create_regulatory_rule(
        "ORG001",
        {
            "rule_id": "RULEX",
            "version_label": "v1",
            "title": "Shipping bill filing",
            "obligation": (
                "The shipping bill shall be filed with customs before the "
                "departure of the export vessel."
            ),
            "effective_date": "2024-01-01",
            "jurisdiction": "IN",
            "status": "active",
        },
    )
    retriever = _retriever(repo)
    indexed = retriever.index_rules("ORG001")
    assert indexed == 1

    results = retriever.retrieve(
        "filing of the shipping bill with customs", top_k=5, organisation_id="ORG001"
    )
    assert results
    assert any(r["rule_id"] == "RULEX" and r["rule_version"] == "v1" for r in results)
    assert any(not r["seeded"] for r in results)


def test_retriever_offline_store_yields_seed_without_repository():
    retriever = _retriever(repository=None)
    results = retriever.retrieve("anything", top_k=3)
    assert results == SEEDED_CLAUSES[:3]
