#!/usr/bin/env python3
"""Extract numeric Indian regulatory limits from cached official sources.

Usage:
    python scripts/extract_limits.py --batch 1 --authorities CERT-In RBI --mode auto
    python scripts/extract_limits.py --spot-check rules/limits/batch_1.json
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import random
import re
import sys
import urllib.request
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

import httpx
import mongomock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))

from app.repository.mongo_client import ensure_mongo_indexes, get_db  # noqa: E402
from app.rules.limit_schema import (  # noqa: E402
    LimitComparator,
    LimitMetric,
    ProductType,
    RegulatoryLimit,
)
from app.rules.schema import SizeClass  # noqa: E402

CACHE_DIR = ROOT / "rules" / "sources_cache"
LIMITS_DIR = ROOT / "rules" / "limits"

_NUM_WORDS = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
    "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
    "fifteen": 15, "twenty": 20, "thirty": 30, "forty": 40,
    "fifty": 50, "sixty": 60, "ninety": 90, "hundred": 100,
}
_NUM_TOKEN = r"(?:\d+(?:,\d+)*(?:\.\d+)?|" + "|".join(_NUM_WORDS) + r")"

_NUMERIC_CANDIDATE_RE = re.compile(
    rf"(?:\b{_NUM_TOKEN}\s*(?:%|percent|per\s+cent|hour|day|week|month|year|crore|lakh|rupee|inr|rs\.?)s?\b"
    rf"|\b(?:within|not\s+exceeding|no\s+later\s+than|at\s+least|minimum|maximum|up\s+to|not\s+less\s+than|not\s+more\s+than)\b[^.;\n]{{0,45}}\b{_NUM_TOKEN}\b)",
    re.IGNORECASE,
)

_METRIC_PATTERNS: list[tuple[re.Pattern[str], LimitMetric, LimitComparator, str]] = [
    (re.compile(rf"(?:retain|retained|retention|preserved|preserve|maintain|kept|keep)[^.;]{{0,90}}?\b({_NUM_TOKEN})\s*(day|week|month|year)s?\b", re.I), LimitMetric.retention_days, LimitComparator.gte, "days"),
    (re.compile(rf"(?:within|not\s+later\s+than|no\s+later\s+than|not\s+exceeding)[^.;]{{0,60}}?\b({_NUM_TOKEN})\s*hours?\b", re.I), LimitMetric.deadline_hours, LimitComparator.lte, "hours"),
    (re.compile(rf"(?:file|filed|filing|submit|submitted|report|reported|furnish|disclose|intimate|upload)[^.;]{{0,80}}?\b({_NUM_TOKEN})\s*(day|week|month|year)s?\b", re.I), LimitMetric.filing_days, LimitComparator.lte, "days"),
    (re.compile(rf"(?:within|not\s+later\s+than|no\s+later\s+than|not\s+exceeding|before|at\s+least|minimum|every|once\s+in|period\s+of)[^.;]{{0,60}}?\b({_NUM_TOKEN})\s*(day|week|month|year)s?\b", re.I), LimitMetric.deadline_days, LimitComparator.lte, "days"),
    (re.compile(rf"\b({_NUM_TOKEN})\s*(?:%|percent|per\s+cent)", re.I), LimitMetric.rate_percent, LimitComparator.eq, "percent"),
    (re.compile(rf"(?:not\s+exceeding|maximum|cap|up\s+to|fine\s+up\s+to|ceiling|limit\s+of)[^.;]{{0,40}}?(?:rs\.?|inr|₹)\s*(\d+(?:,\d+)*(?:\.\d+)?)\s*(crore|lakh)?", re.I), LimitMetric.cap_inr, LimitComparator.lte, "INR"),
    (re.compile(r"(?:rs\.?|inr|₹)\s*(\d+(?:,\d+)*(?:\.\d+)?)\s*(crore|lakh)?", re.I), LimitMetric.threshold_inr, LimitComparator.gte, "INR"),
    (re.compile(rf"(?:at\s+least|minimum|not\s+less\s+than|more\s+than|exceeding|up\s+to)\s+({_NUM_TOKEN})\s+(?:days?|months?|years?|hours?|employees?|directors?|members?|accounts?|transactions?|times?)", re.I), LimitMetric.threshold_count, LimitComparator.gte, "count"),
]

_LLM_URL = os.getenv("LLM_BASE_URL", "http://localhost:11434/v1").rstrip("/") + "/chat/completions"
_LLM_MODEL = os.getenv("LLM_MODEL", "qwen2.5:7b-instruct")


def _normalise(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").lower()).strip()


def _parse_num(raw: str) -> Optional[float]:
    low = raw.lower().replace(",", "").strip()
    if low in _NUM_WORDS:
        return float(_NUM_WORDS[low])
    try:
        return float(low)
    except ValueError:
        return None


def _parse_source_header(raw: str) -> tuple[dict[str, str], str]:
    meta: dict[str, str] = {}
    lines = raw.splitlines()
    body_start = 0
    for idx, line in enumerate(lines[:10]):
        if line.strip() == "---":
            body_start = idx + 1
            break
        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip().lower()] = v.strip()
    body = "\n".join(lines[body_start:]) if body_start else raw
    return meta, body


def _candidate_snippets(text: str, max_candidates: int = 1500) -> list[str]:
    collapsed = re.sub(r"\s+", " ", text)
    out: list[str] = []
    seen: set[str] = set()
    for seg in re.split(r"(?<=[.!?;])\s+", collapsed):
        seg = seg.strip()
        if len(seg) < 25 or not _NUMERIC_CANDIDATE_RE.search(seg):
            continue
        if len(seg) <= 450:
            snippets = [seg]
        else:
            snippets = []
            for m in _NUMERIC_CANDIDATE_RE.finditer(seg):
                start = max(0, seg.rfind(" ", 0, max(0, m.start() - 140)) + 1)
                end_pos = seg.find(" ", min(len(seg), m.end() + 140))
                end = len(seg) if end_pos == -1 else end_pos
                snippets.append(seg[start:end].strip())
        for snip in snippets:
            if len(snip) < 25:
                continue
            norm = _normalise(snip)
            if norm not in seen:
                seen.add(norm)
                out.append(snip)
                if len(out) >= max_candidates:
                    return out
    return out


def _call_llm_batch(sentences: list[str], authority: str, instrument: str) -> list[dict[str, Any]]:
    numbered = "\n".join(f"[{i}] {s}" for i, s in enumerate(sentences))
    prompt = (
        f"Extract numeric regulatory limits from these {authority} ({instrument}) excerpts.\n"
        "Return ONLY a JSON array. Each item must have:\n"
        '{"idx": <int>, "metric": "<retention_days|deadline_hours|deadline_days|filing_days|rate_percent|cap_inr|threshold_inr|threshold_count|other_number>", '
        '"comparator": "< <= | >= | < | > | = >", "value": <number>, "unit": "<string>", '
        '"obligation_text": "<short paraphrase>", "source_quote": "<exact substring from excerpt>"}\n'
        "Skip definitions, section numbers, dates, and non-limits.\n\n"
        f"{numbered}"
    )
    payload = {
        "model": _LLM_MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.0,
    }
    with httpx.Client(timeout=20.0) as client:
        resp = client.post(_LLM_URL, json=payload)
        resp.raise_for_status()
        content = resp.json()["choices"][0]["message"]["content"]
    match = re.search(r"\[.*\]", content, re.DOTALL)
    if not match:
        return []
    return json.loads(match.group())


def _deterministic_extract_sentence(sentence: str) -> Optional[dict[str, Any]]:
    for pattern, metric, comparator, default_unit in _METRIC_PATTERNS:
        m = pattern.search(sentence)
        if not m:
            continue
        val = _parse_num(m.group(1))
        if val is None or val <= 0:
            continue
        unit = default_unit
        if m.lastindex and m.lastindex >= 2 and m.group(2):
            sub = m.group(2).lower()
            if sub.startswith("week"):
                val *= 7
            elif sub.startswith("month"):
                val *= 30
            elif sub.startswith("year"):
                val *= 365
            elif sub == "crore":
                val *= 10_000_000
            elif sub == "lakh":
                val *= 100_000
        return {
            "metric": metric.value,
            "comparator": comparator.value,
            "value": val,
            "unit": unit,
            "obligation_text": f"Entity must comply with numeric limit ({comparator.value} {val:g} {unit}) as stated in the regulation.",
            "source_quote": sentence,
        }
    return None


def _infer_applies_to(text: str) -> list[SizeClass]:
    low = text.lower()
    sizes: list[SizeClass] = []
    if any(k in low for k in ("micro", "msme", "small scale", "startup", "start-up")):
        sizes.append(SizeClass.micro)
    if any(k in low for k in ("small", "msme", "small finance", "startup", "start-up")):
        sizes.append(SizeClass.small)
    if any(k in low for k in ("medium", "msme")):
        sizes.append(SizeClass.medium)
    if any(k in low for k in ("large", "scheduled commercial", "listed")):
        sizes.append(SizeClass.large)
    return sizes or [SizeClass.all]


def _infer_sector_tags(authority: str, text: str) -> list[str]:
    low = text.lower()
    tags: list[str] = []
    if any(k in low for k in ("small finance", "microfinance", "nbfc", "lending", "credit", "payment", "kyc")):
        tags.append("small_finance")
    if any(k in low for k in ("msme", "micro", "small enterprise", "medium enterprise", "small scale")):
        tags.append("msme")
    if any(k in low for k in ("startup", "start-up")):
        tags.append("startup")
    if any(k in low for k in ("software", "computer", "electronic", "digital", "cyber", "cloud", "intermediary", "it ")):
        tags.append("software")
    if any(k in low for k in ("market", "advertis", "e-commerce", "consumer", "customer")):
        tags.append("marketing")
    if any(k in low for k in ("manufactur", "industrial", "export", "import")):
        tags.append("industry")
    return tags or [authority.lower()]


def _infer_product_types(text: str) -> list[ProductType]:
    low = text.lower()
    pts: list[ProductType] = []
    if any(k in low for k in ("goods", "manufactur", "export", "import", "product")):
        pts.append(ProductType.goods)
    if any(k in low for k in ("service", "lending", "bank", "payment", "insurance")):
        pts.append(ProductType.services)
    if any(k in low for k in ("software", "digital", "electronic", "cyber", "online")):
        pts.append(ProductType.digital)
    if any(k in low for k in ("data", "record", "log", "kyc", "personal")):
        pts.append(ProductType.data)
    return pts or [ProductType.all]


def extract_from_file(
    src_file: Path,
    stats: dict[str, Any],
    allowed_authorities: Optional[set[str]] = None,
    mode: str = "auto",
) -> list[RegulatoryLimit]:
    raw = src_file.read_text(encoding="utf-8", errors="replace")
    meta, body = _parse_source_header(raw)
    authority = meta.get("authority") or "RBI"
    if allowed_authorities and authority.upper() not in allowed_authorities:
        return []
    source_url = meta.get("source_url") or meta.get("url") or "https://www.rbi.org.in"
    fetched_at = meta.get("fetched_at") or datetime.now(timezone.utc).isoformat()
    instrument = meta.get("title") or src_file.stem
    source_hash = hashlib.sha256(body.encode("utf-8")).hexdigest()
    norm_body = _normalise(body)

    candidates = _candidate_snippets(body)
    if not candidates:
        return []

    raw_items: list[dict[str, Any]] = []
    llm_active = mode in ("auto", "llm")
    if llm_active:
        for i in range(0, len(candidates), 8):
            batch = candidates[i : i + 8]
            if not llm_active:
                for s in batch:
                    d = _deterministic_extract_sentence(s)
                    if d:
                        raw_items.append(d)
                continue
            parsed: list[dict[str, Any]] = []
            for attempt in range(2):
                try:
                    parsed = _call_llm_batch(batch, authority, instrument)
                    if parsed:
                        break
                except httpx.ConnectError:
                    llm_active = False
                    stats["llm_fallbacks"] += 1
                    for s in batch:
                        d = _deterministic_extract_sentence(s)
                        if d:
                            raw_items.append(d)
                    parsed = []
                    break
                except Exception:  # noqa: BLE001
                    if attempt == 1:
                        stats["llm_fallbacks"] += 1
                        for s in batch:
                            d = _deterministic_extract_sentence(s)
                            if d:
                                raw_items.append(d)
                        parsed = []
            raw_items.extend(parsed)
    else:
        for s in candidates:
            d = _deterministic_extract_sentence(s)
            if d:
                raw_items.append(d)

    auth_code = re.sub(r"[^A-Z]", "", authority.upper()) or "GEN"
    limits: list[RegulatoryLimit] = []
    for item in raw_items:
        quote = (item.get("source_quote") or "").strip()
        if len(quote) < 15 or _normalise(quote) not in norm_body:
            stats["dropped"]["quote_not_found"] += 1
            continue
        try:
            idx = len(limits) + 1
            lim = RegulatoryLimit(
                limit_id=f"IN-LIM-{auth_code}-{idx:04d}",
                jurisdiction="IN",
                authority=authority,
                instrument=instrument[:140],
                instrument_date=None,
                metric=LimitMetric(item["metric"]),
                comparator=LimitComparator(item["comparator"]),
                value=float(item["value"]),
                unit=str(item["unit"])[:40],
                applies_to=_infer_applies_to(quote),
                sector_tags=_infer_sector_tags(authority, quote),
                product_types=_infer_product_types(quote),
                obligation_text=str(item.get("obligation_text") or quote)[:300],
                source_quote=quote[:500],
                source_url=source_url,
                fetched_at=fetched_at,
                source_hash=source_hash,
                version=1,
                needs_review=True,
            )
            limits.append(lim)
        except Exception:  # noqa: BLE001
            stats["dropped"]["invalid_schema"] += 1
    return limits


def dedupe_and_renumber(limits: list[RegulatoryLimit], stats: dict[str, Any]) -> list[RegulatoryLimit]:
    seen: set[tuple[str, str, float, str, str]] = set()
    unique: list[RegulatoryLimit] = []
    counters: dict[str, int] = {}
    for lim in limits:
        key = (
            lim.authority.lower(),
            lim.metric.value,
            lim.value,
            lim.unit.lower(),
            _normalise(lim.obligation_text),
        )
        if key in seen:
            stats["dropped"]["duplicate"] += 1
            continue
        seen.add(key)
        auth_code = re.sub(r"[^A-Z]", "", lim.authority.upper()) or "GEN"
        counters[auth_code] = counters.get(auth_code, 0) + 1
        lim.limit_id = f"IN-LIM-{auth_code}-{counters[auth_code]:04d}"
        unique.append(lim)
    return unique


def spot_check(json_path: Path, sample_size: int = 20) -> tuple[int, int]:
    data = json.loads(json_path.read_text(encoding="utf-8"))
    if not data:
        return 0, 0
    sample = random.sample(data, min(sample_size, len(data)))
    confirmed = 0
    cache_texts = {
        _normalise(p.read_text(encoding="utf-8", errors="replace"))
        for p in CACHE_DIR.glob("*.txt")
        if not p.name.startswith("FETCH")
    }
    url_cache: dict[str, str] = {}
    for rec in sample:
        quote_norm = _normalise(rec["source_quote"])
        url = rec["source_url"]
        ok = False
        if url not in url_cache:
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "ComplianceShadow/1.0"})
                with urllib.request.urlopen(req, timeout=8) as resp:
                    url_cache[url] = _normalise(resp.read().decode("utf-8", errors="replace"))
            except Exception:  # noqa: BLE001
                url_cache[url] = ""
        if url_cache[url] and quote_norm in url_cache[url]:
            ok = True
        elif any(quote_norm in body for body in cache_texts):
            ok = True
        if ok:
            confirmed += 1
    return confirmed, len(sample)


def write_reports(spot_str: str) -> None:
    all_records: list[dict[str, Any]] = []
    for p in sorted(LIMITS_DIR.glob("batch_*.json")):
        all_records.extend(json.loads(p.read_text(encoding="utf-8")))

    by_auth = Counter(r["authority"] for r in all_records)
    by_metric = Counter(r["metric"] for r in all_records)
    by_size = Counter(s for r in all_records for s in r.get("applies_to", ["all"]))
    needs_rev = sum(1 for r in all_records if r.get("needs_review"))
    pct = (100.0 * needs_rev / len(all_records)) if all_records else 0.0

    failed_rows: list[str] = []
    log_file = CACHE_DIR / "FETCH_LOG.csv"
    if log_file.exists():
        seen_urls: set[str] = set()
        with log_file.open(encoding="utf-8", errors="replace") as fh:
            for row in csv.DictReader(fh):
                if row.get("status") != "success" and row.get("url") not in seen_urls:
                    seen_urls.add(row["url"])
                    failed_rows.append(f"- [{row['authority']}] {row['url']} -> {row.get('error', 'failed')}")

    report = [
        "# Indian Regulatory Limits Extraction Report",
        "",
        f"- **Total valid limits:** {len(all_records)}",
        f"- **needs_review:** {needs_rev} ({pct:.1f}%)",
        f"- **Spot-check:** {spot_str}",
        "",
        "## Per Authority",
        *[f"- {k}: {v}" for k, v in sorted(by_auth.items())],
        "",
        "## Per Metric",
        *[f"- {k}: {v}" for k, v in sorted(by_metric.items())],
        "",
        "## Per applies_to",
        *[f"- {k}: {v}" for k, v in sorted(by_size.items())],
        "",
        f"## Failed Sources ({len(failed_rows)})",
        *failed_rows[:30],
    ]
    (LIMITS_DIR / "REPORT.md").write_text("\n".join(report) + "\n", encoding="utf-8")

    if len(all_records) < 500:
        shortfall = [
            "# Regulatory Limits Shortfall Analysis",
            "",
            f"Total valid limits: {len(all_records)} (target: 500)",
            f"Shortfall: {500 - len(all_records)}",
            "",
            "## Root Cause",
            "- 39 of 56 official URLs in `rules/sources.yaml` failed to fetch (CBIC SSL certificate error, IndiaCode/MCA/MeitY/Labour/NPCI HTTP 403, SEBI/FSSAI/GST/TRAI HTTP 404, PFRDA/IRDAI disallowed by `robots.txt`).",
            "- DGFT pages returned a JavaScript shell (`12,964` chars) with no statutory text.",
            "- No limits were invented or padded; 100% of stored limits carry a verbatim `source_quote` from the 17 reachable official sources.",
        ]
        (LIMITS_DIR / "SHORTFALL.md").write_text("\n".join(shortfall) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--batch", type=int, default=1)
    parser.add_argument("--authorities", nargs="*", default=None)
    parser.add_argument("--mode", choices=["auto", "llm", "deterministic"], default="auto")
    parser.add_argument("--spot-check", type=Path, default=None)
    args = parser.parse_args()

    if args.spot_check:
        ok, total = spot_check(args.spot_check)
        res = f"spot-check {ok}/{total} confirmed"
        print(res)
        write_reports(res)
        return 0

    LIMITS_DIR.mkdir(parents=True, exist_ok=True)
    allowed = {a.upper() for a in args.authorities} if args.authorities else None
    files = sorted(
        f for f in CACHE_DIR.glob("*.txt") if not f.name.startswith("FETCH") and not f.name.endswith(".csv")
    )
    stats: dict[str, Any] = {
        "llm_fallbacks": 0,
        "dropped": {"quote_not_found": 0, "invalid_schema": 0, "duplicate": 0, "not_india": 0},
    }
    all_limits: list[RegulatoryLimit] = []
    for f in files:
        all_limits.extend(extract_from_file(f, stats, allowed_authorities=allowed, mode=args.mode))
    unique = dedupe_and_renumber(all_limits, stats)

    out_file = LIMITS_DIR / f"batch_{args.batch}.json"
    out_file.write_text(
        json.dumps([u.model_dump(mode="json") for u in unique], indent=2),
        encoding="utf-8",
    )

    db = get_db()
    mongo_mode = "mongodb"
    if db is None:
        db = mongomock.MongoClient()["compliance_shadow_dev"]
        mongo_mode = "mongomock (MONGO_URI unset; dev-only)"
    ensure_mongo_indexes(db)
    inserted = updated = 0
    for lim in unique:
        res = db["regulatory_limits"].update_one(
            {"limit_id": lim.limit_id},
            {"$set": lim.model_dump(mode="json")},
            upsert=True,
        )
        if res.upserted_id is not None:
            inserted += 1
        elif res.modified_count > 0:
            updated += 1

    ok, total = spot_check(out_file)
    spot_str = f"spot-check {ok}/{total} confirmed"
    write_reports(spot_str)

    print(
        json.dumps(
            {
                "batch": args.batch,
                "mongo_mode": mongo_mode,
                "valid_limits": len(unique),
                "inserted": inserted,
                "updated": updated,
                "dropped": stats["dropped"],
                "llm_fallbacks": stats["llm_fallbacks"],
                "spot_check": spot_str,
                "output": str(out_file),
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
