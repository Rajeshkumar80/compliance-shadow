"""Gate G1 verification: every extracted rule's source_quote must appear verbatim
in its cached official source text after whitespace and case normalisation.
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from bs4 import BeautifulSoup


ROOT = Path(__file__).resolve().parents[2]
REG_DIR = ROOT / "rules" / "regulations"
CACHE_DIR = ROOT / "rules" / "sources_cache"


def _normalise(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").strip().lower())


def _load_cached_sources() -> dict[str, str]:
    """Map source_url and sha256 source_hash -> normalised text."""
    by_key: dict[str, str] = {}
    for path in CACHE_DIR.glob("*.txt"):
        raw = path.read_text(encoding="utf-8", errors="ignore")
        source_url = ""
        for line in raw.splitlines()[:10]:
            if line.startswith("SOURCE_URL: "):
                source_url = line[12:].strip()
        body = raw.split("\n---\n", 1)[1] if "\n---\n" in raw else raw
        if "<html" in body.lower() or "<!doctype" in body.lower():
            try:
                body = BeautifulSoup(body, "lxml").get_text(" ")
            except Exception:
                body = re.sub(r"<[^>]+>", " ", body)
        norm = _normalise(body)
        source_hash = hashlib.sha256(body.encode("utf-8")).hexdigest()
        if source_url:
            by_key[source_url] = norm
        by_key[source_hash] = norm
    return by_key


def test_every_regulation_rule_has_verbatim_quote_in_cached_source() -> None:
    sources = _load_cached_sources()
    assert sources, "No cached source files found in rules/sources_cache/"

    rule_files = [p for p in REG_DIR.glob("*.json") if p.name != "_report.json"]
    assert rule_files, "No regulation JSON files found in rules/regulations/"

    checked = 0
    for jf in rule_files:
        rules = json.loads(jf.read_text(encoding="utf-8"))
        for rule in rules:
            quote = _normalise(rule["source_quote"])
            source_text = sources.get(rule.get("source_hash", "")) or sources.get(
                rule.get("source_url", "")
            )
            assert source_text is not None, (
                f"Cached source missing for {rule['id']} ({rule.get('source_url')})"
            )
            assert quote in source_text, (
                f"Rule {rule['id']} quote not found verbatim in cached source"
            )
            checked += 1

    assert checked > 0
