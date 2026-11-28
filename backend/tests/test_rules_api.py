"""Rules API tests."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import create_app
from app.store.factory import close_store


def setup_module():
    close_store()


def teardown_module():
    close_store()


def test_list_rules():
    """GET /api/v1/rules returns paginated rules."""
    from app.db.models import RegulatoryRule
    from app.db.local_store import SessionLocal
    
    db = SessionLocal()
    try:
        rule = RegulatoryRule(
            rule_id="IN-API-0001",
            organisation_id="ORG001",
            version_label="v1",
            title="API Test Rule",
            obligation="API test obligation text that is long enough.",
            category="general",
            applies_to=["all"],
            sector_tags=["all"],
            jurisdiction="IN",
            authority="API",
            status="active",
        )
        db.add(rule)
        db.commit()
    finally:
        db.close()

    app = create_app()
    client = TestClient(app)
    response = client.get("/api/v1/rules?limit=100")
    assert response.status_code == 200
    data = response.json()
    assert "items" in data
    assert data["total"] >= 1
    assert any(item["rule_id"] == "IN-API-0001" for item in data["items"])


def test_list_rules_with_filters():
    """GET /api/v1/rules with filters."""
    from app.db.models import RegulatoryRule
    from app.db.local_store import SessionLocal
    
    db = SessionLocal()
    try:
        rule = RegulatoryRule(
            rule_id="IN-API-0002",
            organisation_id="ORG001",
            version_label="v1",
            title="Tax Rule",
            obligation="Tax obligation text that is long enough.",
            category="tax",
            applies_to=["all"],
            sector_tags=["all"],
            jurisdiction="IN",
            authority="TAX",
            status="active",
        )
        db.add(rule)
        db.commit()
    finally:
        db.close()

    app = create_app()
    client = TestClient(app)

    # Filter by authority
    response = client.get("/api/v1/rules?authority=TAX")
    assert response.status_code == 200
    data = response.json()
    assert all(item["authority"] == "TAX" for item in data["items"])

    # Filter by category
    response = client.get("/api/v1/rules?category=tax")
    assert response.status_code == 200
    data = response.json()
    assert all(item["category"] == "tax" for item in data["items"])


def test_get_rule():
    """GET /api/v1/rules/{id} returns rule."""
    from app.db.models import RegulatoryRule
    from app.db.local_store import SessionLocal
    
    db = SessionLocal()
    try:
        rule = RegulatoryRule(
            rule_id="IN-API-0003",
            organisation_id="ORG001",
            version_label="v1",
            title="Single Rule",
            obligation="Single rule obligation text that is long enough.",
            category="general",
            applies_to=["all"],
            sector_tags=["all"],
            jurisdiction="IN",
            authority="API",
            status="active",
        )
        db.add(rule)
        db.commit()
    finally:
        db.close()

    app = create_app()
    client = TestClient(app)
    response = client.get("/api/v1/rules/IN-API-0003")
    assert response.status_code == 200
    data = response.json()
    assert data["rule_id"] == "IN-API-0003"
    assert data["title"] == "Single Rule"


def test_get_rule_not_found():
    """GET /api/v1/rules/{id} returns 404 for unknown rule."""
    app = create_app()
    client = TestClient(app)
    response = client.get("/api/v1/rules/IN-NONEXISTENT")
    assert response.status_code == 404


def test_rules_stats():
    """GET /api/v1/rules/stats/summary returns statistics."""
    from app.db.models import RegulatoryRule
    from app.db.local_store import SessionLocal
    
    db = SessionLocal()
    try:
        rule = RegulatoryRule(
            rule_id="IN-API-0004",
            organisation_id="ORG001",
            version_label="v1",
            title="Stats Rule",
            obligation="Stats obligation text that is long enough.",
            category="cyber",
            applies_to=["all"],
            sector_tags=["all"],
            jurisdiction="IN",
            authority="STATS",
            status="active",
        )
        db.add(rule)
        db.commit()
    finally:
        db.close()

    app = create_app()
    client = TestClient(app)
    response = client.get("/api/v1/rules/stats/summary")
    assert response.status_code == 200
    data = response.json()
    assert "total_versions" in data
    assert "unique_rules" in data
    assert "by_authority" in data
    assert "by_category" in data
    assert data["unique_rules"] >= 1


__all__ = []