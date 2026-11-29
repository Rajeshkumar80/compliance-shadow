#!/usr/bin/env python3
"""Sample 300 stratified clauses from rules/sources_cache/ and draft labels.

Usage:
    python scripts/prepare_classifier_data.py
"""

from __future__ import annotations

import json
import random
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))

from app.ml.clause_classifier import LABELS, classify  # noqa: E402

CACHE_DIR = ROOT / "rules" / "sources_cache"
OUT_FILE = ROOT / "rules" / "classifier" / "labels_phase3a.jsonl"
TARGET_TOTAL = 300


def _parse_file(path: Path) -> tuple[str, str, str]:
    raw = path.read_text(encoding="utf-8", errors="replace")
    meta: dict[str, str] = {}
    lines = raw.splitlines()
    body_start = 0
    for i, line in enumerate(lines[:10]):
        if line.strip() == "---":
            body_start = i + 1
            break
        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip().lower()] = v.strip()
    body = "\n".join(lines[body_start:]) if body_start else raw
    authority = meta.get("authority", "RBI")
    source_url = meta.get("source_url") or meta.get("url") or "https://www.rbi.org.in"
    return authority, source_url, body


def _extract_clauses(body: str) -> list[str]:
    collapsed = re.sub(r"\s+", " ", body)
    out: list[str] = []
    seen: set[str] = set()
    for seg in re.split(r"(?<=[.!?;])\s+", collapsed):
        seg = seg.strip()
        if 35 <= len(seg) <= 320:
            key = seg.lower()
            if key not in seen:
                seen.add(key)
                out.append(seg)
    return out


def _draft_label(text: str) -> tuple[str, str]:
    # Try local zero-shot bge-small draft (deterministic, no hallucination)
    res = classify(text)
    lbl = res["label"] if res["label"] in LABELS else "other"
    return lbl, "llm_draft"


def main() -> int:
    random.seed(42)
    by_auth: dict[str, list[tuple[str, str]]] = defaultdict(list)

    for p in sorted(CACHE_DIR.glob("*.txt")):
        if p.name.startswith("FETCH") or p.name.endswith(".csv"):
            continue
        authority, source_url, body = _parse_file(p)
        for clause in _extract_clauses(body):
            by_auth[authority].append((clause, source_url))

    # Stratified round-robin sampling across authorities up to TARGET_TOTAL
    for items in by_auth.values():
        random.shuffle(items)

    sampled: list[tuple[str, str, str]] = []
    auths = sorted(by_auth.keys())
    idx_map = {a: 0 for a in auths}
    while len(sampled) < TARGET_TOTAL:
        progressed = False
        for a in auths:
            if idx_map[a] < len(by_auth[a]):
                clause, url = by_auth[a][idx_map[a]]
                idx_map[a] += 1
                sampled.append((clause, url, a))
                progressed = True
                if len(sampled) >= TARGET_TOTAL:
                    break
        if not progressed:
            break

    OUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    with OUT_FILE.open("w", encoding="utf-8") as fh:
        for clause, url, _auth in sampled:
            label, labeller = _draft_label(clause)
            row = {
                "text": clause,
                "label": label,
                "source_url": url,
                "labeller": labeller,
                "reviewed": False,
            }
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")

    print(f"Wrote {len(sampled)} clauses to {OUT_FILE} (reviewed=False)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
