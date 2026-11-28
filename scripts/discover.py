#!/usr/bin/env python3
"""Discover additional regulatory URLs via DuckDuckGo instant answer API.

Outputs JSON to rules/sources_cache/discovery.json with:
  url, title, snippet, date, authority, source_query

Also writes discovered URLs to rules/sources_candidates.json for manual review.
"""

from __future__ import annotations

import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote_plus

import httpx

CACHE_DIR = Path("rules/sources_cache")
DISCOVERY_FILE = CACHE_DIR / "discovery.json"
CANDIDATES_FILE = Path("rules/sources_candidates.json")

DDG_ENDPOINT = "https://api.duckduckgo.com/"

# Search queries for Indian regulatory sources
QUERIES = [
    "site:cbic.gov.in notification GST 2024",
    "site:cbic.gov.in circular customs 2024",
    "site:dgft.gov.in notification foreign trade policy",
    "site:rbi.org.in master direction KYC",
    "site:rbi.org.in master direction NBFC",
    "site:sebi.gov.in LODR regulations 2015",
    "site:sebi.gov.in insider trading regulations",
    "site:mca.gov.in companies act 2013",
    "site:indiacode.nic.in IT Act 2000",
    "site:cert-in.org.in directions 2022",
    "site:fssai.gov.in food safety regulations",
    "site:indiacode.nic.in DPDP Act 2023",
    "site:udyamregistration.gov.in MSME classification",
    "site:incometax.gov.in income tax act",
    "site:gst.gov.in CGST rules",
    "site:labour.gov.in minimum wages act",
    "site:trai.gov.in TCCCPR 2018",
    "site:pfrda.org.in NPS regulations",
]

USER_AGENT = "ComplianceShadow/0.1"
TIMEOUT = 15.0


def _search_ddg(query: str, client: httpx.Client) -> list[dict]:
    """Search DuckDuckGo instant answer API."""
    try:
        resp = client.get(
            DDG_ENDPOINT,
            params={
                "q": query,
                "format": "json",
                "no_html": 1,
                "skip_disambig": 1,
            },
            timeout=TIMEOUT,
        )
        resp.raise_for_status()
        data = resp.json()
    except Exception as e:
        print(f"Query failed: {query} - {e}")
        return []

    results = []
    for topic in data.get("RelatedTopics", []):
        if isinstance(topic, dict) and "FirstURL" in topic:
            results.append(
                {
                    "url": topic["FirstURL"],
                    "title": topic.get("Text", "").split(" - ")[0][:200],
                    "snippet": topic.get("Text", "")[:500],
                    "date": None,
                    "authority": _guess_authority(topic["FirstURL"]),
                    "source_query": query,
                }
            )
        elif isinstance(topic, list):
            for sub in topic:
                if isinstance(sub, dict) and "FirstURL" in sub:
                    results.append(
                        {
                            "url": sub["FirstURL"],
                            "title": sub.get("Text", "").split(" - ")[0][:200],
                            "snippet": sub.get("Text", "")[:500],
                            "date": None,
                            "authority": _guess_authority(sub["FirstURL"]),
                            "source_query": query,
                        }
                    )
    return results


def _guess_authority(url: str) -> str:
    """Guess authority from URL."""
    url_lower = url.lower()
    if "cbic.gov.in" in url_lower:
        return "CBIC"
    elif "dgft.gov.in" in url_lower:
        return "DGFT"
    elif "rbi.org.in" in url_lower:
        return "RBI"
    elif "sebi.gov.in" in url_lower:
        return "SEBI"
    elif "mca.gov.in" in url_lower:
        return "MCA"
    elif "indiacode.nic.in" in url_lower:
        return "IndiaCode"
    elif "cert-in.org.in" in url_lower:
        return "CERT-In"
    elif "fssai.gov.in" in url_lower:
        return "FSSAI"
    elif "gst.gov.in" in url_lower:
        return "GST"
    elif "labour.gov.in" in url_lower:
        return "Labour"
    elif "trai.gov.in" in url_lower:
        return "TRAI"
    elif "pfrda.org.in" in url_lower:
        return "PFRDA"
    return "Unknown"


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true", help="Print queries and exit")
    args = parser.parse_args()

    print(f"Queries to run: {len(QUERIES)}")

    if args.dry_run:
        for q in QUERIES:
            print(f"  {q}")
        return 0

    CACHE_DIR.mkdir(parents=True, exist_ok=True)

    client = httpx.Client(timeout=TIMEOUT, headers={"User-Agent": USER_AGENT})
    all_results = []

    for i, query in enumerate(QUERIES, 1):
        print(f"[{i}/{len(QUERIES)}] {query} ... ", end="", flush=True)
        results = _search_ddg(query, client)
        print(f"{len(results)} results")
        all_results.extend(results)
        time.sleep(1)  # Be polite

    # Deduplicate by URL
    seen = set()
    unique_results = []
    for r in all_results:
        if r["url"] not in seen:
            seen.add(r["url"])
            unique_results.append(r)

    print(f"Total unique results: {len(unique_results)}")

    # Write discovery.json
    discovery_data = {
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "queries": QUERIES,
        "results": unique_results,
    }
    DISCOVERY_FILE.write_text(json.dumps(discovery_data, indent=2))
    print(f"Written to {DISCOVERY_FILE}")

    # Write candidates.json for manual review
    candidates = [{"url": r["url"], "title": r["title"], "authority": r["authority"]} for r in unique_results]
    CANDIDATES_FILE.write_text(json.dumps(candidates, indent=2))
    print(f"Candidates written to {CANDIDATES_FILE}")

    return 0


if __name__ == "__main__":
    sys.exit(main())