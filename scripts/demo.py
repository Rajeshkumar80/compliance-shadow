#!/usr/bin/env python3
"""End-to-end demo: profile -> document analysis -> findings -> human review.

Runs fully in-process with a temporary SQLite database and no external
services. With ``--scan`` it also runs a static repository scan; the GitHub
client is stubbed to the seeded offline inventory so the demo never depends on
network access.

Usage: python scripts/demo.py [--scan]
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))

POLICY = (
    "Data Protection Policy. We collect personal data with consent from data "
    "principals. We do not notify the Data Protection Board of a personal data "
    "breach. Records are retained for 30 days only. We use reasonable effort to "
    "protect personal data. Cookies are used for analytics."
)


def run_demo(run_scan: bool = False, output: Path | None = None) -> dict:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        db_path = (Path(tmp) / "demo.db").as_posix()
        os.environ["DATABASE_URL"] = f"sqlite:///{db_path}"
        os.environ["SQLITE_PATH"] = db_path
        os.environ["AUTH_REQUIRE_TOKEN"] = "false"
        os.environ["DATA_BACKEND"] = "local"

        from fastapi.testclient import TestClient

        from app.main import app

        with TestClient(app) as client:
            profile = client.post(
                "/api/v1/business-profile",
                json={
                    "legal_name": "Demo Trading Pvt Ltd",
                    "size_class": "small",
                    "sector": "ecommerce",
                    "handles_personal_data": True,
                    "handles_payments": False,
                },
            )
            profile.raise_for_status()

            analysed = client.post(
                "/api/v1/document-checks",
                files={"file": ("data-protection-policy.txt", POLICY.encode(), "text/plain")},
                data={"jurisdiction": "IN"},
            )
            analysed.raise_for_status()
            document_result = analysed.json()

            findings = client.get("/api/v1/findings?limit=100").json()["items"]
            reviewed = None
            if findings:
                first = findings[0]
                review = client.post(
                    f"/api/v1/findings/{first['finding_id']}/review",
                    json={"decision": "approve", "reviewer_note": "Demo reviewer confirmed evidence"},
                )
                review.raise_for_status()
                reviewed = review.json()

            scan_summary = None
            if run_scan:
                from app.repo_scanner.github_client import GitHubClient, seeded_inventory

                GitHubClient.get_inventory = lambda self, *a, **k: seeded_inventory()
                started = client.post(
                    "/api/v1/repo-scans",
                    json={"url": "https://github.com/example-org/storefront", "jurisdiction": "IN"},
                )
                started.raise_for_status()
                job_id = started.json()["job_id"]
                job = client.get(f"/api/v1/repo-scans/{job_id}").json()
                analysis = client.get(f"/api/v1/repo-scans/{job_id}/analysis").json()
                scan_summary = {
                    "job_id": job_id,
                    "status": job["status"],
                    "finding_count": len(job["findings"]),
                    "analysis_count": len(analysis["analysis"]),
                }

    summary = {
        "profile_id": profile.json()["profile_id"],
        "document": {
            "filename": document_result["filename"],
            "rules_considered": document_result["rules_considered"],
            "finding_count": len(document_result["findings"]),
            "requires_human_review": document_result["requires_human_review"],
        },
        "persisted_findings": len(findings),
        "review": reviewed,
        "scan": scan_summary,
        "disclaimer": "Machine-generated. Not legal advice.",
    }

    if output:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--scan", action="store_true", help="also run the offline repo scan")
    args = parser.parse_args()

    output = ROOT / "docs" / "overnight" / "DEMO_RESULTS.json"
    summary = run_demo(run_scan=args.scan, output=output)
    print(json.dumps(summary, indent=2))
    print(f"\nSaved: {output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
