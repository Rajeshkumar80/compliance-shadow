"""T23/T24: scan a local checkout and a remote inventory without executing code."""

from __future__ import annotations

from pathlib import Path

from app.repo_scanner.github_client import seeded_inventory
from app.repo_scanner.local_scan import scan_local_checkout
from app.repo_scanner.scanner import run_scan


def test_local_checkout_is_scanned_read_only(tmp_path: Path):
    (tmp_path / "package.json").write_text(
        '{"name": "demo", "dependencies": {"react": "18.2.0"}}', encoding="utf-8"
    )
    (tmp_path / "app.js").write_text(
        "document.cookie = 'session=' + token;\n"
        "navigator.geolocation.getCurrentPosition(show);\n",
        encoding="utf-8",
    )
    (tmp_path / ".env").write_text(
        "API_KEY = 'ghp_16CharTokenabcdefghijklmnopqrstuvwxyz'\n", encoding="utf-8"
    )
    # If the scanner ever executed repository code, this file would fail.
    (tmp_path / "danger.py").write_text(
        "raise SystemExit('repository code must never run')\n", encoding="utf-8"
    )
    (tmp_path / ".git").mkdir()
    (tmp_path / ".git" / "config").write_text("secret = not-scanned\n", encoding="utf-8")

    result = scan_local_checkout(tmp_path)

    assert result["executes_repository_code"] is False
    check_ids = {finding["check_id"] for finding in result["findings"]}
    assert "SEC-001" in check_ids
    assert "PD-002" in check_ids
    assert "BHV-003" in check_ids
    assert all(".git/" not in finding["file_path"] for finding in result["findings"])


def test_remote_runner_uses_seeded_inventory_offline():
    class OfflineClient:
        last_commit = "seeded-0000000000000000000000000000000000000000"

        def get_inventory(self, owner, repo, branch="main"):
            return seeded_inventory()

    result = run_scan(
        "https://github.com/example-org/storefront",
        client=OfflineClient(),
        organisation_id="ORG001",
    )
    assert result["repository_url"] == "https://github.com/example-org/storefront"
    assert result["findings"]
    for finding in result["findings"]:
        assert finding["evidence"]
    assert any(finding["requires_human_review"] for finding in result["findings"])
