"""LangSmith evaluation entry point (offline-safe).

When ``LANGSMITH_API_KEY`` is set, this is the place to upload the dataset and
run the evaluator; without a key it delegates to the local evaluation so CI
always has a runnable, honest report.

Usage:  python evaluation/langsmith_eval.py
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from evaluate import main as local_evaluate  # noqa: E402


def main() -> None:
    if os.environ.get("LANGSMITH_API_KEY"):
        print(
            "LANGSMITH_API_KEY detected. Wire datasets/evaluators in this module "
            "(langsmith Client) before enabling release gates."
        )
    else:
        print("No LANGSMITH_API_KEY — running the offline evaluation instead.\n")
    local_evaluate()


if __name__ == "__main__":
    main()
