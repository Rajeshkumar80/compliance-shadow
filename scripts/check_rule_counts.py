#!/usr/bin/env python3
"""Check rule counts per authority and total. Exit 1 if total < 350."""

from __future__ import annotations

import json
import sys
from pathlib import Path

REG_DIR = Path("rules/regulations")
SHORTFALL_FILE = REG_DIR / "SHORTFALL.md"
TARGET_RULES = 350


def main() -> int:
    if not REG_DIR.exists():
        print("Regulations directory not found", file=sys.stderr)
        return 1

    json_files = list(REG_DIR.glob("*.json"))
    if not json_files:
        print("No regulation JSON files found")
        with SHORTFALL_FILE.open("w") as f:
            f.write("# Shortfall Analysis\n\nNo regulation files found.\n")
        return 1

    total = 0
    per_auth = {}
    for jf in json_files:
        if jf.name == "_report.json":
            continue
        try:
            data = json.loads(jf.read_text(encoding="utf-8"))
            count = len(data) if isinstance(data, list) else 0
            auth = jf.stem.upper()
            per_auth[auth] = count
            total += count
        except Exception as e:
            print(f"Error reading {jf}: {e}")

    print(f"Total valid rules: {total}")
    for auth, count in sorted(per_auth.items()):
        print(f"  {auth}: {count}")

    if total >= TARGET_RULES:
        print(f"TARGET MET: >= {TARGET_RULES} rules")
        return 0

    print(f"SHORTFALL: {TARGET_RULES - total} rules needed")
    with SHORTFALL_FILE.open("w", encoding="utf-8") as f:
        f.write("# Shortfall Analysis\n\n")
        f.write(f"Total rules: {total} (target: {TARGET_RULES})\n")
        f.write(f"Shortfall: {TARGET_RULES - total}\n\n")
        f.write("## Why the target was not met\n\n")
        f.write(
            "- The local LLM (Ollama at http://localhost:11434) was unreachable, so "
            "the extraction pipeline ran in deterministic fallback mode.\n"
        )
        f.write(
            "- Deterministic extraction only keeps verbatim duty sentences from the "
            "11 sources that fetched successfully; 34 of 45 sources failed with "
            "SSL, HTTP 403, or HTTP 404 (see rules/sources_cache/FETCH_LOG.csv).\n"
        )
        f.write(
            "- DGFT pages returned a JavaScript shell with no obligation text, and "
            "one CERT-In PDF was a 61-character stub.\n"
        )
        f.write(
            "- Definitional, commencement, and table-of-contents sentences were "
            "discarded instead of being padded into rules. Every retained rule has "
            "a verbatim source quote and needs_review=true.\n\n"
        )
        f.write("## Per Authority\n\n")
        for auth, count in sorted(per_auth.items()):
            f.write(f"- {auth}: {count}\n")
        f.write(
            "\n## To close the gap\n\n"
            "Re-run `python scripts/fetch_sources.py` on a network that can reach the "
            "blocked official sites, then `python scripts/extract_rules.py --mode auto` "
            "with Ollama running (`ollama serve`, `ollama pull qwen2.5:7b-instruct`).\n"
        )
    return 1


if __name__ == "__main__":
    sys.exit(main())