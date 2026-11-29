#!/usr/bin/env python3
"""Evaluate the deterministic clause analyst against the gold set.

Usage: python scripts/evaluate_gold.py
Writes rules/gold/metrics.json and prints precision / recall / F1 plus top-1
accuracy. No LLM, no network.
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))

from app.agents.clause_analyst import analyse_clauses  # noqa: E402

RULES_DIR = ROOT / "rules" / "regulations"
GOLD_FILE = ROOT / "rules" / "gold" / "gold_set.json"
METRICS_FILE = ROOT / "rules" / "gold" / "metrics.json"


def load_rules() -> list[dict]:
    rules: list[dict] = []
    for path in sorted(RULES_DIR.glob("*.json")):
        if path.name.startswith("_"):
            continue
        rules.extend(json.loads(path.read_text(encoding="utf-8")))
    return rules


def evaluate() -> dict:
    rules = load_rules()
    cases = json.loads(GOLD_FILE.read_text(encoding="utf-8"))["cases"]
    if not rules or not cases:
        raise SystemExit("gold evaluation needs both rules and cases")

    true_positive = 0
    predicted_total = 0
    expected_total = 0
    top1_correct = 0
    case_results = []

    for case in cases:
        findings = analyse_clauses(case["clause"], rules)
        predicted = [item["rule_id"] for item in findings]
        expected = set(case["expected_rule_ids"])

        tp = len(set(predicted) & expected)
        true_positive += tp
        predicted_total += len(predicted)
        expected_total += len(expected)
        top1_correct += int(bool(predicted) and predicted[0] in expected)

        case_results.append(
            {
                "case_id": case["case_id"],
                "expected": sorted(expected),
                "predicted": predicted,
                "top1_correct": bool(predicted) and predicted[0] in expected,
            }
        )

    precision = true_positive / predicted_total if predicted_total else 0.0
    recall = true_positive / expected_total if expected_total else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    metrics = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "rules_evaluated": len(rules),
        "cases": len(cases),
        "true_positive_pairs": true_positive,
        "predicted_pairs": predicted_total,
        "expected_pairs": expected_total,
        "precision": round(precision, 3),
        "recall": round(recall, 3),
        "f1": round(f1, 3),
        "top1_accuracy": round(top1_correct / len(cases), 3),
        "case_results": case_results,
        "mode": "deterministic",
    }
    METRICS_FILE.write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    return metrics


def main() -> int:
    metrics = evaluate()
    print(f"Cases: {metrics['cases']}  Rules: {metrics['rules_evaluated']}")
    print(
        f"precision={metrics['precision']} recall={metrics['recall']} "
        f"f1={metrics['f1']} top1={metrics['top1_accuracy']}"
    )
    print(f"Metrics: {METRICS_FILE}")
    return 0 if metrics["true_positive_pairs"] else 1


if __name__ == "__main__":
    sys.exit(main())
