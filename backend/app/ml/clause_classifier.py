"""Routing-only 5-class clause classifier (BAAI/bge-small-en-v1.5 + zero-shot fallback).

Safety boundary: classifies clause type for pipeline routing only. Never
produces a compliance verdict.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any, Optional

from app.pinecone.embeddings import get_embedder

LABELS = ("obligation", "threshold", "definition", "procedure", "other")

LABEL_DESCRIPTIONS: dict[str, str] = {
    "obligation": "A mandatory legal duty or requirement stating what an entity must or shall do.",
    "threshold": "A numeric limit, deadline, retention period, percentage rate, or monetary cap.",
    "definition": "A legal definition explaining the meaning of a statutory term or expression.",
    "procedure": "A step-by-step administrative process, form, filing method, or workflow.",
    "other": "General background text, heading, preamble, or non-regulatory statement.",
}

DEFAULT_MODEL_DIR = (
    Path(__file__).resolve().parents[3] / "models" / "clause_classifier" / "phase3a"
)

_loaded_model: Any = None
_loaded_tokenizer: Any = None
_loaded_model_dir: Optional[Path] = None
_label_embeddings: Optional[dict[str, list[float]]] = None


def _cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a)) or 1.0
    nb = math.sqrt(sum(y * y for y in b)) or 1.0
    return dot / (na * nb)


def _get_label_embeddings() -> dict[str, list[float]]:
    global _label_embeddings
    if _label_embeddings is None:
        embedder = get_embedder()
        _label_embeddings = {
            lbl: embedder.embed(LABEL_DESCRIPTIONS[lbl]) for lbl in LABELS
        }
    return _label_embeddings


def _zero_shot_classify(text: str) -> dict[str, Any]:
    embedder = get_embedder()
    vec = embedder.embed(text or "")
    label_vecs = _get_label_embeddings()
    scores = {lbl: _cosine(vec, lvec) for lbl, lvec in label_vecs.items()}
    best_label = max(scores, key=lambda k: scores[k])
    # Map cosine [-1, 1] to [0, 1]
    norm_score = round(max(0.0, min(1.0, (scores[best_label] + 1.0) / 2.0)), 4)
    return {
        "label": best_label,
        "score": norm_score,
        "mode": "fallback: zero-shot",
    }


def _load_finetuned(model_dir: Path) -> bool:
    global _loaded_model, _loaded_tokenizer, _loaded_model_dir
    if _loaded_model is not None and _loaded_model_dir == model_dir:
        return True
    if not (model_dir / "config.json").exists():
        return False
    try:
        from transformers import AutoModelForSequenceClassification, AutoTokenizer

        _loaded_tokenizer = AutoTokenizer.from_pretrained(str(model_dir), local_files_only=True)
        _loaded_model = AutoModelForSequenceClassification.from_pretrained(
            str(model_dir), local_files_only=True
        )
        _loaded_model.eval()
        _loaded_model_dir = model_dir
        return True
    except Exception:  # noqa: BLE001
        return False


def classify(text: str, model_dir: Optional[Path] = None) -> dict[str, Any]:
    """Classify a clause into one of the 5 routing labels with confidence score."""
    target_dir = model_dir or DEFAULT_MODEL_DIR
    if _load_finetuned(target_dir):
        import torch

        inputs = _loaded_tokenizer(
            text or "",
            truncation=True,
            max_length=256,
            return_tensors="pt",
        )
        with torch.no_grad():
            logits = _loaded_model(**inputs).logits[0]
            probs = torch.softmax(logits, dim=-1)
            idx = int(torch.argmax(probs).item())
            score = round(float(probs[idx].item()), 4)
        id2label = getattr(_loaded_model.config, "id2label", {})
        label = str(id2label.get(idx, LABELS[idx] if idx < len(LABELS) else "other")).lower()
        if label not in LABELS:
            label = "other"
        return {"label": label, "score": score, "mode": "finetuned: phase3a"}

    return _zero_shot_classify(text)


__all__ = ["LABELS", "LABEL_DESCRIPTIONS", "classify"]
