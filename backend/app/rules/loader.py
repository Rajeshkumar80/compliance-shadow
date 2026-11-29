"""Rule loader: loads regulation rules from JSON files into store and vector index."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Optional

from app.rules.schema import Category, Comparator, Rule, SizeClass, Threshold
from app.store.factory import get_store
from app.store.vector import get_vector_store


REG_DIR = Path(__file__).resolve().parents[3] / "rules" / "regulations"


def load_rules() -> dict[str, int]:
    """Load all regulation JSON files into store and vector index.

    Returns dict of authority -> count.
    """
    store = get_store()
    vector_store = get_vector_store()

    counts: dict[str, int] = {}

    for json_file in REG_DIR.glob("*.json"):
        if json_file.name == "_report.json":
            continue

        authority = json_file.stem.upper()
        try:
            data = json.loads(json_file.read_text(encoding="utf-8"))
            if not isinstance(data, list):
                continue

            loaded = 0
            for item in data:
                try:
                    rule = Rule(**item)
                    # Upsert to store
                    store.upsert_rule(rule.model_dump(mode="json"))
                    # Upsert to vector index (text = title + obligation)
                    text = f"{rule.title}. {rule.obligation}"
                    vector_store.upsert(
                        rule.id,
                        text,
                        {
                            "authority": rule.authority,
                            "category": rule.category.value,
                            "applies_to": [a.value for a in rule.applies_to],
                            "sector_tags": rule.sector_tags,
                        },
                    )
                    loaded += 1
                except Exception as e:
                    print(f"  Failed to load rule {item.get('id', 'unknown')}: {e}")

            counts[authority] = loaded
            print(f"  {authority}: {loaded} rules loaded")

        except Exception as e:
            print(f"  Failed to load {json_file}: {e}")

    return counts


def ensure_rules_loaded() -> int:
    """Load regulation JSON into the store once; skip the vector index.

    Keeps read-only endpoints usable on a cold start without paying Pinecone
    or embedding costs.
    """
    store = get_store()
    if store.list_rules(filters=None, limit=1):
        return 0

    loaded = 0
    for json_file in REG_DIR.glob("*.json"):
        if json_file.name == "_report.json":
            continue
        try:
            data = json.loads(json_file.read_text(encoding="utf-8"))
            if not isinstance(data, list):
                continue
            for item in data:
                store.upsert_rule(Rule(**item).model_dump(mode="json"))
                loaded += 1
        except Exception as exc:  # noqa: BLE001 - one bad file must not block reads
            print(f"  Failed to load {json_file}: {exc}")
    return loaded


def get_applicable_rules(
    size_class: Optional[str] = None,
    sector: Optional[str] = None,
    category: Optional[str] = None,
    handles_personal_data: Optional[bool] = None,
    handles_payments: Optional[bool] = None,
    uses_cloud: Optional[bool] = None,
    exports: Optional[bool] = None,
) -> list[Rule]:
    """Filter rules by business profile criteria."""
    ensure_rules_loaded()
    store = get_store()
    filters: dict[str, Any] = {}

    if category:
        filters["category"] = category

    # Get all rules and filter in memory (for prototype scale)
    all_rules_data = store.list_rules(filters=None, limit=10000)
    rules = [Rule(**r) for r in all_rules_data]

    filtered = []
    for rule in rules:
        # Size class filter
        if size_class and SizeClass(size_class) not in rule.applies_to and SizeClass.all not in rule.applies_to:
            continue
        # Sector filter
        if sector and sector not in rule.sector_tags and "all" not in rule.sector_tags:
            continue
        # Category filter
        if category and rule.category.value != category:
            continue
        # Profile flags
        if handles_personal_data is not None and handles_personal_data:
            if rule.category.value != "data_protection" and "data_protection" not in rule.sector_tags:
                continue
        if handles_payments is not None and handles_payments:
            if rule.category.value != "financial" and "payments" not in rule.sector_tags:
                continue
        if uses_cloud is not None and uses_cloud:
            if rule.category.value != "cyber" and "cloud" not in rule.sector_tags:
                continue
        if exports is not None and exports:
            if rule.category.value != "trade" and "export" not in rule.sector_tags:
                continue
        filtered.append(rule)

    return filtered


__all__ = ["load_rules", "ensure_rules_loaded", "get_applicable_rules", "REG_DIR"]