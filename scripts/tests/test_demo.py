"""T30: end-to-end demo runs offline and persists a review decision."""

from __future__ import annotations

import json
from pathlib import Path

from scripts.demo import run_demo


def test_demo_runs_without_external_services(tmp_path: Path):
    output = tmp_path / "demo.json"
    summary = run_demo(run_scan=True, output=output)

    assert summary["document"]["finding_count"] > 0
    assert summary["document"]["requires_human_review"] is True
    assert summary["persisted_findings"] > 0
    assert summary["review"]["status"] == "approved"
    assert summary["scan"]["status"] == "completed"
    assert summary["scan"]["finding_count"] > 0
    assert summary["disclaimer"] == "Machine-generated. Not legal advice."

    saved = json.loads(output.read_text(encoding="utf-8"))
    assert saved["profile_id"]
