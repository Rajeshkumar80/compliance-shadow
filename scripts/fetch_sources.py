#!/usr/bin/env python3
"""Fetch source documents from official Indian regulatory portals.

Saves text to rules/sources_cache/<slug>.txt with header:
  SOURCE_URL: <url>
  FETCHED_AT: <ISO timestamp>
  AUTHORITY: <authority>

Records failures in rules/sources_cache/FETCH_LOG.csv.
"""

from __future__ import annotations

import csv
import hashlib
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser

import httpx
import yaml

CACHE_DIR = Path("rules/sources_cache")
LOG_FILE = CACHE_DIR / "FETCH_LOG.csv"
SOURCES_FILE = Path("rules/sources.yaml")

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
)
TIMEOUT = 20.0
MAX_RETRIES = 2


def _slugify(url: str) -> str:
    """Create a filesystem-safe slug from URL."""
    parsed = urlparse(url)
    path = parsed.path.strip("/").replace("/", "-")
    if not path:
        path = "index"
    # Limit length
    if len(path) > 100:
        path = path[:100]
    # Add hash for uniqueness
    h = hashlib.md5(url.encode()).hexdigest()[:8]
    return f"{path}-{h}.txt"


def _extract_text_from_pdf(content: bytes) -> str:
    """Extract text from PDF bytes using PyMuPDF."""
    import fitz

    try:
        doc = fitz.open(stream=content, filetype="pdf")
        texts = []
        for page in doc:
            texts.append(page.get_text())
        return "\n".join(texts)
    except Exception:
        return ""


def _is_allowed_by_robots(
    client: httpx.Client, url: str, robots_cache: dict[str, RobotFileParser]
) -> bool:
    """Fetch and respect robots.txt per host with our User-Agent."""
    parsed = urlparse(url)
    origin = f"{parsed.scheme}://{parsed.netloc}"
    if origin not in robots_cache:
        rp = RobotFileParser()
        robots_url = f"{origin}/robots.txt"
        try:
            resp = client.get(robots_url, follow_redirects=True)
            if resp.status_code == 200:
                rp.parse(resp.text.splitlines())
            else:
                rp.parse([])
        except Exception:
            rp.parse([])
        robots_cache[origin] = rp
    return robots_cache[origin].can_fetch(USER_AGENT, url)


def _fetch_one(client: httpx.Client, url: str, authority: str) -> tuple[bool, str, str]:
    """Fetch a single URL. Returns (success, text_or_error, content_type)."""
    for attempt in range(MAX_RETRIES + 1):
        try:
            resp = client.get(url, follow_redirects=True)
            resp.raise_for_status()
            content_type = resp.headers.get("content-type", "").lower()

            if "pdf" in content_type or url.lower().endswith(".pdf"):
                text = _extract_text_from_pdf(resp.content)
                if not text.strip():
                    return False, "PDF extraction yielded no text", content_type
                return True, text, "pdf"
            else:
                # HTML or plain text (also resolve embedded PDF iframe wrappers e.g. SEBI)
                text = resp.text
                if "html" in content_type or "<html" in text[:500].lower():
                    import re
                    from urllib.parse import parse_qs, urljoin, urlparse

                    iframes = re.findall(r"<iframe[^>]+src=[\"']([^\"']+)[\"']", text, re.I)
                    pdf_target = None
                    for src in iframes:
                        full_src = urljoin(url, src)
                        qs = parse_qs(urlparse(full_src).query)
                        if "file" in qs and qs["file"]:
                            cand = urljoin(url, qs["file"][0])
                            if cand.lower().endswith(".pdf"):
                                pdf_target = cand
                                break
                        elif full_src.lower().endswith(".pdf"):
                            pdf_target = full_src
                            break
                    if pdf_target:
                        try:
                            pdf_resp = client.get(pdf_target, follow_redirects=True)
                            if pdf_resp.status_code == 200 and pdf_resp.content.lstrip()[:4] == b"%PDF":
                                pdf_text = _extract_text_from_pdf(pdf_resp.content)
                                if pdf_text.strip():
                                    return True, pdf_text, "pdf (iframe)"
                        except Exception:  # noqa: BLE001
                            pass
                    try:
                        from bs4 import BeautifulSoup

                        soup = BeautifulSoup(text, "html.parser")
                        for tag in soup(["script", "style", "noscript"]):
                            tag.decompose()
                        text = soup.get_text("\n", strip=True)
                    except Exception:  # noqa: BLE001
                        pass
                return True, text, content_type

        except httpx.HTTPStatusError as e:
            if e.response.status_code == 429 and attempt < MAX_RETRIES:
                time.sleep(2 ** attempt)
                continue
            return False, f"HTTP {e.response.status_code}", ""
        except httpx.RequestError as e:
            if attempt < MAX_RETRIES:
                time.sleep(2 ** attempt)
                continue
            return False, f"Request error: {e}", ""
        except Exception as e:
            return False, f"Unexpected error: {e}", ""

    return False, "Max retries exceeded", ""


def _write_cache(slug: str, url: str, authority: str, text: str) -> None:
    """Write fetched text to cache file with header."""
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    cache_file = CACHE_DIR / slug
    header = (
        f"SOURCE_URL: {url}\n"
        f"FETCHED_AT: {datetime.now(timezone.utc).isoformat()}\n"
        f"AUTHORITY: {authority}\n"
        f"---\n"
    )
    cache_file.write_text(header + text, encoding="utf-8")


def _log_fetch(
    writer: csv.writer,
    url: str,
    authority: str,
    success: bool,
    error: str,
    content_type: str,
    chars: int,
) -> None:
    """Log fetch result to CSV."""
    writer.writerow(
        [
            datetime.now(timezone.utc).isoformat(),
            authority,
            url,
            "success" if success else "failed",
            error if not success else "",
            content_type,
            chars if success else 0,
        ]
    )


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true", help="Print URL count and exit")
    args = parser.parse_args()

    # Load sources
    if not SOURCES_FILE.exists():
        print(f"Sources file not found: {SOURCES_FILE}", file=sys.stderr)
        return 1

    data = yaml.safe_load(SOURCES_FILE.read_text())
    all_urls = []
    for source in data.get("sources", []):
        authority = source["authority"]
        for url in source.get("urls", []):
            all_urls.append((authority, url))

    print(f"Total URLs to fetch: {len(all_urls)}")

    if args.dry_run:
        for auth, url in all_urls:
            print(f"  {auth}: {url}")
        return 0

    # Initialize log
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    log_exists = LOG_FILE.exists()
    with LOG_FILE.open("a", newline="", encoding="utf-8") as lf:
        writer = csv.writer(lf)
        if not log_exists:
            writer.writerow(
                ["fetched_at", "authority", "url", "status", "error", "content_type", "chars"]
            )

        client = httpx.Client(
            timeout=TIMEOUT,
            headers={"User-Agent": USER_AGENT},
            follow_redirects=True,
        )

        success_count = 0
        fail_count = 0
        robots_cache: dict[str, RobotFileParser] = {}

        for authority, url in all_urls:
            slug = _slugify(url)
            print(f"Fetching [{authority}] {url} ... ", end="", flush=True)

            if not _is_allowed_by_robots(client, url, robots_cache):
                err = "Disallowed by robots.txt"
                print(f"SKIPPED: {err}")
                fail_count += 1
                _log_fetch(writer, url, authority, False, err, "", 0)
                lf.flush()
                continue

            success, text, content_type = _fetch_one(client, url, authority)

            if success:
                _write_cache(slug, url, authority, text)
                chars = len(text)
                print(f"OK ({chars} chars)")
                success_count += 1
            else:
                print(f"FAILED: {text}")
                fail_count += 1

            _log_fetch(writer, url, authority, success, text if not success else "", content_type, chars if success else 0)
            lf.flush()

            # Be polite
            time.sleep(0.5)

    print(f"\nDone: {success_count} succeeded, {fail_count} failed")
    print(f"Cache: {CACHE_DIR}")
    print(f"Log: {LOG_FILE}")

    return 0 if fail_count == 0 else 1


if __name__ == "__main__":
    sys.exit(main())