#!/usr/bin/env python3
"""Sample 400 new clauses (disjoint from Phase 3a) into labels_phase3b.jsonl."""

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
FILE_3A = ROOT / "rules" / "classifier" / "labels_phase3a.jsonl"
OUT_FILE = ROOT / "rules" / "classifier" / "labels_phase3b.jsonl"
TARGET_TOTAL = 400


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
        if 30 <= len(seg) <= 380:
            key = seg.lower()
            if key not in seen:
                seen.add(key)
                out.append(seg)
    return out


def main() -> int:
    random.seed(43)
    used_texts: set[str] = set()
    used_urls: set[str] = set()
    if FILE_3A.exists():
        for line in FILE_3A.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            used_texts.add(row["text"].strip().lower())
            used_urls.add(row["source_url"])

    unseen_url_buckets: dict[str, list[tuple[str, str]]] = defaultdict(list)
    seen_url_buckets: dict[str, list[tuple[str, str]]] = defaultdict(list)

    for p in sorted(CACHE_DIR.glob("*.txt")):
        if p.name.startswith("FETCH") or p.name.endswith(".csv"):
            continue
        authority, source_url, body = _parse_file(p)
        target_map = seen_url_buckets if source_url in used_urls else unseen_url_buckets
        for clause in _extract_clauses(body):
            if clause.lower() not in used_texts:
                used_texts.add(clause.lower())
                target_map[authority].append((clause, source_url))

    for buckets in (unseen_url_buckets, seen_url_buckets):
        for items in buckets.values():
            random.shuffle(items)

    sampled: list[tuple[str, str]] = []
    for buckets in (unseen_url_buckets, seen_url_buckets):
        auths = sorted(buckets.keys())
        idx_map = {a: 0 for a in auths}
        while len(sampled) < TARGET_TOTAL and auths:
            progressed = False
            for a in auths:
                if idx_map[a] < len(buckets[a]):
                    sampled.append(buckets[a][idx_map[a]])
                    idx_map[a] += 1
                    progressed = True
                    if len(sampled) >= TARGET_TOTAL:
                        break
            if not progressed:
                break

    OUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    with OUT_FILE.open("w", encoding="utf-8") as fh:
        for clause, url in sampled:
            res = classify(clause)
            lbl = res["label"] if res["label"] in LABELS else "other"
            fh.write(
                json.dumps(
                    {
                        "text": clause,
                        "label": lbl,
                        "source_url": url,
                        "labeller": "llm_draft",
                        "reviewed": False,
                    },
                    ensure_ascii=False,
                )
                + "\n"
            )

    print(f"Wrote {len(sampled)} new clauses to {OUT_FILE} (reviewed=False)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
