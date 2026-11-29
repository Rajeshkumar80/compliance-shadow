#!/usr/bin/env python3
"""Train and evaluate the 5-class BAAI/bge-small-en-v1.5 clause classifier.

Only human-reviewed records (reviewed == true) count toward supervised
training, validation, and test evaluation. When reviewed == 0, reports 0
honestly and keeps the zero-shot fallback as the default.
"""

from __future__ import annotations

import json
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import numpy as np
import torch
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))

from app.ml.clause_classifier import LABELS, classify  # noqa: E402

DATA_FILE = ROOT / "rules" / "classifier" / "labels_phase3a.jsonl"
METRICS_FILE = ROOT / "rules" / "classifier" / "metrics_phase3a.json"
MODEL_DIR = ROOT / "models" / "clause_classifier" / "phase3a"
SEED = 42


def _set_seeds() -> None:
    random.seed(SEED)
    np.random.seed(SEED)
    torch.manual_seed(SEED)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(SEED)


def _split_by_source(records: list[dict[str, Any]]) -> tuple[list, list, list]:
    by_url: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in records:
        by_url[r["source_url"]].append(r)
    urls = sorted(by_url.keys())
    random.shuffle(urls)

    train, val, test = [], [], []
    n = len(records)
    for url in urls:
        group = by_url[url]
        if len(train) < 0.70 * n:
            train.extend(group)
        elif len(val) < 0.15 * n:
            val.extend(group)
        else:
            test.extend(group)
    return train, val, test


def main() -> int:
    _set_seeds()
    if not DATA_FILE.exists():
        print(f"Missing {DATA_FILE}", file=sys.stderr)
        return 1

    all_rows = [
        json.loads(line)
        for line in DATA_FILE.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    reviewed = [r for r in all_rows if r.get("reviewed") is True]

    METRICS_FILE.parent.mkdir(parents=True, exist_ok=True)

    if len(reviewed) < 10:
        metrics = {
            "base_model": "BAAI/bge-small-en-v1.5",
            "classes": list(LABELS),
            "seed": SEED,
            "device": "cuda" if torch.cuda.is_available() else "cpu",
            "fp16": torch.cuda.is_available(),
            "batch_size": 16,
            "max_length": 256,
            "total_draft_clauses": len(all_rows),
            "reviewed_clauses": len(reviewed),
            "label_review_status": f"{len(reviewed)}/{len(all_rows)} reviewed",
            "test_sample_size": 0,
            "test_accuracy": 0.0,
            "test_macro_f1": 0.0,
            "majority_baseline_macro_f1": 0.0,
            "zero_shot_macro_f1": 0.0,
            "beats_majority_baseline": False,
            "default_mode": "fallback: zero-shot",
            "reason": "Human review not complete (0 reviewed labels); keeping zero-shot fallback as default.",
            "draft_distribution": dict(Counter(r["label"] for r in all_rows)),
        }
        METRICS_FILE.write_text(json.dumps(metrics, indent=2), encoding="utf-8")
        print(json.dumps(metrics, indent=2))
        return 0

    train_rows, val_rows, test_rows = _split_by_source(reviewed)
    label2id = {lbl: i for i, lbl in enumerate(LABELS)}
    id2label = {i: lbl for i, lbl in enumerate(LABELS)}

    from transformers import (
        AutoModelForSequenceClassification,
        AutoTokenizer,
        EarlyStoppingCallback,
        Trainer,
        TrainingArguments,
    )

    tokenizer = AutoTokenizer.from_pretrained("BAAI/bge-small-en-v1.5", local_files_only=True)
    model = AutoModelForSequenceClassification.from_pretrained(
        "BAAI/bge-small-en-v1.5",
        num_labels=len(LABELS),
        id2label=id2label,
        label2id=label2id,
        local_files_only=True,
    )

    class _ClauseDS(torch.utils.data.Dataset):
        def __init__(self, rows: list[dict[str, Any]]):
            self.enc = tokenizer(
                [r["text"] for r in rows],
                truncation=True,
                padding="max_length",
                max_length=256,
            )
            self.labels = [label2id[r["label"]] for r in rows]

        def __len__(self) -> int:
            return len(self.labels)

        def __getitem__(self, idx: int) -> dict[str, Any]:
            item = {k: torch.tensor(v[idx]) for k, v in self.enc.items()}
            item["labels"] = torch.tensor(self.labels[idx])
            return item

    def _compute_metrics(eval_pred):
        logits, labels = eval_pred
        preds = np.argmax(logits, axis=-1)
        return {"macro_f1": f1_score(labels, preds, average="macro", zero_division=0)}

    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    args = TrainingArguments(
        output_dir=str(MODEL_DIR / "_checkpoints"),
        eval_strategy="epoch",
        save_strategy="epoch",
        load_best_model_at_end=True,
        metric_for_best_model="macro_f1",
        greater_is_better=True,
        per_device_train_batch_size=16,
        per_device_eval_batch_size=16,
        num_train_epochs=10,
        fp16=torch.cuda.is_available(),
        seed=SEED,
        report_to=[],
    )
    trainer = Trainer(
        model=model,
        args=args,
        train_dataset=_ClauseDS(train_rows),
        eval_dataset=_ClauseDS(val_rows),
        compute_metrics=_compute_metrics,
        callbacks=[EarlyStoppingCallback(early_stopping_patience=2)],
    )
    trainer.train()
    trainer.save_model(str(MODEL_DIR))
    tokenizer.save_pretrained(str(MODEL_DIR))

    test_pred = trainer.predict(_ClauseDS(test_rows))
    y_true = [label2id[r["label"]] for r in test_rows]
    y_pred = list(np.argmax(test_pred.predictions, axis=-1))

    maj_label = Counter(r["label"] for r in train_rows).most_common(1)[0][0]
    y_maj = [label2id[maj_label]] * len(y_true)
    y_zs = [label2id[classify(r["text"], model_dir=ROOT / "_none")["label"]] for r in test_rows]

    test_f1 = round(float(f1_score(y_true, y_pred, average="macro", zero_division=0)), 4)
    maj_f1 = round(float(f1_score(y_true, y_maj, average="macro", zero_division=0)), 4)
    zs_f1 = round(float(f1_score(y_true, y_zs, average="macro", zero_division=0)), 4)

    metrics = {
        "base_model": "BAAI/bge-small-en-v1.5",
        "classes": list(LABELS),
        "seed": SEED,
        "total_draft_clauses": len(all_rows),
        "reviewed_clauses": len(reviewed),
        "label_review_status": f"{len(reviewed)}/{len(all_rows)} reviewed",
        "test_sample_size": len(test_rows),
        "test_accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "test_macro_f1": test_f1,
        "majority_baseline_macro_f1": maj_f1,
        "zero_shot_macro_f1": zs_f1,
        "beats_majority_baseline": test_f1 > maj_f1,
        "default_mode": "finetuned: phase3a" if test_f1 > maj_f1 else "fallback: zero-shot",
        "per_class_report": classification_report(
            y_true, y_pred, target_names=list(LABELS), output_dict=True, zero_division=0
        ),
        "confusion_matrix": confusion_matrix(y_true, y_pred).tolist(),
    }
    METRICS_FILE.write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    print(json.dumps(metrics, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
