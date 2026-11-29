"""LangSmith tracing wrapper.

``Tracer`` records run metadata (model_id, prompt_version, latency, token
cost) for every LLM call made inside the agent graph. When
``LANGSMITH_API_KEY`` is absent the tracer is a strict no-op — every method
returns ``None`` and never raises — so the graph runs identically offline.
"""

from __future__ import annotations

import logging
import time
from contextlib import contextmanager
from typing import Any, Iterator, Optional

from app.config import Settings, get_settings
from app.repository.repository import Repository

logger = logging.getLogger(__name__)


class Tracer:
    """Records LLM run metadata; no-op without a LangSmith key."""

    def __init__(self, settings: Optional[Settings] = None) -> None:
        self._settings = settings or get_settings()
        self.active = bool(
            getattr(self._settings, "langchain_api_key", None)
            or self._settings.langsmith_api_key
        )

    # ------------------------------------------------------------------
    # Run recording
    # ------------------------------------------------------------------

    def record_run(
        self,
        repository: Optional[Repository],
        organisation_id: str,
        *,
        agent: str,
        model_id: str = "mock-llm",
        prompt_version: str = "v1",
        latency_ms: float = 0.0,
        token_cost: int = 0,
        evaluation_scores: Optional[dict[str, Any]] = None,
    ) -> Optional[Any]:
        """Persist a LangSmithRun row when tracing is active."""
        if not self.active or repository is None:
            return None
        try:
            row = repository.create_langsmith_run(
                organisation_id,
                {
                    "prompt_version": prompt_version,
                    "model_id": model_id,
                    "langsmith_trace_url": None,
                    "evaluation_scores": {
                        "agent": agent,
                        "latency_ms": round(latency_ms, 3),
                        "token_cost": token_cost,
                        **(evaluation_scores or {}),
                    },
                },
            )
            logger.debug(
                "recorded langsmith run for agent %s (model %s)", agent, model_id
            )
            return row
        except Exception:  # noqa: BLE001 - tracing must never break the graph
            logger.warning("failed to record langsmith run for %s", agent, exc_info=True)
            return None

    # ------------------------------------------------------------------
    # Span helper
    # ------------------------------------------------------------------

    @contextmanager
    def span(self, agent: str) -> Iterator[dict[str, Any]]:
        """Time an agent/LLM call; yields a metadata dict to fill in.

        Usage::

            with tracer.span("impact") as meta:
                result = gateway.complete(...)
                meta["token_cost"] = 12
        """
        meta: dict[str, Any] = {
            "agent": agent,
            "latency_ms": 0.0,
            "token_cost": 0,
            "model_id": "mock-llm",
            "prompt_version": "v1",
        }
        start = time.perf_counter()
        try:
            yield meta
        finally:
            meta["latency_ms"] = (time.perf_counter() - start) * 1000.0
