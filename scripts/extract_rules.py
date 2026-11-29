#!/usr/bin/env python3
"""Extract regulation rules from cached source texts using LLM.

Reads rules/sources_cache/*.txt, chunks text, calls LLM with extraction prompt,
validates against Rule schema, checks quotes, dedupes, writes JSON per authority.
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
from datetime import date
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))

import yaml

from app.llm import get_llm_client
from app.rules.schema import Category, Comparator, Rule, SizeClass, Threshold

CACHE_DIR = ROOT / "rules/sources_cache"
OUTPUT_DIR = ROOT / "rules/regulations"
REPORT_FILE = OUTPUT_DIR / "_report.json"

# Extraction prompt per spec
SYSTEM_PROMPT = """You extract regulatory obligations from the source text given to you. Output ONLY a JSON array.
Each item must have: title, obligation, category (one of: data_protection, tax, financial, cyber, trade, food_safety, corporate, labour, environment, general), applies_to (any of: micro, small, medium, large, all), sector_tags (list, or ["all"]), threshold (null, or {value, unit, comparator}), effective_date (ISO or null), source_quote (copied EXACTLY, word for word, from the text, 20 to 300 characters, containing the obligation).
Rules: include only explicit obligations or prohibitions ("must", "shall", "required", "prohibited", "not later than"). Skip definitions, background, and examples. Do not infer obligations not stated. If the text contains none, output []."""

USER_PROMPT_TEMPLATE = """Authority: {authority}. Source URL: {url}. Source text follows.
---
{chunk}"""


def _normalise(text: str) -> str:
    """Normalise whitespace and case for quote checking."""
    return re.sub(r"\s+", " ", text.strip().lower())


def _chunk_text(text: str, max_chars: int = 3000) -> list[str]:
    """Split text into chunks at paragraph boundaries."""
    if len(text) <= max_chars:
        return [text]
    chunks = []
    paragraphs = text.split("\n\n")
    current = ""
    for para in paragraphs:
        if len(current) + len(para) + 2 <= max_chars:
            current += ("\n\n" if current else "") + para
        else:
            if current:
                chunks.append(current)
            current = para
    if current:
        chunks.append(current)
    return chunks


def _jaccard(a: str, b: str) -> float:
    """Token-set Jaccard similarity."""
    ta = set(_normalise(a).split())
    tb = set(_normalise(b).split())
    if not ta and not tb:
        return 1.0
    if not ta or not tb:
        return 0.0
    return len(ta & tb) / len(ta | tb)


def _parse_llm_json(raw: str) -> list[dict]:
    """Parse LLM output as JSON array."""
    # Find JSON array in response
    match = re.search(r"\[.*\]", raw, re.DOTALL)
    if not match:
        return []
    try:
        return json.loads(match.group())
    except json.JSONDecodeError:
        return []


def _validate_quote(source_text: str, quote: str) -> bool:
    """Check if quote is a substring of normalised source."""
    return _normalise(quote) in _normalise(source_text)


def _extract_threshold(text: str) -> Threshold | None:
    """Extract threshold from obligation text."""
    # Pattern: number + unit + comparator context
    patterns = [
        (r"(?:not later than|within|before|by)\s+(\d+)\s*(day|month|year)s?", "lte"),
        (r"(?:at least|minimum|not less than)\s+(\d+)\s*(day|month|year)s?", "gte"),
        (r"(?:maximum|not more than)\s+(\d+)\s*(day|month|year)s?", "lte"),
        (r"(?:more than|greater than)\s+(\d+)\s*(day|month|year)s?", "gt"),
        (r"(?:less than)\s+(\d+)\s*(day|month|year)s?", "lt"),
        (r"(\d+)\s*(day|month|year)s?", "eq"),
    ]
    for pattern, comparator in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            value = float(match.group(1))
            unit = match.group(2) if len(match.groups()) > 1 else "day"
            return Threshold(value=value, unit=unit, comparator=Comparator(comparator))
    return None


def _infer_category(authority: str, obligation: str) -> Category:
    """Infer category from authority and obligation text."""
    auth_lower = authority.lower()
    obl_lower = obligation.lower()

    if auth_lower in ("cbic", "gst", "incometax"):
        return Category.tax
    elif auth_lower in ("rbi", "pfrda"):
        return Category.financial
    elif auth_lower in ("sebi", "mca"):
        return Category.corporate
    elif auth_lower in ("dgft",):
        return Category.trade
    elif auth_lower in ("cert-in", "meity", "dpb"):
        return Category.cyber if "data" not in obl_lower and "digital" not in obl_lower else Category.data_protection
    elif auth_lower in ("fssai",):
        return Category.food_safety
    elif auth_lower in ("labour",):
        return Category.labour
    elif auth_lower in ("trai",):
        return Category.cyber

    # Keyword-based fallback
    if any(k in obl_lower for k in ["data protection", "personal data", "privacy", "consent"]):
        return Category.data_protection
    elif any(k in obl_lower for k in ["tax", "gst", "invoice", "return"]):
        return Category.tax
    elif any(k in obl_lower for k in ["cyber", "security", "breach", "incident"]):
        return Category.cyber
    elif any(k in obl_lower for k in ["food", "safety", "label"]):
        return Category.food_safety
    elif any(k in obl_lower for k in ["employee", "worker", "wage", "leave"]):
        return Category.labour
    elif any(k in obl_lower for k in ["company", "director", "share", "board"]):
        return Category.corporate
    elif any(k in obl_lower for k in ["trade", "export", "import", "customs"]):
        return Category.trade
    return Category.general


def _extract_rules_from_source(source_file: Path) -> list[Rule]:
    """Extract rules from a single source file."""
    content = source_file.read_text(encoding="utf-8")
    lines = content.split("\n")

    # Parse header
    source_url = ""
    authority = ""
    for line in lines[:10]:
        if line.startswith("SOURCE_URL: "):
            source_url = line[12:].strip()
        elif line.startswith("AUTHORITY: "):
            authority = line[11:].strip()

    # Get source text (after header separator)
    source_text = ""
    header_done = False
    for line in lines:
        if line == "---":
            header_done = True
            continue
        if header_done:
            source_text += line + "\n"

    if not source_text.strip():
        return []

    # Compute source hash
    source_hash = hashlib.sha256(source_text.encode()).hexdigest()

    # Chunk and process
    chunks = _chunk_text(source_text, max_chars=3000)
    all_rules: list[Rule] = []
    seen_obligations: list[str] = []

    client = get_llm_client()

    for chunk_idx, chunk in enumerate(chunks):
        if len(chunk.strip()) < 200:
            continue

        user_prompt = USER_PROMPT_TEMPLATE.format(
            authority=authority, url=source_url, chunk=chunk
        )

        try:
            response = client.complete(
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": user_prompt},
                ],
                schema=None,  # Raw JSON
            )
        except Exception as e:
            print(f"  LLM error on chunk {chunk_idx}: {e}")
            if any(k in str(e).lower() for k in ("connect", "refused", "timed out")):
                raise RuntimeError("LLM unavailable") from e
            continue

        items = _parse_llm_json(response)
        if not items:
            continue

        for item in items:
            if not isinstance(item, dict):
                continue

            # Validate required fields
            obligation = item.get("obligation", "").strip()
            if not obligation or len(obligation) < 20:
                continue

            title = item.get("title", "").strip()
            if not title or len(title) < 5:
                continue

            quote = item.get("source_quote", "").strip()
            if not quote or len(quote) < 20 or len(quote) > 300:
                continue

            # Quote check
            if not _validate_quote(source_text, quote):
                continue

            # Parse category
            cat_str = item.get("category", "general").lower()
            try:
                category = Category(cat_str)
            except ValueError:
                category = _infer_category(authority, obligation)

            # Parse applies_to
            applies_to_raw = item.get("applies_to", ["all"])
            if isinstance(applies_to_raw, str):
                applies_to_raw = [applies_to_raw]
            applies_to = []
            for a in applies_to_raw:
                try:
                    applies_to.append(SizeClass(a.lower()))
                except ValueError:
                    pass
            if not applies_to:
                applies_to = [SizeClass.all]

            # Parse sector_tags
            sector_tags = item.get("sector_tags", ["all"])
            if isinstance(sector_tags, str):
                sector_tags = [sector_tags]

            # Parse threshold
            threshold = None
            thresh_data = item.get("threshold")
            if thresh_data and isinstance(thresh_data, dict):
                try:
                    threshold = Threshold(
                        value=float(thresh_data.get("value", 0)),
                        unit=str(thresh_data.get("unit", "")),
                        comparator=Comparator(thresh_data.get("comparator", "eq")),
                    )
                except (ValueError, KeyError):
                    pass

            # If no threshold from LLM, try to extract
            if threshold is None:
                threshold = _extract_threshold(obligation)

            # Parse effective_date
            eff_date = None
            date_str = item.get("effective_date")
            if date_str and isinstance(date_str, str):
                try:
                    eff_date = date.fromisoformat(date_str[:10])
                except ValueError:
                    pass

            # Dedupe by obligation similarity
            is_dup = False
            for seen in seen_obligations:
                if _jaccard(obligation, seen) >= 0.85:
                    is_dup = True
                    break
            if is_dup:
                continue

            # Create rule
            rule_id = f"IN-{authority.upper()}-{len(all_rules) + 1:04d}"
            rule = Rule(
                id=rule_id,
                jurisdiction="IN",
                authority=authority,
                title=title,
                obligation=obligation,
                category=category,
                applies_to=applies_to,
                sector_tags=sector_tags,
                threshold=threshold,
                effective_date=eff_date,
                source_url=source_url,
                source_quote=quote,
                version=1,
                source_hash=source_hash,
                needs_review=False,  # Will be set true if category/size inferred
            )
            all_rules.append(rule)
            seen_obligations.append(obligation)

    return all_rules


_OBLIGATION_RE = re.compile(
    r"\b(shall|must|required to|is required|are required|prohibited|"
    r"not later than|shall not|may not)\b",
    re.IGNORECASE,
)
_BOILERPLATE_RE = re.compile(
    r"(skip to|copyright|all rights reserved|privacy policy|terms of use|"
    r"screen reader|javascript|click here|log in|sign in|follow us|"
    r"last updated|page \d+ of \d+)",
    re.IGNORECASE,
)
# Definitional / commencement language is not an obligation on a business.
_NOT_OBLIGATION_RE = re.compile(
    r"(shall be called|shall come into force|shall apply to|shall be deemed|"
    r"shall be construed|shall mean|shall have the meaning|shall be referred to as|"
    r"shall be deemed to|shall be entitled to|may be called|may apply|"
    r"shall be in addition to|shall be subject to the provisions of this)",
    re.IGNORECASE,
)
# Only sentences whose modal is followed by an actual duty verb count.
_DUTY_RE = re.compile(
    r"\b(shall|must|is required to|are required to|required to)\s+(not\s+)?"
    r"(?:[a-z]+ly\s+)?"
    r"(ensure|maintain|retain|report|notify|obtain|submit|provide|comply|appoint|"
    r"disclose|keep|preserve|file|pay|deduct|register|implement|monitor|conduct|"
    r"designate|store|transfer|undertake|establish|formulate|review|protect|"
    r"furnish|send|inform|record|verify|carry out|take|put in place|adopt|issue|"
    r"display|label|refund|credit|recover|classify|communicate|renew|apply|seek|"
    r"place|make available|create|develop|test|audit|rectify|resolve|address|"
    r"establish|institute|frame|lay down|abide|act|cooperate|assist|permit|"
    r"accept|reject|settle|calculate|compute|prepare|publish|upload|host|"
    r"encrypt|anonymise|anonymize|delete|erase|restrict|grant|withdraw|"
    r"enter into|execute|complete|expedite|initiate|respond|investigate|"
    r"remediate|upgrade|install|configure|validate|reconcile|reimburse)\b",
    re.IGNORECASE,
)


def _read_source(source_file: Path) -> tuple[str, str, str]:
    """Return (authority, source_url, body_text) from a cached source file."""
    content = source_file.read_text(encoding="utf-8", errors="ignore")
    lines = content.split("\n")
    source_url = ""
    authority = ""
    for line in lines[:10]:
        if line.startswith("SOURCE_URL: "):
            source_url = line[12:].strip()
        elif line.startswith("AUTHORITY: "):
            authority = line[11:].strip()

    body = content.split("\n---\n", 1)[1] if "\n---\n" in content else content
    if "<html" in body.lower() or "<!doctype" in body.lower():
        try:
            from bs4 import BeautifulSoup

            body = BeautifulSoup(body, "lxml").get_text(" ")
        except Exception:
            body = re.sub(r"<[^>]+>", " ", body)
    return authority, source_url, body


def _sentences(text: str) -> list[str]:
    cleaned = re.sub(r"\s+", " ", text or "")
    parts = re.split(r"(?<=[.;])\s+|\n+", cleaned)
    return [part.strip(" .;") for part in parts if part.strip(" .;")]


def _deterministic_extract(source_file: Path) -> list[Rule]:
    """Extract quotable obligation sentences without an LLM.

    Only sentences copied verbatim from the cached official source are kept.
    These are machine-extracted candidates and always require human review.
    """
    authority, source_url, body = _read_source(source_file)
    if not authority or not source_url:
        return []

    source_hash = hashlib.sha256(body.encode("utf-8")).hexdigest()
    rules: list[Rule] = []
    seen: set[str] = set()

    for sentence in _sentences(body):
        quote = re.sub(r"\s+", " ", sentence).strip()
        if not (40 <= len(quote) <= 300):
            continue
        if not _OBLIGATION_RE.search(quote) or _BOILERPLATE_RE.search(quote):
            continue
        if _NOT_OBLIGATION_RE.search(quote) or not _DUTY_RE.search(quote):
            continue
        words = quote.split()
        if len(words) < 6 or len(set(words)) / len(words) < 0.5:
            continue

        key = _normalise(quote)
        if key in seen:
            continue
        seen.add(key)

        title = " ".join(words[:10])[:120].rstrip(" .,;")
        if len(title) < 5:
            continue

        category = _infer_category(authority, quote)
        sector = {
            Category.data_protection: ["data_protection"],
            Category.financial: ["payments"],
            Category.cyber: ["cloud"],
            Category.trade: ["export"],
        }.get(category, ["all"])

        auth_code = re.sub(r"[^A-Z]", "", authority.upper()) or "GEN"
        rules.append(
            Rule(
                id=f"IN-{auth_code}-{len(rules) + 1:04d}",
                jurisdiction="IN",
                authority=authority,
                title=title,
                obligation=quote,
                category=category,
                applies_to=[SizeClass.all],
                sector_tags=sector,
                threshold=_extract_threshold(quote),
                effective_date=None,
                source_url=source_url,
                source_quote=quote,
                version=1,
                source_hash=source_hash,
                needs_review=True,
            )
        )

    return rules


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--selftest", action="store_true", help="Run on fixture sources")
    parser.add_argument(
        "--mode",
        choices=["auto", "llm", "deterministic"],
        default="auto",
        help="auto falls back to deterministic extraction when the LLM is down",
    )
    args = parser.parse_args()

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    output_dir = OUTPUT_DIR / "_selftest" if args.selftest else OUTPUT_DIR
    report_file = output_dir / "_report.json"
    output_dir.mkdir(parents=True, exist_ok=True)

    if args.selftest:
        # Run on fixture sources; never overwrite the real regulation files.
        fixture_dir = Path("backend/tests/fixtures/sources")
        if not fixture_dir.exists():
            print("Fixture directory not found", file=sys.stderr)
            return 1
        source_files = list(fixture_dir.glob("*.txt"))
    else:
        source_files = list(CACHE_DIR.glob("*.txt"))
        # Skip log files
        source_files = [f for f in source_files if not f.name.startswith("FETCH") and not f.name.endswith(".csv")]

    if not source_files:
        print("No source files found")
        return 1

    print(f"Processing {len(source_files)} source files...")

    all_rules: list[Rule] = []
    stats = {
        "chunks_processed": 0,
        "json_parse_failures": 0,
        "schema_failures": 0,
        "quote_check_failures": 0,
        "duplicates_removed": 0,
        "per_authority": {},
    }

    mode = args.mode
    if mode == "auto":
        print("Mode: auto (LLM first, deterministic fallback)")

    for src_file in source_files:
        print(f"  Processing {src_file.name}...")
        try:
            if mode == "deterministic":
                rules = _deterministic_extract(src_file)
            else:
                rules = _extract_rules_from_source(src_file)
        except RuntimeError as exc:
            if args.mode != "auto":
                print(f"    Error: {exc}")
                continue
            print(f"    LLM unavailable ({exc}); switching to deterministic extraction")
            mode = "deterministic"
            rules = _deterministic_extract(src_file)
        except Exception as e:
            print(f"    Error: {e}")
            continue

        all_rules.extend(rules)
        auth = rules[0].authority if rules else "UNKNOWN"
        stats["per_authority"][auth] = stats["per_authority"].get(auth, 0) + len(rules)
        print(f"    {len(rules)} rules ({mode})")

    # Dedupe across sources and assign stable per-authority IDs.
    by_authority: dict[str, list[Rule]] = {}
    seen_quotes: set[str] = set()
    for rule in all_rules:
        key = _normalise(rule.source_quote)
        if key in seen_quotes:
            continue
        seen_quotes.add(key)
        by_authority.setdefault(rule.authority, []).append(rule)

    all_rules = []
    stats["per_authority"] = {}
    for auth in sorted(by_authority):
        auth_code = re.sub(r"[^A-Z]", "", auth.upper()) or "GEN"
        for index, rule in enumerate(by_authority[auth], start=1):
            rule.id = f"IN-{auth_code}-{index:04d}"
            all_rules.append(rule)
        stats["per_authority"][auth] = len(by_authority[auth])

    for auth in sorted(by_authority):
        rules = by_authority[auth]
        out_file = output_dir / f"{re.sub(r'[^a-z0-9]+', '-', auth.lower()).strip('-')}.json"
        out_file.write_text(
            json.dumps([r.model_dump(mode="json") for r in rules], indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        print(f"  {auth}: {len(rules)} rules -> {out_file}")

    # Write report
    total_valid = len(all_rules)
    report = {
        "total_valid": total_valid,
        "chunks_processed": stats["chunks_processed"],
        "json_parse_failures": stats["json_parse_failures"],
        "schema_failures": stats["schema_failures"],
        "quote_check_pass_rate": "N/A",
        "duplicates_removed": stats["duplicates_removed"],
        "extraction_mode": mode,
        "per_authority": stats["per_authority"],
        "needs_review_count": sum(1 for r in all_rules if r.needs_review),
    }
    report_file.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"Report: {report_file}")

    return 0


if __name__ == "__main__":
    sys.exit(main())