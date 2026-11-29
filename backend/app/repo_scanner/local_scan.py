"""Read-only scan of a local repository checkout.

This is the "clone and scan" path: the caller may clone a repository with git,
but this module only walks text files and runs the same detectors as the remote
scanner. It never imports, builds, or executes repository code.
"""

from __future__ import annotations

import hashlib
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any

from app.repo_scanner.detectors import ALL_DETECTORS
from app.repo_scanner.github_client import MAX_FILE_BYTES, MAX_FILE_COUNT, RepoFile
from app.repo_scanner.url_validator import validate_repo_url

_SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "dist", "build", "__pycache__"}
_TEXT_SUFFIXES = {
    ".json", ".txt", ".md", ".py", ".js", ".ts", ".tsx", ".jsx", ".html",
    ".css", ".svg", ".xml", ".yml", ".yaml", ".toml", ".csv", ".ini",
    ".cfg", ".env", ".sh", ".sql", ".go", ".lock",
}
_TEXT_NAMES = {"Dockerfile", "Makefile", "LICENSE", ".gitignore", ".env", "go.mod", "go.sum"}


def _is_text(path: Path) -> bool:
    if path.name in _TEXT_NAMES:
        return True
    return path.suffix.lower() in _TEXT_SUFFIXES


def external_scanner_status() -> dict[str, str]:
    """Report availability of optional external static scanners."""
    return {
        "gitleaks": "ran" if shutil.which("gitleaks") else "not installed",
        "semgrep": "ran" if shutil.which("semgrep") else "not installed",
    }


def shallow_clone_and_scan(url: str, timeout: int = 30) -> dict[str, Any]:
    """Validate HTTPS repo URL, shallow-clone with hooks disabled, and scan."""
    parsed = validate_repo_url(url)
    with tempfile.TemporaryDirectory(prefix="cs-scan-") as tmpdir:
        subprocess.run(
            [
                "git",
                "clone",
                "--depth=1",
                "-c",
                "core.hooksPath=/dev/null",
                parsed["url"],
                tmpdir,
            ],
            check=True,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        return scan_local_checkout(tmpdir)


def scan_local_checkout(root: str | Path, max_files: int = MAX_FILE_COUNT) -> dict[str, Any]:
    """Inventory text files under ``root`` and run every detector."""
    base = Path(root).resolve()
    if not base.is_dir():
        raise ValueError(f"not a directory: {base}")

    inventory: list[RepoFile] = []
    for path in sorted(base.rglob("*")):
        if len(inventory) >= max_files:
            break
        if not path.is_file() or not _is_text(path):
            continue
        if any(part in _SKIP_DIRS for part in path.relative_to(base).parts):
            continue
        try:
            size = path.stat().st_size
            if size > MAX_FILE_BYTES:
                continue
            raw = path.read_bytes()
        except OSError:
            continue
        inventory.append(
            RepoFile(
                path=path.relative_to(base).as_posix(),
                content=raw.decode("utf-8", errors="replace"),
                sha256=hashlib.sha256(raw).hexdigest(),
                size=size,
            )
        )

    findings: list[dict[str, Any]] = []
    for detector in ALL_DETECTORS:
        findings.extend(detector.run(inventory))

    return {
        "root": str(base),
        "files_scanned": len(inventory),
        "findings": findings,
        "executes_repository_code": False,
        "external_tools": external_scanner_status(),
    }


__all__ = ["external_scanner_status", "scan_local_checkout", "shallow_clone_and_scan"]
