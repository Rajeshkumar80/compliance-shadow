"""Business profile + applicability tests."""

from __future__ import annotations

import pytest

from app.schemas.business_profile import BusinessProfileIn
from app.rules.schema import SizeClass


def test_profile_defaults():
    profile = BusinessProfileIn(legal_name="Acme India")
    assert profile.size_class == SizeClass.small
    assert profile.sector == "all"
    assert profile.handles_personal_data is False


def test_profile_rejects_negative_headcount():
    with pytest.raises(ValueError):
        BusinessProfileIn(legal_name="Acme", employee_count=-1)


def test_create_and_get_profile(client):
    response = client.post(
        "/api/v1/business-profile",
        json={
            "legal_name": "Acme India",
            "size_class": "medium",
            "sector": "payments",
            "handles_payments": True,
        },
    )
    assert response.status_code == 201, response.text
    created = response.json()
    assert created["legal_name"] == "Acme India"
    assert created["size_class"] == "medium"

    fetched = client.get(f"/api/v1/business-profile/{created['profile_id']}")
    assert fetched.status_code == 200
    assert fetched.json()["profile_id"] == created["profile_id"]


def test_applicable_rules_endpoint(client):
    response = client.get("/api/v1/business-profile/applicable-rules?size_class=small")
    assert response.status_code == 200, response.text
    rules = response.json()
    assert rules, "rule library should not be empty"
    assert all(rule["jurisdiction"] == "IN" for rule in rules)
    assert all(rule["source_quote"] for rule in rules)


def test_applicable_rules_payments_filter(client):
    response = client.get(
        "/api/v1/business-profile/applicable-rules?handles_payments=true"
    )
    assert response.status_code == 200
    categories = {rule["category"] for rule in response.json()}
    assert categories <= {"financial"}
