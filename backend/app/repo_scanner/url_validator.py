"""Repository URL validation — the SSRF allowlist for the repo scanner.

Only ``https://github.com/...`` (optionally ``www.github.com``) URLs are
accepted: scheme must be https, host must be in the allowlist, no userinfo,
no IP literals, and the path must contain at least ``owner/repo``. An
optional ``/tree/<branch>`` segment selects a branch. Everything else is
rejected with a clear error before any network call is made.
"""

from __future__ import annotations

import ipaddress
from typing import Any
from urllib.parse import urlparse

ALLOWED_HOSTS = {"github.com", "www.github.com"}


class InvalidRepoUrlError(ValueError):
    """Raised when a repository URL is outside the SSRF allowlist."""


def validate_repo_url(url: str) -> dict[str, Any]:
    """Validate and parse a GitHub repository URL.

    Returns ``{"owner": str, "repo": str, "branch": str, "url": str}``
    (branch defaults to ``main``). Raises :class:`InvalidRepoUrlError`
    otherwise.
    """
    if not url or not isinstance(url, str):
        raise InvalidRepoUrlError("repository URL is empty or not a string")

    parsed = urlparse(url.strip())

    if parsed.scheme != "https":
        raise InvalidRepoUrlError(
            f"repository URL must use https (got {parsed.scheme or 'none'})"
        )

    host = (parsed.hostname or "").lower()
    if not host:
        raise InvalidRepoUrlError("repository URL has no host")

    # IP-literal rejection (defence in depth alongside the host allowlist).
    try:
        ipaddress.ip_address(host)
        raise InvalidRepoUrlError("repository URL must not use an IP-literal host")
    except ValueError:
        pass

    if host not in ALLOWED_HOSTS:
        raise InvalidRepoUrlError(
            f"host '{host}' is not allowed; only {sorted(ALLOWED_HOSTS)} "
            f"repositories may be scanned (SSRF protection)"
        )

    if parsed.username or parsed.password:
        raise InvalidRepoUrlError("repository URL must not contain credentials")

    segments = [segment for segment in parsed.path.split("/") if segment]
    if len(segments) < 2:
        raise InvalidRepoUrlError(
            "repository URL must include owner and repository name "
            "(https://github.com/<owner>/<repo>)"
        )

    owner, repo = segments[0], segments[1]
    if repo.endswith(".git"):
        repo = repo[: -len(".git")]

    branch = "main"
    if len(segments) >= 4 and segments[2] == "tree":
        branch = segments[3]

    return {
        "owner": owner,
        "repo": repo,
        "branch": branch,
        "url": f"https://{host}/{owner}/{repo}",
    }
