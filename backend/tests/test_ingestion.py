"""Tests for the ingestion subsystem (offline seeded fallbacks)."""

import httpx
import pytest

from app.config import Settings
from app.ingestion.document_fetch import (
    FetchedDocument,
    SEED_TEXT,
    fetch_url,
    redact_secrets,
)
from app.ingestion.duckduckgo import DuckDuckGoClient
from app.ingestion.source_sync import sync_sources


def offline_client(**kwargs) -> httpx.Client:
    """An httpx client whose transport always raises ConnectError."""

    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("offline")

    return httpx.Client(transport=httpx.MockTransport(handler), **kwargs)


# ----------------------------------------------------------------------
# DuckDuckGo
# ----------------------------------------------------------------------


def test_duckduckgo_returns_seeded_results_offline():
    client = DuckDuckGoClient(settings=Settings(), transport=httpx.MockTransport(
        lambda request: (_ for _ in ()).throw(httpx.ConnectError("offline"))
    ))
    results = client.search("DGFT export policy notification")
    assert results, "expected seeded results when offline"
    assert all(r["seeded"] for r in results)
    assert all("gov.in" in r["url"] for r in results)
    assert any("DGFT" in r["title"] or "DGFT" in r["url"] for r in results)
    assert any("CBIC" in r["title"] for r in results)


def test_duckduckgo_seeded_results_deterministic():
    a = DuckDuckGoClient.seeded("query", 10)
    b = DuckDuckGoClient.seeded("query", 10)
    assert a == b


def test_duckduckgo_respects_max_results():
    results = DuckDuckGoClient.seeded("query", 2)
    assert len(results) == 2


# ----------------------------------------------------------------------
# Document fetch
# ----------------------------------------------------------------------


def test_fetch_url_returns_seeded_text_offline():
    fetched = fetch_url("https://www.dgft.gov.in/CP/?q=test.pdf", client=offline_client())
    assert fetched.seeded is True
    assert "DGFT" in fetched.text
    assert fetched.text == SEED_TEXT


def test_fetch_url_dispatches_html_extraction():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            headers={"content-type": "text/html"},
            content=b"<html><head><title>CBIC</title></head>"
            b"<body><h1>Notice</h1><p>Customs circular body.</p></body></html>",
        )

    fetched = fetch_url(
        "https://www.cbic.gov.in/circular.html",
        client=httpx.Client(transport=httpx.MockTransport(handler)),
    )
    assert fetched.seeded is False
    assert "Customs circular body." in fetched.text
    assert fetched.extraction.get("title") == "CBIC"


def test_fetch_url_redacts_secrets_in_live_content():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            headers={"content-type": "text/html"},
            content=b"<html><body><p>key AKIAIOSFODNN7EXAMPLE in page</p></body></html>",
        )

    fetched = fetch_url(
        "https://example.gov.in/page.html",
        client=httpx.Client(transport=httpx.MockTransport(handler)),
    )
    assert "AKIAIOSFODNN7EXAMPLE" not in fetched.text
    assert "***REDACTED***" in fetched.text


def test_redact_secrets_covers_common_patterns():
    text = (
        "AWS_ACCESS_KEY_ID=AKIAIOSFODNN7EXAMPLE\n"
        'API_KEY = "ghp_16CharTokenabcdefghijklmnopqrstuvwxyz"\n'
        "STRIPE_API_KEY=sk_live_51AbcdefGHIJKLmnop\n"
    )
    redacted = redact_secrets(text)
    for secret in ("AKIAIOSFODNN7EXAMPLE", "ghp_16CharToken", "sk_live_51AbcdefGHIJKLmnop"):
        assert secret not in redacted
    assert redacted.count("***REDACTED***") == 3


# ----------------------------------------------------------------------
# Source sync
# ----------------------------------------------------------------------


def test_source_sync_stores_documents_offline(repo):
    seeded_fetcher = lambda url: FetchedDocument(  # noqa: E731
        url=url, content_type="text/plain", text=SEED_TEXT, seeded=True
    )
    offline = DuckDuckGoClient(
        settings=Settings(),
        transport=httpx.MockTransport(
            lambda request: (_ for _ in ()).throw(httpx.ConnectError("offline"))
        ),
    )
    count = sync_sources(
        repo,
        settings=Settings(),
        organisation_id="ORG001",
        queries=["DGFT export policy"],
        fetcher=seeded_fetcher,
        client=offline,
    )
    assert count >= 1
    documents, total = repo.list_source_documents("ORG001")
    assert total == count
    assert all(doc.content_hash for doc in documents)
    versions, vtotal = repo.list_document_versions(documents[0].source_id, "ORG001")
    assert vtotal == 1
    assert versions[0].version_label == "v1"
