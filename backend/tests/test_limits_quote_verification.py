"""Verify 100% of stored regulatory_limits have verbatim source_quotes in cached sources."""

from __future__ import annotations

import json
import re
from pathlib import Path

from app.rules.limit_schema import RegulatoryLimit

ROOT = Path(__file__).resolve().parents[2]
CACHE_DIR = ROOT / "rules" / "sources_cache"
LIMITS_DIR = ROOT / "rules" / "limits"


def _normalise(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").lower()).strip()


def test_every_regulatory_limit_has_verbatim_quote_in_cached_source():
    limit_files = sorted(LIMITS_DIR.glob("batch_*.json"))
    assert limit_files, "No rules/limits/batch_*.json files found"

    cached_bodies = [
        _normalise(p.read_text(encoding="utf-8", errors="replace"))
        for p in CACHE_DIR.glob("*.txt")
        if not p.name.startswith("FETCH") and not p.name.endswith(".csv")
    ]
    assert cached_bodies, "No cached source texts found"

    total = 0
    for lf in limit_files:
        records = json.loads(lf.read_text(encoding="utf-8"))
        for rec in records:
            lim = RegulatoryLimit(**rec)
            assert lim.jurisdiction == "IN"
            q = _normalise(lim.source_quote)
            assert any(q in body for body in cached_bodies), (
                f"Quote not found for {lim.limit_id}: {lim.source_quote[:80]}"
            )
            total += 1
    assert total > 0
