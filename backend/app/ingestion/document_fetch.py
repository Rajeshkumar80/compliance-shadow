"""Fetch a regulatory source URL and extract its text.

``fetch_url`` downloads the document, dispatches to the PDF or HTML extractor
(via :mod:`app.extraction.extractor`), and redacts obvious secret patterns
from the extracted text before it is stored anywhere. On any failure
(network error, bad status, parse error) it returns a deterministic seeded
document so downstream flows work offline. Seeded documents carry
``seeded=True``.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Optional

import httpx

from app.extraction.extractor import extract

_REQUEST_TIMEOUT = 15.0

# Generic key/value secret assignments, plus well-known token shapes.
_AWS_KEY = re.compile(r"AKIA[0-9A-Z]{16}")
_GITHUB_TOKEN = re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}")
_STRIPE_KEY = re.compile(r"sk_live_[A-Za-z0-9]{10,}")
_PRIVATE_KEY = re.compile(
    r"-----BEGIN [A-Z ]*PRIVATE KEY----[\s\S]*?-----END [A-Z ]*PRIVATE KEY-----"
)
_GENERIC_SECRET = re.compile(
    r"(?i)\b((?:api|access|secret|db|aws|stripe|client|auth|session)[_-]*"
    r"(?:key|token|secret|password|passwd|credentials?)[a-z0-9_-]*)"
    r"(\s*[=:]\s*)['\"]?([A-Za-z0-9_\-/+=.]{8,})['\"]?"
)

REDACTED = "***REDACTED***"

# Deterministic fallback text (DGFT-style sample notification).
SEED_TEXT = (
    "GOVERNMENT OF INDIA\n"
    "MINISTRY OF COMMERCE AND INDUSTRY\n"
    "DIRECTORATE GENERAL OF FOREIGN TRADE (DGFT)\n\n"
    "Policy Circular No. 12/2024 dated 01.03.2024\n\n"
    "Subject: Documentation requirements for export shipments.\n\n"
    "1. Exporters shall ensure that each export shipment is accompanied by a "
    "valid shipping bill, commercial invoice, packing list, and any "
    "certificate of origin required by the destination jurisdiction.\n\n"
    "2. The documents shall be retained for a period of not less than three "
    "years from the date of export.\n\n"
    "3. Non-compliance may attract penal action under the Foreign Trade "
    "(Development and Regulation) Act, 1992.\n"
    "(Seeded offline document — no live source was reachable.)"
)


@dataclass
class FetchedDocument:
    """Result of fetching (and extracting) a source URL."""

    url: str
    content_type: str
    text: str
    seeded: bool = False
    extraction: dict[str, Any] = field(default_factory=dict)


def redact_secrets(text: str) -> str:
    """Redact obvious secret patterns from ``text`` (returns a new string)."""
    if not text:
        return text
    text = _PRIVATE_KEY.sub(f"-----BEGIN PRIVATE KEY----- {REDACTED} -----END PRIVATE KEY-----", text)
    text = _AWS_KEY.sub(REDACTED, text)
    text = _GITHUB_TOKEN.sub(REDACTED, text)
    text = _STRIPE_KEY.sub(REDACTED, text)

    def _generic(match: re.Match) -> str:
        return f"{match.group(1)}{match.group(2)}{REDACTED}"

    return _GENERIC_SECRET.sub(_generic, text)


def fetch_url(
    url: str,
    client: Optional[httpx.Client] = None,
) -> FetchedDocument:
    """Fetch ``url`` and extract its text; fall back to seeded text on failure."""
    owns_client = client is None
    http = client or httpx.Client(timeout=_REQUEST_TIMEOUT, follow_redirects=True)
    try:
        response = http.get(url)
        response.raise_for_status()
        content_type = response.headers.get("content-type", "application/octet-stream")
        result = extract(response.content, content_type=content_type, url=url)
        return FetchedDocument(
            url=url,
            content_type=content_type,
            text=redact_secrets(result.get("text", "")),
            seeded=False,
            extraction=result,
        )
    except httpx.HTTPError:
        return FetchedDocument(
            url=url,
            content_type="text/plain",
            text=SEED_TEXT,
            seeded=True,
            extraction={},
        )
    except Exception:
        return FetchedDocument(
            url=url,
            content_type="text/plain",
            text=SEED_TEXT,
            seeded=True,
            extraction={},
        )
    finally:
        if owns_client:
            http.close()
