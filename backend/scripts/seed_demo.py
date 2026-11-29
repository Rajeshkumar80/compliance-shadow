"""Seed the local demo database: regulatory sources + a repository scan + impact.

Runs with no cloud keys. Source discovery uses the live DuckDuckGo JSON API
when reachable and the deterministic seeded DGFT/CBIC sources otherwise; the
demo repository scan uses the scanner's seeded inventory (labelled in the DB
via the scan commit hash).

Usage:  python scripts/seed_demo.py
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import httpx  # noqa: E402

from app.compliance.impact_analysis import assess_impact  # noqa: E402
from app.db import local_store  # noqa: E402
from app.db.local_store import DEFAULT_ORG_ID, init_db  # noqa: E402
from app.repository.local_repository import LocalRepository  # noqa: E402
from app.ingestion.duckduckgo import DuckDuckGoClient  # noqa: E402
from app.ingestion.document_fetch import fetch_url  # noqa: E402
from app.ingestion.source_sync import sync_sources  # noqa: E402
from app.repo_scanner.github_client import GitHubClient  # noqa: E402


def main() -> None:
    init_db()
    session = local_store.SessionLocal()
    repository = LocalRepository(session=session)

    try:
        if repository.get_regulatory_change("CHANGE001") is None:
            repository.create_regulatory_change(
                DEFAULT_ORG_ID,
                {
                    "change_id": "CHANGE001",
                    "title": (
                        "DGFT adds documentation requirement for textile "
                        "export shipments"
                    ),
                    "description": (
                        "New DGFT policy circular requires exporters to retain "
                        "proof of export documentation for textile shipments. "
                        "Review shipment records and confirm the document "
                        "checklist before the effective date."
                    ),
                    "status": "proposed",
                    "source_document_id": "SRC001",
                },
            )

        # Regulatory discovery: live if reachable, seeded otherwise.
        duckduckgo = DuckDuckGoClient()
        original_search = duckduckgo.search
        duckduckgo.search = lambda query, **kw: original_search(  # type: ignore[method-assign]
            query, max_results=3, **kw
        )
        http = httpx.Client(timeout=5.0, follow_redirects=True)
        try:
            stored = sync_sources(
                repository,
                organisation_id=DEFAULT_ORG_ID,
                queries=[
                    "DGFT export policy notification",
                    "CBIC customs circular",
                ],
                client=duckduckgo,
                fetcher=lambda url: fetch_url(url, client=http),
            )
        finally:
            http.close()

        # Demo scan: force the deterministic seeded inventory so the demo has
        # findings regardless of GitHub reachability.
        failing_transport = httpx.MockTransport(
            lambda request: httpx.Response(status_code=503)
        )
        from app.repo_scanner.scanner import run_scan

        scan = run_scan(
            "https://github.com/example-org/storefront",
            jurisdiction="IN",
            policy_profile="default",
            repository=repository,
            organisation_id=DEFAULT_ORG_ID,
            client=GitHubClient(transport=failing_transport),
        )

        assessment = assess_impact(
            organisation_id=DEFAULT_ORG_ID,
            regulatory_change_id="CHANGE001",
            shipment_ids=None,
            repository=repository,
        )

        sources, source_total = repository.list_source_documents(
            DEFAULT_ORG_ID, limit=1, offset=0
        )
        _scans, scan_total = repository.list_repository_scans(
            DEFAULT_ORG_ID, limit=1, offset=0
        )
        findings, finding_total = repository.list_repository_findings(
            DEFAULT_ORG_ID, limit=1000, offset=0
        )
        changes, change_total = repository.list_regulatory_changes(
            DEFAULT_ORG_ID, limit=1, offset=0
        )

        print(f"Documents synced this run: {stored}")
        print(f"Source documents:          {source_total}")
        print(f"Regulatory changes:        {change_total}")
        print(f"Repository scans:          {scan_total}")
        print(f"Repository findings:       {finding_total}")
        print(f"Impact findings:           {len(assessment.findings)}")
        print(f"Affected records:          {assessment.affected_records}")
        print(f"Demo scan id:              {scan['scan_id']}")
    finally:
        session.close()


if __name__ == "__main__":
    main()
