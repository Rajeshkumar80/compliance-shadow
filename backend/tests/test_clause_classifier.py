"""Tests for the routing-only 5-class clause classifier."""

from __future__ import annotations

from pathlib import Path

from app.ml.clause_classifier import LABELS, classify


def test_classify_returns_one_of_five_labels():
    result = classify("All entities shall retain ICT system logs for 180 days.")
    assert result["label"] in LABELS
    assert 0.0 <= result["score"] <= 1.0


def test_missing_model_falls_back_to_zero_shot_and_labels_it(tmp_path: Path):
    missing_dir = tmp_path / "does_not_exist"
    result = classify("Breach notifications must be sent within 6 hours.", model_dir=missing_dir)
    assert result["mode"] == "fallback: zero-shot"
    assert result["label"] in LABELS


def test_classifier_never_returns_compliance_verdict():
    result = classify("Customer KYC records shall be maintained for 5 years.")
    forbidden_keys = {"compliant", "non_compliant", "verdict", "breach", "violation"}
    assert forbidden_keys.isdisjoint(set(result.keys()))
    assert str(result["label"]).lower() not in {"compliant", "non_compliant", "breach", "pass", "fail"}
