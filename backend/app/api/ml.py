"""ML clause classifier status, routing classification, human draft review, and training API."""

from __future__ import annotations

import json
import subprocess
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from app.core.auth import AuthUser, get_current_org, require_role
from app.ml.clause_classifier import LABELS, classify

router = APIRouter(prefix="/ml", tags=["ml"])

_ROOT = Path(__file__).resolve().parents[3]
_CLASSIFIER_DIR = _ROOT / "rules" / "classifier"
_MODELS_DIR = _ROOT / "models" / "clause_classifier"
_GOLD_METRICS_FILE = _ROOT / "rules" / "gold" / "metrics.json"
_TRAIN_SCRIPT = _ROOT / "scripts" / "train_clause_classifier.py"


class ClassifyRequest(BaseModel):
    text: str = Field(..., min_length=3, max_length=8000)


class DraftReviewRequest(BaseModel):
    dataset: Literal["phase3a", "phase3b"] = "phase3a"
    index: int = Field(..., ge=0)
    label: str = Field(..., min_length=2)


class TrainRequest(BaseModel):
    dataset: Literal["phase3a"] = "phase3a"


def _dataset_path(dataset: Literal["phase3a", "phase3b"]) -> Path:
    filename = f"labels_{dataset}.jsonl"
    return _CLASSIFIER_DIR / filename


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    rows: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return rows


def _write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    content = "\n".join(json.dumps(r, ensure_ascii=False) for r in rows)
    path.write_text(content + ("\n" if rows else ""), encoding="utf-8")


def _dataset_stats(path: Path) -> dict[str, Any]:
    rows = _read_jsonl(path)
    reviewed = [r for r in rows if r.get("reviewed") is True]
    dist = dict(Counter(str(r.get("label", "other")) for r in rows))
    return {
        "total": len(rows),
        "reviewed": len(reviewed),
        "unreviewed": len(rows) - len(reviewed),
        "label_distribution": dist,
    }


def _read_verified_metrics(phase: str) -> Optional[dict[str, Any]]:
    """Read real trained metrics only; never read rules/classifier/_untrained."""
    metrics_path = _CLASSIFIER_DIR / f"metrics_{phase}.json"
    if not metrics_path.exists():
        return None
    try:
        return json.loads(metrics_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


@router.get("/status")
def ml_status(_org_id: str = Depends(get_current_org)) -> dict[str, Any]:
    """Return real ML classifier weights, label review counts, and gold evaluation metrics."""
    try:
        import torch

        gpu_available = bool(torch.cuda.is_available())
    except Exception:  # noqa: BLE001
        gpu_available = False

    phase3a_weights = (_MODELS_DIR / "phase3a" / "config.json").exists()
    phase3b_weights = (_MODELS_DIR / "phase3b" / "config.json").exists()
    metrics_3a = _read_verified_metrics("phase3a")
    metrics_3b = _read_verified_metrics("phase3b")

    default_mode = "fallback: zero-shot"
    if phase3b_weights and metrics_3b and metrics_3b.get("beats_majority_baseline"):
        default_mode = "finetuned: phase3b"
    elif phase3a_weights and metrics_3a and metrics_3a.get("beats_majority_baseline"):
        default_mode = "finetuned: phase3a"

    gold_metrics = None
    if _GOLD_METRICS_FILE.exists():
        try:
            gold_metrics = json.loads(_GOLD_METRICS_FILE.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            gold_metrics = None

    return {
        "base_model": "BAAI/bge-small-en-v1.5",
        "reranker_model": "BAAI/bge-reranker-base",
        "labels": list(LABELS),
        "default_mode": default_mode,
        "safety_boundary": "Routing only — classifier labels never decide compliance.",
        "gpu_available": gpu_available,
        "weights": {"phase3a": phase3a_weights, "phase3b": phase3b_weights},
        "datasets": {
            "phase3a": _dataset_stats(_dataset_path("phase3a")),
            "phase3b": _dataset_stats(_dataset_path("phase3b")),
        },
        "verified_metrics": {"phase3a": metrics_3a, "phase3b": metrics_3b},
        "gold_evaluation": gold_metrics,
    }


@router.post("/classify")
def classify_clause(
    body: ClassifyRequest,
    _org_id: str = Depends(get_current_org),
) -> dict[str, Any]:
    """Classify a single policy or regulatory clause into one of five routing labels."""
    result = classify(body.text)
    return {
        "label": result["label"],
        "score": result["score"],
        "mode": result["mode"],
        "routing_only": True,
    }


@router.get("/drafts")
def list_drafts(
    dataset: Literal["phase3a", "phase3b"] = Query(default="phase3a"),
    reviewed: Optional[bool] = Query(default=None),
    limit: int = Query(default=25, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    _org_id: str = Depends(get_current_org),
) -> dict[str, Any]:
    """List clause annotation drafts with optional human-review filter."""
    rows = _read_jsonl(_dataset_path(dataset))
    indexed = []
    reviewed_count = 0
    for idx, row in enumerate(rows):
        is_rev = bool(row.get("reviewed") is True)
        if is_rev:
            reviewed_count += 1
        if reviewed is not None and is_rev != reviewed:
            continue
        indexed.append(
            {
                "index": idx,
                "text": row.get("text", ""),
                "label": row.get("label", "other"),
                "source_url": row.get("source_url", ""),
                "labeller": row.get("labeller", "llm_draft"),
                "reviewed": is_rev,
            }
        )

    return {
        "dataset": dataset,
        "total_rows": len(rows),
        "filtered_total": len(indexed),
        "reviewed_count": reviewed_count,
        "unreviewed_count": len(rows) - reviewed_count,
        "items": indexed[offset : offset + limit],
    }


@router.post("/drafts/review")
def review_draft_label(
    body: DraftReviewRequest,
    user: AuthUser = Depends(require_role("reviewer", "admin")),
) -> dict[str, Any]:
    """Record genuine human verification for a single classifier draft clause."""
    if body.label not in LABELS:
        raise HTTPException(
            status_code=422,
            detail=f"Invalid label '{body.label}'. Must be one of: {', '.join(LABELS)}.",
        )
    path = _dataset_path(body.dataset)
    rows = _read_jsonl(path)
    if body.index >= len(rows):
        raise HTTPException(status_code=404, detail=f"Draft index {body.index} not found in {body.dataset}.")

    row = dict(rows[body.index])
    row["label"] = body.label
    row["labeller"] = "human"
    row["reviewed"] = True
    row["reviewed_by"] = user.subject
    rows[body.index] = row
    _write_jsonl(path, rows)

    return {
        "dataset": body.dataset,
        "index": body.index,
        "label": row["label"],
        "labeller": "human",
        "reviewed": True,
        "stats": _dataset_stats(path),
    }


@router.post("/train")
def trigger_training(
    body: TrainRequest,
    _user: AuthUser = Depends(require_role("admin")),
) -> dict[str, Any]:
    """Run clause classifier fine-tuning when >= 10 human-reviewed labels exist."""
    path = _dataset_path(body.dataset)
    stats = _dataset_stats(path)
    if stats["reviewed"] < 10:
        return {
            "status": "skipped",
            "reason": (
                f"Need at least 10 human-reviewed labels to train; "
                f"currently {stats['reviewed']}/{stats['total']} reviewed. Keeping zero-shot fallback."
            ),
            "reviewed_clauses": stats["reviewed"],
            "total_draft_clauses": stats["total"],
            "required_minimum": 10,
            "default_mode": "fallback: zero-shot",
        }

    if not _TRAIN_SCRIPT.exists():
        raise HTTPException(status_code=500, detail="Training script not found.")

    try:
        proc = subprocess.run(
            [sys.executable, str(_TRAIN_SCRIPT)],
            cwd=str(_ROOT),
            capture_output=True,
            text=True,
            timeout=300,
        )
    except subprocess.TimeoutExpired as exc:
        raise HTTPException(status_code=504, detail="Classifier training timed out.") from exc

    if proc.returncode != 0:
        raise HTTPException(
            status_code=500,
            detail=f"Training failed: {(proc.stderr or proc.stdout).strip()[:400]}",
        )

    metrics = _read_verified_metrics(body.dataset)
    return {
        "status": "completed",
        "reviewed_clauses": stats["reviewed"],
        "metrics": metrics,
    }
