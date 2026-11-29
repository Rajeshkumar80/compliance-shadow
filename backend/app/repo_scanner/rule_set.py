"""Code rule catalogue: check IDs, titles, and remediation mapping.

The detectors emit findings; this module is the single documented source of
what each ``check_id`` means. It is metadata only — nothing here executes
repository code or makes a legal determination.
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any, Optional

CODE_RULES_FILE = Path(__file__).resolve().parents[3] / "rules" / "code" / "mapping.json"


@lru_cache(maxsize=1)
def _catalogue() -> list[dict[str, Any]]:
    data = json.loads(CODE_RULES_FILE.read_text(encoding="utf-8"))
    return list(data.get("rules", []))


def list_code_rules() -> list[dict[str, Any]]:
    return [dict(rule) for rule in _catalogue()]


def get_code_rule(check_id: str) -> Optional[dict[str, Any]]:
    for rule in _catalogue():
        if rule["check_id"] == check_id:
            return dict(rule)
    return None


__all__ = ["CODE_RULES_FILE", "get_code_rule", "list_code_rules"]
