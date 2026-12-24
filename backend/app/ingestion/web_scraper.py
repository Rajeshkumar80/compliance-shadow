"""Safe regulatory web scraper with robots.txt, SSRF, iframe-PDF resolution, and AI prompt guard."""

from __future__ import annotations

import ipaddress
import re
import socket
from datetime import datetime, timezone
from typing import Any, Optional
from urllib.parse import parse_qs, urljoin, urlparse
from urllib.robotparser import RobotFileParser

import certifi
import httpx

from app.agents.prompt_guard import sanitize_untrusted_text

BROWSER_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
)


class UnsafeScrapeUrlError(ValueError):
    """Raised when a target URL violates HTTPS, hostname, or SSRF policy."""


def validate_official_url(url: str) -> str:
    """Enforce HTTPS and block loopback/private/link-local targets."""
    parsed = urlparse((url or "").strip())
    if parsed.scheme.lower() != "https" or not parsed.netloc:
        raise UnsafeScrapeUrlError("Only valid https:// URLs are permitted.")
    host = parsed.hostname or ""
    if host.lower() in {"localhost", "127.0.0.1", "::1"} or host.endswith(".local"):
        raise UnsafeScrapeUrlError("Local/private hosts are blocked.")
    try:
        for info in socket.getaddrinfo(host, None):
            ip_str = info[4][0].split("%")[0]
            ip = ipaddress.ip_address(ip_str)
            if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
                raise UnsafeScrapeUrlError(f"Blocked non-public IP for host {host}")
    except socket.gaierror:
        # DNS lookup failure handled by HTTP fetch caller if unreachable
        pass
    return url.strip()


def _extract_embedded_pdf_url(html: str, base_url: str) -> Optional[str]:
    """Detect PDF links inside SEBI/RBI iframe wrappers (e.g. ``?file=...pdf``)."""
    iframes = re.findall(r"<iframe[^>]+src=[\"']([^\"']+)[\"']", html, re.I)
    for src in iframes:
        full_src = urljoin(base_url, src)
        qs = parse_qs(urlparse(full_src).query)
        if "file" in qs and qs["file"]:
            cand = urljoin(base_url, qs["file"][0])
            if cand.lower().endswith(".pdf"):
                return cand
        if full_src.lower().endswith(".pdf"):
            return full_src
    direct = re.findall(r"href=[\"']([^\"']+?\.pdf)[\"']", html, re.I)
    if direct:
        cand = urljoin(base_url, direct[0])
        if urlparse(cand).netloc == urlparse(base_url).netloc or "rbi.org.in" in cand:
            return cand
    return None


def _pdf_bytes_to_text(content: bytes) -> str:
    try:
        import pymupdf

        doc = pymupdf.open(stream=content, filetype="pdf")
    except Exception:
        import fitz

        doc = fitz.open(stream=content, filetype="pdf")
    try:
        return "\n".join(page.get_text() for page in doc)
    finally:
        doc.close()


def _html_to_text(html: str) -> tuple[str, Optional[str]]:
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(html, "html.parser")
    title = soup.title.string.strip() if soup.title and soup.title.string else None
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()
    return soup.get_text("\n", strip=True), title


def scrape_official_url(url: str, timeout: float = 15.0) -> dict[str, Any]:
    """Safely fetch, extract, and sanitize text from an official regulatory URL."""
    safe_url = validate_official_url(url)
    parsed = urlparse(safe_url)
    origin = f"{parsed.scheme}://{parsed.netloc}"

    with httpx.Client(
        verify=certifi.where(),
        timeout=timeout,
        follow_redirects=True,
        headers={"User-Agent": BROWSER_UA},
    ) as client:
        rp = RobotFileParser()
        try:
            rr = client.get(f"{origin}/robots.txt")
            rp.parse(rr.text.splitlines() if rr.status_code == 200 else [])
        except Exception:  # noqa: BLE001
            rp.parse([])
        if not rp.can_fetch(BROWSER_UA, safe_url):
            raise PermissionError(f"Disallowed by robots.txt for {origin}")

        resp = client.get(safe_url)
        resp.raise_for_status()
        ctype = resp.headers.get("content-type", "").lower()
        resolved_pdf: Optional[str] = None
        title: Optional[str] = None

        if "pdf" in ctype or safe_url.lower().endswith(".pdf"):
            raw_text = _pdf_bytes_to_text(resp.content)
        else:
            html_text, title = _html_to_text(resp.text)
            embedded = _extract_embedded_pdf_url(resp.text, safe_url)
            if embedded and len(html_text) < 3000:
                try:
                    validate_official_url(embedded)
                    pdf_resp = client.get(embedded)
                    if pdf_resp.status_code == 200 and pdf_resp.content.lstrip()[:4] == b"%PDF":
                        raw_text = _pdf_bytes_to_text(pdf_resp.content)
                        resolved_pdf = embedded
                    else:
                        raw_text = html_text
                except Exception:  # noqa: BLE001
                    raw_text = html_text
            else:
                raw_text = html_text

    sanitized_text, injection_hits = sanitize_untrusted_text(raw_text)
    return {
        "url": safe_url,
        "resolved_pdf_url": resolved_pdf,
        "title": title or parsed.path.rsplit("/", 1)[-1] or safe_url,
        "content_type": "pdf" if resolved_pdf or "pdf" in ctype else ctype,
        "text": sanitized_text,
        "chars": len(sanitized_text),
        "prompt_injection_hits": injection_hits,
        "fetched_at": datetime.now(timezone.utc).isoformat(),
    }


__all__ = ["UnsafeScrapeUrlError", "scrape_official_url", "validate_official_url"]
