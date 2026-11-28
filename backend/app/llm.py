"""LLM client with OpenAI-compatible API, schema validation, and optional LangSmith tracing."""

from __future__ import annotations

import json
import os
from typing import Any, Optional, Type, TypeVar

import httpx
from pydantic import BaseModel, ValidationError

from app.config import get_settings

T = TypeVar("T", bound=BaseModel)

# LangSmith tracing - no-op when LANGCHAIN_API_KEY not set
_traceable = lambda func: func  # type: ignore
try:
    from langsmith import traceable

    if os.getenv("LANGCHAIN_API_KEY"):
        _traceable = traceable
except ImportError:
    pass


class LLMError(Exception):
    """LLM client error."""

    pass


class LLMClient:
    """OpenAI-compatible LLM client with retry on schema validation failure."""

    def __init__(self) -> None:
        settings = get_settings()
        self._base_url = settings.llm_base_url.rstrip("/")
        self._model = settings.llm_model
        self._timeout = settings.llm_timeout
        self._client = httpx.Client(timeout=self._timeout)

    @_traceable
    def complete(
        self,
        messages: list[dict[str, str]],
        schema: Optional[Type[T]] = None,
        temperature: float = 0.1,
    ) -> str | T:
        """
        Complete a chat conversation.

        If schema is provided, validates the response against the schema.
        On validation failure, retries once with the error appended to the prompt.
        """
        payload = {
            "model": self._model,
            "messages": messages,
            "temperature": temperature,
            "response_format": {"type": "json_object"} if schema else {"type": "text"},
        }

        response = self._post_with_retry(payload, schema)
        return response

    def _post_with_retry(
        self,
        payload: dict[str, Any],
        schema: Optional[Type[T]] = None,
    ) -> str | T:
        url = f"{self._base_url}/chat/completions"
        last_error: Optional[str] = None

        for attempt in range(2):  # Original + 1 retry
            try:
                resp = self._client.post(url, json=payload)
                resp.raise_for_status()
                data = resp.json()
                content = data["choices"][0]["message"]["content"]

                if schema is None:
                    return content

                # Validate against schema
                try:
                    parsed = schema.model_validate_json(content)
                    return parsed
                except ValidationError as e:
                    last_error = str(e)
                    if attempt == 0:
                        # Retry with error feedback
                        payload["messages"] = payload["messages"] + [
                            {
                                "role": "assistant",
                                "content": content,
                            },
                            {
                                "role": "user",
                                "content": f"Validation failed: {last_error}. Please fix and output valid JSON only.",
                            },
                        ]
                        continue
                    raise LLMError(f"Schema validation failed after retry: {last_error}") from e

            except httpx.HTTPError as e:
                raise LLMError(f"HTTP error: {e}") from e
            except (KeyError, IndexError, json.JSONDecodeError) as e:
                raise LLMError(f"Invalid response format: {e}") from e

        raise LLMError(f"Max retries exceeded: {last_error}")

    def close(self) -> None:
        self._client.close()


# Singleton instance
_client: Optional[LLMClient] = None


def get_llm_client() -> LLMClient:
    """Get or create the LLM client singleton."""
    global _client
    if _client is None:
        _client = LLMClient()
    return _client


def close_llm_client() -> None:
    """Close the LLM client."""
    global _client
    if _client is not None:
        _client.close()
        _client = None


__all__ = ["LLMClient", "LLMError", "get_llm_client", "close_llm_client"]