"""T29: gold evaluation runs offline and reports usable metrics."""

from __future__ import annotations

from scripts.evaluate_gold import evaluate


def test_gold_metrics_meet_baseline():
    metrics = evaluate()
    assert metrics["cases"] >= 5
    assert metrics["rules_evaluated"] >= 100
    assert metrics["precision"] >= 0.8
    assert metrics["recall"] >= 0.8
    assert metrics["top1_accuracy"] >= 0.8
    assert metrics["mode"] == "deterministic"
