"""Read-only GitHub REST client with a seeded offline fallback.

Real mode (httpx, Bearer ``GITHUB_TOKEN`` when present, otherwise
unauthenticated and rate-limited by GitHub):

- ``GET /repos/{owner}/{repo}`` for metadata + default branch,
- ``GET /repos/{owner}/{repo}/git/trees/{branch}?recursive=1`` for the file
  tree,
- file contents via ``raw.githubusercontent.com`` URLs.

Guards: repository size limit, file count cap, file-type allowlist, per-file
byte cap. Discovered text is secret-redacted before it is stored. On any
network failure the client returns the deterministic seeded file inventory
so the scanner runs fully offline.

The client is strictly read-only (GET requests only) and never executes any
repository code.
"""

from __future__ import annotations

import hashlib
import json
import logging
from dataclasses import dataclass
from typing import Any, Optional

import httpx

logger = logging.getLogger(__name__)

API_BASE = "https://api.github.com"
RAW_BASE = "https://raw.githubusercontent.com"

MAX_REPO_SIZE_KB = 100_000  # 100 MB
MAX_FILE_COUNT = 1500
MAX_FILE_BYTES = 200_000  # per fetched text file

TEXT_EXTENSIONS = {
    ".json", ".txt", ".md", ".py", ".js", ".ts", ".tsx", ".jsx", ".html",
    ".css", ".svg", ".xml", ".yml", ".yaml", ".toml", ".csv", ".ini",
    ".cfg", ".env", ".sh", ".sql", ".go", ".lock",
}
TEXT_FILENAMES = {"Dockerfile", "Makefile", "LICENSE", ".gitignore", ".env", "go.mod", "go.sum"}

_REQUEST_TIMEOUT = 15.0


@dataclass
class RepoFile:
    """One file from the repository inventory (text redacted, or binary)."""

    path: str
    content: str = ""
    sha256: str = ""
    binary: bool = False
    size: int = 0


def _is_text(path: str) -> bool:
    name = path.rsplit("/", 1)[-1].lower()
    if name in TEXT_FILENAMES:
        return True
    return "." + name.rsplit(".", 1)[-1] in TEXT_EXTENSIONS if "." in name else False


# ----------------------------------------------------------------------
# Seeded offline inventory
# ----------------------------------------------------------------------

SEED_FILES: list[dict[str, str]] = [
    {
        "path": "package.json",
        "content": (
            '{\n'
            '  "name": "acme-storefront",\n'
            '  "version": "1.2.0",\n'
            '  "dependencies": {\n'
            '    "react": "^18.2.0",\n'
            '    "left-pad": "1.3.0",\n'
            '    "some-gpl-lib": "2.1.0"\n'
            '  },\n'
            '  "scripts": {\n'
            '    "build": "vite build"\n'
            '  }\n'
            '}\n'
        ),
    },
    {
        "path": "requirements.txt",
        "content": (
            "flask==2.3.2\n"
            "requests==2.31.0\n"
            "python-jose==3.3.0\n"
        ),
    },
    {
        "path": ".env",
        "content": (
            "AWS_ACCESS_KEY_ID=AKIAIOSFODNN7EXAMPLE\n"
            "AWS_SECRET_ACCESS_KEY=wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY\n"
            "STRIPE_API_KEY=sk_live_51AbcdefGHIJKLmnop\n"
        ),
    },
    {
        "path": "src/config.py",
        "content": (
            'API_KEY = "ghp_16CharTokenabcdefghijklmnopqrstuvwxyz"\n'
            'PRIVATE_KEY = """-----BEGIN RSA PRIVATE KEY-----\n'
            "MIIEpAIBAAKCAQEA7fjlQwertyNotARealKeyThisIsOnlyATestSample\n"
            "-----END RSA PRIVATE KEY-----""\"\n"
            'DB_PASSWORD = "s3cr3tPassw0rd123"\n'
        ),
    },
    {
        "path": "src/analytics.js",
        "content": (
            "import mixpanel from 'mixpanel-browser';\n"
            "mixpanel.init('token');\n"
            "function trackPageView() {\n"
            "  gtag('config', 'UA-123456-1');\n"
            "  navigator.geolocation.getCurrentPosition(pos => {\n"
            "    mixpanel.track('location', { lat: pos.coords.latitude });\n"
            "  });\n"
            "}\n"
            "function collectEmails(emailInput) {\n"
            '  const email = document.querySelector(\'input[type="email"]\').value;\n'
            "  fetch('/api/newsletter', { method: 'POST', body: email });\n"
            "}\n"
        ),
    },
    {
        "path": "src/routes.py",
        "content": (
            "from fastapi import FastAPI, Response\n"
            "app = FastAPI()\n"
            "@app.get('/api/checkout')\n"
            "def checkout():\n"
            "    return {'status': 'ok'}\n"
            "@app.post('/api/newsletter')\n"
            "def newsletter(email: str, response: Response):\n"
            "    response.set_cookie('session', 'abc123')\n"
            "    return {'subscribed': True}\n"
        ),
    },
    {
        "path": "assets/logo.svg",
        "content": "<svg xmlns=\"http://www.w3.org/2000/svg\" width=\"32\" height=\"32\"><rect width=\"32\" height=\"32\" fill=\"#0f7\"/></svg>",
    },
    {
        "path": "assets/icon-32.png",
        "content": "",
    },
    {
        "path": "assets/hero.jpg",
        "content": "",
    },
    {
        "path": "README.md",
        "content": "# acme-storefront\n\nSample storefront application.\n",
    },
]

BINARY_EXTENSIONS = {".png", ".jpg", ".jpeg", ".gif", ".ico", ".webp", ".bmp"}


def seeded_inventory() -> list[RepoFile]:
    """Deterministic offline inventory.

    Note: content is held in memory un-redacted so detectors can locate
    secrets; redaction is applied in every finding excerpt (and before any
    text is persisted) so secret values never leave the scanner.
    """
    inventory: list[RepoFile] = []
    for entry in SEED_FILES:
        path = entry["path"]
        binary = (
            "." + path.rsplit(".", 1)[-1].lower() in BINARY_EXTENSIONS
            if "." in path.rsplit("/", 1)[-1]
            else False
        )
        content = "" if binary else entry["content"]
        inventory.append(
            RepoFile(
                path=path,
                content=content,
                sha256=hashlib.sha256(content.encode("utf-8")).hexdigest(),
                binary=binary,
                size=len(content.encode("utf-8")),
            )
        )
    return inventory


# ----------------------------------------------------------------------
# Client
# ----------------------------------------------------------------------


class GitHubClient:
    """Read-only GitHub client with offline seeded fallback."""

    def __init__(
        self,
        token: Optional[str] = None,
        transport: Optional[httpx.BaseTransport] = None,
    ) -> None:
        self._headers = {
            "Accept": "application/vnd.github+json",
            "User-Agent": "compliance-shadow-scanner",
        }
        if token:
            self._headers["Authorization"] = f"Bearer {token}"
        self._transport = transport
        self.last_commit: Optional[str] = None

    def _client(self) -> httpx.Client:
        return httpx.Client(
            timeout=_REQUEST_TIMEOUT, transport=self._transport, headers=self._headers
        )

    def get_repo_metadata(self, owner: str, repo: str) -> dict[str, Any]:
        """Fetch repository metadata (read-only GET)."""
        with self._client() as client:
            response = client.get(f"{API_BASE}/repos/{owner}/{repo}")
            response.raise_for_status()
            return response.json()

    def get_inventory(self, owner: str, repo: str, branch: str = "main") -> list[RepoFile]:
        """Return the (redacted, capped) file inventory, seeded on failure."""
        try:
            metadata = self.get_repo_metadata(owner, repo)
        except (httpx.HTTPError, json.JSONDecodeError) as exc:
            logger.info("GitHub API unreachable (%s); using seeded inventory", exc)
            self.last_commit = "seeded-0000000000000000000000000000000000000000"
            return seeded_inventory()

        size_kb = int(metadata.get("size") or 0)
        if size_kb > MAX_REPO_SIZE_KB:
            raise ValueError(
                f"repository too large to scan ({size_kb} KB > {MAX_REPO_SIZE_KB} KB)"
            )
        default_branch = metadata.get("default_branch") or branch

        try:
            with self._client() as client:
                tree_response = client.get(
                    f"{API_BASE}/repos/{owner}/{repo}/git/trees/{default_branch}",
                    params={"recursive": "1"},
                )
                tree_response.raise_for_status()
                tree = tree_response.json()
        except (httpx.HTTPError, json.JSONDecodeError) as exc:
            logger.info("GitHub tree unreachable (%s); using seeded inventory", exc)
            self.last_commit = "seeded-0000000000000000000000000000000000000000"
            return seeded_inventory()

        self.last_commit = str(tree.get("sha") or "unknown")
        blobs = [
            entry
            for entry in tree.get("tree", [])
            if entry.get("type") == "blob"
        ][:MAX_FILE_COUNT]

        inventory: list[RepoFile] = []
        with self._client() as client:
            for entry in blobs:
                path = entry.get("path", "")
                if not path:
                    continue
                binary = not _is_text(path)
                content = ""
                if not binary:
                    try:
                        raw = client.get(
                            f"{RAW_BASE}/{owner}/{repo}/{default_branch}/{path}"
                        )
                        raw.raise_for_status()
                        if len(raw.content) <= MAX_FILE_BYTES:
                            # Held in memory un-redacted (detectors redact
                            # every excerpt); never persisted raw.
                            content = raw.content.decode("utf-8", errors="replace")
                    except httpx.HTTPError:
                        content = ""
                inventory.append(
                    RepoFile(
                        path=path,
                        content=content,
                        sha256=str(entry.get("sha") or hashlib.sha256(b"").hexdigest()),
                        binary=binary,
                        size=int(entry.get("size") or len(content.encode("utf-8"))),
                    )
                )
        return inventory
