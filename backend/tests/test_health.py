"""Health endpoint tests."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient


def test_health_endpoint():
    """GET /health returns 200 with status ok."""
    from app.main import create_app

    client = TestClient(create_app())
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}