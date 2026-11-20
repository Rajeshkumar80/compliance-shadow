"""HTML text extraction via BeautifulSoup (lxml parser).

Extracts title, main text, and structured sections (split at h1–h3
headings). Script/style content is dropped.
"""

from __future__ import annotations

import re
from typing import Any

from bs4 import BeautifulSoup

_WHITESPACE = re.compile(r"[ \t]+")


def extract_html(content: "bytes | str") -> dict[str, Any]:
    """Extract title, text, and sections from an HTML page.

    Returns ``{"title": str | None, "text": str, "page_count": 1,
    "sections": [{"heading": str | None, "text": str}]}``.
    """
    if isinstance(content, bytes):
        content = content.decode("utf-8", errors="replace")

    soup = BeautifulSoup(content, "lxml")
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()

    title = soup.title.string.strip() if soup.title and soup.title.string else None

    sections: list[dict[str, Any]] = []
    current: dict[str, Any] = {"heading": None, "text": ""}
    for element in soup.body.descendants if soup.body else soup.descendants:
        name = getattr(element, "name", None)
        if name in ("h1", "h2", "h3"):
            if current["text"].strip() or current["heading"]:
                sections.append(_finalize(current))
            current = {"heading": element.get_text(" ", strip=True), "text": ""}
        elif isinstance(element, str) and element.strip():
            current["text"] += element.strip() + " "
    if current["text"].strip() or current["heading"]:
        sections.append(_finalize(current))

    text = soup.get_text(" ", strip=True)
    return {
        "title": title,
        "text": text,
        "page_count": 1,
        "sections": sections,
    }


def _finalize(section: dict[str, Any]) -> dict[str, Any]:
    section["text"] = _WHITESPACE.sub(" ", section["text"]).strip()
    return section
