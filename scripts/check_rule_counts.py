#!/usr/bin/env python3
"""Check rule counts per authority and total. Exit 1 if total < 300."""

from __future__ import annotations

import json
import sys
from pathlib import Path

REG_DIR = Path("rules/regulations")
SHORTFALL_FILE = REG_DIR / "SHORTFALL.md"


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
            data = json.loads(jf.read_text())
            count = len(data) if isinstance(data, list) else 0
            auth = jf.stem.upper()
            per_auth[auth] = count
            total += count
        except Exception as e:
            print(f"Error reading {jf}: {e}")

    print(f"Total valid rules: {total}")
    for auth, count in sorted(per_auth.items()):
        print(f"  {auth}: {count}")

    if total >= 300:
        print("TARGET MET: >= 300 rules")
        return 0

    print(f"SHORTFALL: {300 - total} rules needed")
    with SHORTFALL_FILE.open("w") as f:
        f.write("# Shortfall Analysis\n\n")
        f.write(f"Total rules: {total} (target: 300)\n")
        f.write(f"Shortfall: {300 - total}\n\n")
        f.write("## Per Authority\n\n")
        for auth, count in sorted(per_auth.items()):
            f.write(f"- {auth}: {count}\n")
        f.write("\n## Zero-yield Sources\n\n")
        f.write("Sources that yielded 0 rules (need manual review):\n")
        # Could cross-reference with sources.yaml
    return 1


if __name__ == "__main__":
    sys.exit(main())