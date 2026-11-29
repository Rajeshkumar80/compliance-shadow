"""Offline evaluation report: extraction + grounded-generation proxies.

Runs with no LangSmith key and prints measured numbers over the synthetic
sample dataset. Unsupported-claim rate is computed over the backend's scanner
findings for a seeded offline scan, where a claim is "unsupported" if it has
no attached evidence item.

Usage:  python evaluation/evaluate.py
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BACKEND = ROOT.parent / "backend"
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(BACKEND))

from training.train_clause_extraction import load_rows, per_class_metrics  # noqa: E402


def evidence_coverage() -> dict[str, float]:
    from app.repo_scanner.detectors import ALL_DETECTORS
    from app.repo_scanner.github_client import seeded_inventory

    findings = []
    for detector in ALL_DETECTORS:
        findings.extend(detector.run(seeded_inventory()))
    supported = sum(1 for finding in findings if finding.get("evidence"))
    unsupported = len(findings) - supported
    return {
        "findings": float(len(findings)),
        "evidence_coverage": round(supported / len(findings), 4) if findings else 0.0,
        "unsupported_claim_rate": round(unsupported / len(findings), 4) if findings else 0.0,
    }


def main() -> None:
    rows = load_rows()
    metrics = per_class_metrics(rows)
    overall = metrics["__overall__"]
    print("Regulatory clause extraction (synthetic sample):")
    print(f"  precision (macro): {sum(m['precision'] for k, m in metrics.items() if k != '__overall__') / (len(metrics) - 1):.3f}")
    print(f"  recall (macro):    {sum(m['recall'] for k, m in metrics.items() if k != '__overall__') / (len(metrics) - 1):.3f}")
    print(f"  accuracy:          {overall['accuracy']:.3f}")

    coverage = evidence_coverage()
    print("Repository findings (seeded offline inventory):")
    print(f"  findings:              {int(coverage['findings'])}")
    print(f"  evidence coverage:     {coverage['evidence_coverage']:.2%}")
    print(f"  unsupported-claim rate:{coverage['unsupported_claim_rate']:.2%}")
    print("Note: synthetic data + seeded inventory; no performance claims beyond these numbers.")


if __name__ == "__main__":
    main()
