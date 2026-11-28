"""LLM client tests with mocked HTTP transport."""

from __future__ import annotations

import json
from typing import Any

import httpx
import pytest
from pydantic import BaseModel

from app.llm import LLMClient, LLMError


class SampleSchema(BaseModel):
    name: str
    value: int


def test_complete_without_schema():
    """Complete returns raw text when no schema provided."""
    transport = httpx.MockTransport(
        lambda request: httpx.Response(
            200,
            json={
                "choices": [
                    {"message": {"content": "Hello, world!"}}
                ]
            },
        )
    )
    client = LLMClient()
    client._client = httpx.Client(transport=transport)

    result = client.complete([{"role": "user", "content": "Say hello"}])
    assert result == "Hello, world!"


def test_complete_with_valid_schema():
    """Complete validates and returns parsed model when schema provided."""
    transport = httpx.MockTransport(
        lambda request: httpx.Response(
            200,
            json={
                "choices": [
                    {"message": {"content": '{"name": "test", "value": 42}'}}
                ]
            },
        )
    )
    client = LLMClient()
    client._client = httpx.Client(transport=transport)

    result = client.complete(
        [{"role": "user", "content": "Generate JSON"}],
        schema=SampleSchema,
    )
    assert isinstance(result, SampleSchema)
    assert result.name == "test"
    assert result.value == 42


def test_complete_retry_on_schema_failure():
    """Complete retries once when schema validation fails."""
    responses = [
        # First response: invalid JSON (missing required field)
        httpx.Response(
            200,
            json={"choices": [{"message": {"content": '{"name": "test"}'}}]},
        ),
        # Second response: valid JSON
        httpx.Response(
            200,
            json={"choices": [{"message": {"content": '{"name": "test", "value": 123}'}}]},
        ),
    ]

    call_count = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal call_count
        resp = responses[call_count]
        call_count += 1
        return resp

    transport = httpx.MockTransport(handler)
    client = LLMClient()
    client._client = httpx.Client(transport=transport)

    result = client.complete(
        [{"role": "user", "content": "Generate JSON"}],
        schema=SampleSchema,
    )
    assert isinstance(result, SampleSchema)
    assert result.name == "test"
    assert result.value == 123
    assert call_count == 2


def test_complete_fails_after_max_retries():
    """Complete raises LLMError after retry also fails validation."""
    transport = httpx.MockTransport(
        lambda request: httpx.Response(
            200,
            json={"choices": [{"message": {"content": '{"name": "test"}'}}]},
        )
    )
    client = LLMClient()
    client._client = httpx.Client(transport=transport)

    with pytest.raises(LLMError, match="Schema validation failed after retry"):
        client.complete(
            [{"role": "user", "content": "Generate JSON"}],
            schema=SampleSchema,
        )


def test_complete_http_error():
    """Complete raises LLMError on HTTP error."""
    transport = httpx.MockTransport(
        lambda request: httpx.Response(500, json={"error": "Internal server error"})
    )
    client = LLMClient()
    client._client = httpx.Client(transport=transport)

    with pytest.raises(LLMError, match="HTTP error"):
        client.complete([{"role": "user", "content": "test"}])


def test_complete_invalid_response_format():
    """Complete raises LLMError on malformed response."""
    transport = httpx.MockTransport(
        lambda request: httpx.Response(200, json={"choices": []})
    )
    client = LLMClient()
    client._client = httpx.Client(transport=transport)

    with pytest.raises(LLMError, match="Invalid response format"):
        client.complete([{"role": "user", "content": "test"}])


def test_get_llm_client_singleton():
    """get_llm_client returns the same instance."""
    from app.llm import get_llm_client, close_llm_client

    close_llm_client()
    client1 = get_llm_client()
    client2 = get_llm_client()
    assert client1 is client2
    close_llm_client()


__all__ = []