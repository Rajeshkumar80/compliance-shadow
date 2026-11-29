"""Source fetcher tests (offline/mocked)."""

from __future__ import annotations

import csv
import io
import tempfile
from pathlib import Path
from unittest.mock import MagicMock

import httpx
import pytest

from scripts.fetch_sources import (
    _fetch_one,
    _is_allowed_by_robots,
    _log_fetch,
    _slugify,
    _write_cache,
)


def test_slugify():
    """URL slug generation is consistent."""
    url = "https://example.com/path/to/file.pdf"
    slug = _slugify(url)
    assert slug.endswith(".txt")
    assert "path-to-file" in slug
    assert _slugify(url) == _slugify(url)
    assert _slugify("https://example.com/other") != slug


def test_fetch_one_success():
    """_fetch_one returns text on success."""
    mock_client = MagicMock()
    mock_resp = MagicMock()
    mock_resp.headers = {"content-type": "text/plain"}
    mock_resp.text = "Hello world"
    mock_resp.raise_for_status = MagicMock()
    mock_client.get.return_value = mock_resp

    success, text, ctype = _fetch_one(mock_client, "https://example.com", "TEST")
    assert success is True
    assert text == "Hello world"
    assert ctype == "text/plain"


def test_fetch_one_http_error():
    """_fetch_one returns error on HTTP failure."""
    mock_client = MagicMock()
    mock_resp = MagicMock()
    mock_resp.status_code = 404
    mock_resp.raise_for_status.side_effect = httpx.HTTPStatusError(
        "Not Found", request=MagicMock(), response=mock_resp
    )
    mock_client.get.return_value = mock_resp

    success, text, ctype = _fetch_one(mock_client, "https://example.com/404", "TEST")
    assert success is False
    assert "HTTP 404" in text


def test_write_cache():
    """_write_cache creates file with header."""
    with tempfile.TemporaryDirectory() as tmpdir:
        cache_dir = Path(tmpdir)
        import scripts.fetch_sources as fs

        original_cache = fs.CACHE_DIR
        fs.CACHE_DIR = cache_dir

        try:
            _write_cache("test.txt", "https://example.com", "TEST", "Content here")
            cache_file = cache_dir / "test.txt"
            assert cache_file.exists()
            content = cache_file.read_text()
            assert "SOURCE_URL: https://example.com" in content
            assert "AUTHORITY: TEST" in content
            assert "Content here" in content
        finally:
            fs.CACHE_DIR = original_cache


def test_log_fetch():
    """_log_fetch writes CSV row."""
    buf = io.StringIO()
    writer = csv.writer(buf)
    _log_fetch(writer, "https://example.com", "TEST", True, "", "text/plain", 100)
    _log_fetch(writer, "https://example.com/2", "TEST", False, "Timeout", "", 0)

    rows = list(csv.reader(io.StringIO(buf.getvalue())))
    assert len(rows) == 2
    assert rows[0][3] == "success"
    assert rows[1][3] == "failed"
    assert rows[1][4] == "Timeout"


def test_robots_txt_respected():
    """_is_allowed_by_robots blocks Disallow paths and allows permitted paths."""
    mock_client = MagicMock()
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.text = "User-agent: *\nDisallow: /private/\nAllow: /public/\n"
    mock_client.get.return_value = mock_resp

    cache: dict = {}
    assert _is_allowed_by_robots(mock_client, "https://example.com/public/doc.pdf", cache) is True
    assert _is_allowed_by_robots(mock_client, "https://example.com/private/secret.pdf", cache) is False