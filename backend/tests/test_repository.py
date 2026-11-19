"""Tests for LocalRepository.

Covers:
- Create and retrieve an organisation.
- Create a regulatory rule twice with different version labels — expect two rows.
- Create and list repository findings filtered by organisation_id.
- Pagination: list_repository_findings returns correct total.
"""

import pytest

from app.db.local_store import DEFAULT_ORG_ID


def test_create_and_get_organisation(repo):
    org = repo.create_organisation({
        "organisation_id": "TESTORG1",
        "name": "Test Organisation",
        "jurisdiction": "IN",
    })
    assert org.organisation_id == "TESTORG1"

    fetched = repo.get_organisation("TESTORG1")
    assert fetched is not None
    assert fetched.name == "Test Organisation"


def test_list_organisations_returns_created(repo):
    repo.create_organisation({"organisation_id": "ORG_A", "name": "Org A"})
    repo.create_organisation({"organisation_id": "ORG_B", "name": "Org B"})
    items, total = repo.list_organisations(limit=10, offset=0)
    org_ids = {o.organisation_id for o in items}
    assert "ORG_A" in org_ids
    assert "ORG_B" in org_ids
    assert total >= 2


def test_create_rule_twice_keeps_two_versions(repo):
    """Creating a rule twice with different version_labels must produce two rows
    sharing the same rule_id (versioning — never overwrite)."""
    # Seed a parent org first.
    repo.create_organisation({"organisation_id": "RULEORG", "name": "Rule Org"})

    row1 = repo.create_regulatory_rule(
        organisation_id="RULEORG",
        data={"rule_id": "RULE_X", "version_label": "v1", "title": "Rule X v1"},
    )
    row2 = repo.create_regulatory_rule(
        organisation_id="RULEORG",
        data={"rule_id": "RULE_X", "version_label": "v2", "title": "Rule X v2"},
    )

    # Both rows exist and have distinct PKs.
    assert row1.id != row2.id
    assert row1.rule_id == row2.rule_id == "RULE_X"

    versions = repo.list_rule_versions("RULE_X", "RULEORG")
    assert len(versions) == 2
    labels = {v.version_label for v in versions}
    assert labels == {"v1", "v2"}


def test_create_and_list_findings_filtered_by_org(repo):
    """Findings are filtered by organisation_id; another org's findings are not
    returned."""
    repo.create_organisation({"organisation_id": "ORG_FIND1", "name": "F1"})
    repo.create_organisation({"organisation_id": "ORG_FIND2", "name": "F2"})

    # Create a scan for org1.
    scan = repo.create_repository_scan(
        organisation_id="ORG_FIND1",
        data={"repository_url": "https://github.com/example/repo"},
    )
    scan_id = scan.scan_id

    # Two findings for org1.
    repo.create_repository_finding("ORG_FIND1", scan_id, {"summary": "Finding A"})
    repo.create_repository_finding("ORG_FIND1", scan_id, {"summary": "Finding B"})

    # One finding for org2 (different scan).
    scan2 = repo.create_repository_scan(
        organisation_id="ORG_FIND2",
        data={"repository_url": "https://github.com/example/repo2"},
    )
    repo.create_repository_finding("ORG_FIND2", scan2.scan_id, {"summary": "Finding C"})

    org1_items, org1_total = repo.list_repository_findings("ORG_FIND1")
    org2_items, org2_total = repo.list_repository_findings("ORG_FIND2")

    assert org1_total == 2
    assert org2_total == 1
    summaries1 = {f.summary for f in org1_items}
    assert summaries1 == {"Finding A", "Finding B"}


def test_pagination_total(repo):
    """list_repository_findings returns the correct total even when paginated."""
    repo.create_organisation({"organisation_id": "PGORG", "name": "PG"})
    scan = repo.create_repository_scan("PGORG", {"repository_url": "https://github.com/x/y"})
    for i in range(5):
        repo.create_repository_finding("PGORG", scan.scan_id, {"summary": f"F{i}"})

    page, total = repo.list_repository_findings("PGORG", limit=2, offset=0)
    assert total == 5
    assert len(page) == 2
