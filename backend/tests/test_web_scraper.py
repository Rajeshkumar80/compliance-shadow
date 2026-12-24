"""Tests for safe web scraping, iframe PDF extraction, SSRF guards, and sources catalog."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.ingestion.web_scraper import (
    UnsafeScrapeUrlError,
    _extract_embedded_pdf_url,
    validate_official_url,
)
from app.main import create_app


def test_validate_official_url_blocks_ssrf_and_non_https():
    for bad in [
        "http://www.rbi.org.in",
        "https://localhost:8000/test",
        "https://127.0.0.1/admin",
        "https://169.254.169.254/latest/meta-data",
    ]:
        try:
            validate_official_url(bad)
            assert False, f"Expected UnsafeScrapeUrlError for {bad}"
        except UnsafeScrapeUrlError:
            pass

    assert validate_official_url("https://www.rbi.org.in/Scripts/BS_ViewMasDirections.aspx?id=11566").startswith(
        "https://"
    )


def test_extract_embedded_pdf_url_resolves_sebi_iframe():
    html = '<iframe src="../../../web/?file=https://www.sebi.gov.in/sebi_data/attachdocs/oct-2026/1792659909505.pdf"></iframe>'
    base = "https://www.sebi.gov.in/legal/regulations/oct-2026/test.html"
    resolved = _extract_embedded_pdf_url(html, base)
    assert resolved == "https://www.sebi.gov.in/sebi_data/attachdocs/oct-2026/1792659909505.pdf"


def test_sources_catalog_and_ssrf_rejection_api():
    app = create_app()
    client = TestClient(app)

    cat = client.get("/api/v1/sources/catalog")
    assert cat.status_code == 200
    data = cat.json()
    assert len(data["authorities"]) >= 1
    assert data["cached_file_count"] >= 1

    bad_scrape = client.post(
        "/api/v1/sources/scrape-url",
        json={"url": "http://127.0.0.1:8000/secret", "authority": "TEST"},
    )
    assert bad_scrape.status_code == 400
