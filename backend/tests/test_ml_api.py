"""Tests for ML clause classifier status, routing classify, and human draft review APIs."""

from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient

from app.api import ml as ml_api
from app.config import get_settings
from app.core.auth import create_access_token
from app.main import create_app
from app.ml.clause_classifier import LABELS


def test_ml_status_reports_honest_counts_and_never_reads_untrained(tmp_path: Path, monkeypatch):
    clf_dir = tmp_path / "classifier"
    untrained = clf_dir / "_untrained"
    untrained.mkdir(parents=True)
    (untrained / "metrics_phase3a.json").write_text(
        json.dumps({"test_macro_f1": 0.99, "beats_majority_baseline": True}),
        encoding="utf-8",
    )
    (clf_dir / "labels_phase3a.jsonl").write_text(
        json.dumps({
            "text": "Entities shall retain logs for 180 days.",
            "label": "threshold",
            "source_url": "https://www.cert-in.org.in/example.pdf",
            "labeller": "llm_draft",
            "reviewed": False,
        })
        + "\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(ml_api, "_CLASSIFIER_DIR", clf_dir)
    monkeypatch.setattr(ml_api, "_MODELS_DIR", tmp_path / "models")

    client = TestClient(create_app())
    resp = client.get("/api/v1/ml/status")
    assert resp.status_code == 200
    data = resp.json()
    assert data["default_mode"] == "fallback: zero-shot"
    assert data["verified_metrics"]["phase3a"] is None
    assert data["datasets"]["phase3a"]["total"] == 1
    assert data["datasets"]["phase3a"]["reviewed"] == 0
    assert data["datasets"]["phase3a"]["unreviewed"] == 1


def test_ml_classify_and_human_review_workflow(tmp_path: Path, monkeypatch):
    clf_dir = tmp_path / "classifier"
    clf_dir.mkdir(parents=True)
    drafts_file = clf_dir / "labels_phase3a.jsonl"
    drafts_file.write_text(
        json.dumps({
            "text": "Service providers must report cyber incidents within 6 hours.",
            "label": "other",
            "source_url": "https://www.cert-in.org.in/example.pdf",
            "labeller": "llm_draft",
            "reviewed": False,
        })
        + "\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(ml_api, "_CLASSIFIER_DIR", clf_dir)

    client = TestClient(create_app())
    settings = get_settings()
    viewer_token = create_access_token("ORG001", settings.secret_key, role="viewer", subject="u-view")
    reviewer_token = create_access_token("ORG001", settings.secret_key, role="reviewer", subject="u-rev")
    admin_token = create_access_token("ORG001", settings.secret_key, role="admin", subject="u-adm")

    # Classify route works and never emits compliance verdict
    clf_resp = client.post(
        "/api/v1/ml/classify",
        json={"text": "All covered entities shall retain security logs for 180 days."},
    )
    assert clf_resp.status_code == 200
    clf_data = clf_resp.json()
    assert clf_data["label"] in LABELS
    assert clf_data["routing_only"] is True
    assert "verdict" not in clf_data

    # Viewer cannot review drafts
    denied = client.post(
        "/api/v1/ml/drafts/review",
        headers={"Authorization": f"Bearer {viewer_token}"},
        json={"dataset": "phase3a", "index": 0, "label": "obligation"},
    )
    assert denied.status_code == 403

    # Reviewer can confirm/correct a human label
    approved = client.post(
        "/api/v1/ml/drafts/review",
        headers={"Authorization": f"Bearer {reviewer_token}"},
        json={"dataset": "phase3a", "index": 0, "label": "obligation"},
    )
    assert approved.status_code == 200
    rev_data = approved.json()
    assert rev_data["reviewed"] is True
    assert rev_data["labeller"] == "human"
    assert rev_data["label"] == "obligation"
    assert rev_data["stats"]["reviewed"] == 1

    # Training below 10 reviewed labels returns honest skipped response
    train_resp = client.post(
        "/api/v1/ml/train",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"dataset": "phase3a"},
    )
    assert train_resp.status_code == 200
    assert train_resp.json()["status"] == "skipped"
    assert train_resp.json()["reviewed_clauses"] == 1
