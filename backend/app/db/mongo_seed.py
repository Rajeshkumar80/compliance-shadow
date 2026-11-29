"""Seed MongoDB with the same India-first rule library used by SQLite.

Sources of truth, in order:

1. ``local_store.SEED_RULES`` — the cited demo rules (DPDPA, CERT-In, GST,
   Companies Act, RBI).
2. ``rules/regulations/*.json`` — machine-extracted, verbatim-quoted rules.

Only ``IN`` rules are seeded; a rule is written once per ``rule_id`` and its
source quote is stored as ``RuleEvidence.supporting_excerpt``. Re-running is
idempotent.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any, Iterator

from app.db.local_store import DEFAULT_ORG_ID, SEED_RULES
from app.repository.repository import Repository

logger = logging.getLogger(__name__)

REG_DIR = Path(__file__).resolve().parents[3] / "rules" / "regulations"


def _json_rules() -> Iterator[dict[str, Any]]:
    if not REG_DIR.exists():
        return
    for path in sorted(REG_DIR.glob("*.json")):
        if path.name.startswith("_"):
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            logger.warning("skipping %s: %s", path.name, exc)
            continue
        if isinstance(data, list):
            for rule in data:
                if isinstance(rule, dict):
                    yield rule


def _rule_rows() -> Iterator[tuple[dict[str, Any], dict[str, Any]]]:
    for rule, evidence in SEED_RULES:
        if (rule.get("jurisdiction") or "").upper() == "IN":
            yield rule, evidence

    for rule in _json_rules():
        if (rule.get("jurisdiction") or "").upper() != "IN":
            continue
        quote = rule.get("source_quote") or rule.get("obligation") or ""
        yield (
            {
                "rule_id": rule.get("id"),
                "version_label": "v1",
                "title": rule.get("title"),
                "obligation": rule.get("obligation"),
                "effective_date": rule.get("effective_date"),
                "jurisdiction": "IN",
                "authority": rule.get("authority"),
                "category": rule.get("category"),
                "applies_to": rule.get("applies_to"),
                "sector_tags": rule.get("sector_tags"),
                "threshold": rule.get("threshold"),
                "status": "active",
            },
            {
                "document_version": "v1",
                "page": 1,
                "clause_reference": rule.get("clause_reference") or "Source quote",
                "supporting_excerpt": quote,
                "source_url": rule.get("source_url"),
            },
        )


def seed_mongo(repository: Repository, organisation_id: str = DEFAULT_ORG_ID) -> int:
    """Insert the organisation, rules and evidence; return the rule count."""
    if repository.get_organisation(organisation_id) is None:
        repository.create_organisation(
            {
                "organisation_id": organisation_id,
                "name": "Compliance Shadow — Indian Regulatory Intelligence",
                "jurisdiction": "IN",
                "industry": "regulatory-intelligence",
                "policy_profile": "indian_regulations",
            }
        )

    existing_rows, _ = repository.list_regulatory_rules(
        organisation_id, limit=1000, offset=0
    )
    existing = {row.rule_id for row in existing_rows}

    seeded = 0
    for rule, evidence in _rule_rows():
        rule_id = rule.get("rule_id")
        if not rule_id:
            continue
        if rule_id not in existing:
            repository.create_regulatory_rule(organisation_id, rule)
            existing.add(rule_id)
            seeded += 1
            repository.create_rule_evidence(
                organisation_id, {**evidence, "rule_id": rule_id}
            )

    logger.info(
        "mongo seed: %d rules (%d new)", len(existing), seeded
    )
    return len(existing)


__all__ = ["seed_mongo"]
