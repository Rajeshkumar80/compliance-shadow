"""Train/evaluate a clause-type baseline on the synthetic sample dataset.

Runs with the Python standard library only (no torch, no GPU, no keys). If
scikit-learn/pandas are installed an optional logistic-regression baseline is
reported alongside; otherwise a deterministic keyword baseline is used.

Writes ``artifacts/metrics.json`` and prints loss/precision/recall/F1 per class.

Usage:  python training/train_clause_extraction.py
"""

from __future__ import annotations

import csv
import json
import re
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATASET = ROOT / "datasets" / "sample_clauses.csv"
ARTIFACTS = ROOT / "artifacts"

KEYWORDS = {
    "documentation": {"document", "certificate", "invoice", "bill"},
    "retention": {"retain", "retention", "records"},
    "taxation": {"tax", "surcharge", "refund", "duty"},
    "procedural": {"authorisation", "authorization", "redemption", "interception"},
    "licensing": {"licence", "license", "restricted", "prohibited"},
    "governance": {"amended", "version", "review"},
}


def load_rows() -> list[dict[str, str]]:
    with DATASET.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def predict_rule_type(text: str) -> str:
    tokens = set(re.findall(r"[a-z]+", text.lower()))
    scores = {
        label: len(tokens & keywords) for label, keywords in KEYWORDS.items()
    }
    best = max(scores, key=scores.get)
    return best if scores[best] > 0 else "governance"


def per_class_metrics(rows: list[dict[str, str]]) -> dict[str, dict[str, float]]:
    labels = sorted({row["rule_type"] for row in rows})
    counts: dict[str, dict[str, int]] = defaultdict(lambda: {"tp": 0, "fp": 0, "fn": 0})
    correct = 0
    for row in rows:
        predicted = predict_rule_type(row["text_span"])
        actual = row["rule_type"]
        if predicted == actual:
            counts[actual]["tp"] += 1
            correct += 1
        else:
            counts[predicted]["fp"] += 1
            counts[actual]["fn"] += 1

    metrics: dict[str, dict[str, float]] = {}
    for label in labels:
        tp = counts[label]["tp"]
        fp = counts[label]["fp"]
        fn = counts[label]["fn"]
        precision = tp / (tp + fp) if tp + fp else 0.0
        recall = tp / (tp + fn) if tp + fn else 0.0
        f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
        metrics[label] = {
            "precision": round(precision, 4),
            "recall": round(recall, 4),
            "f1": round(f1, 4),
        }
    metrics["__overall__"] = {
        "accuracy": round(correct / len(rows), 4),
        "rows": float(len(rows)),
        "loss": round(1.0 - correct / len(rows), 4),
    }
    return metrics


def sklearn_baseline(rows: list[dict[str, str]]) -> dict[str, float] | None:
    """Optional logistic-regression baseline; None when sklearn is absent."""
    try:
        from sklearn.feature_extraction.text import CountVectorizer
        from sklearn.linear_model import LogisticRegression
    except ImportError:
        return None
    texts = [row["text_span"] for row in rows]
    labels = [row["rule_type"] for row in rows]
    vectorizer = CountVectorizer()
    features = vectorizer.fit_transform(texts)
    model = LogisticRegression(max_iter=1000)
    model.fit(features, labels)
    accuracy = float(model.score(features, labels))
    return {"accuracy": round(accuracy, 4), "rows": float(len(rows))}


def main() -> None:
    rows = load_rows()
    metrics = per_class_metrics(rows)
    overall = metrics["__overall__"]
    print(f"Dataset rows: {int(overall['rows'])}")
    print(f"Keyword baseline accuracy: {overall['accuracy']:.2%}  loss: {overall['loss']:.2f}")
    for label, scores in metrics.items():
        if label == "__overall__":
            continue
        print(
            f"  {label:14s} precision={scores['precision']:.2f} "
            f"recall={scores['recall']:.2f} f1={scores['f1']:.2f}"
        )
    baseline = sklearn_baseline(rows)
    if baseline is not None:
        print(f"Logistic-regression baseline accuracy: {baseline['accuracy']:.2%}")

    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    (ARTIFACTS / "metrics.json").write_text(
        json.dumps({"keyword": metrics, "sklearn": baseline}, indent=2),
        encoding="utf-8",
    )
    print(f"Wrote {ARTIFACTS / 'metrics.json'}")
    print("Note: synthetic sample data; metrics are baseline plumbing, not a model claim.")


if __name__ == "__main__":
    main()
