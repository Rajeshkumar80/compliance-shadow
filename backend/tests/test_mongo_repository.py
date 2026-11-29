"""Tests for MongoDB client, indexes, idempotent rule seeding, and repository round-trips."""

from __future__ import annotations

import os

import mongomock
import pytest
from pymongo.errors import DuplicateKeyError

from app.repository.mongo_client import (
    ensure_mongo_indexes,
    get_db,
    mask_mongo_uri,
    ping_mongo,
    seed_rules_to_mongo,
)
from app.store.mongo_store import MongoStore


def _mock_db():
    client = mongomock.MongoClient()
    return client["compliance_shadow_test"]


def test_mask_mongo_uri_never_leaks_credentials():
    masked = mask_mongo_uri("mongodb+srv://alice:s3cr3t@cluster0.example.mongodb.net/db")
    assert "alice" not in masked
    assert "s3cr3t" not in masked
    assert masked == "mongodb+srv://***@cluster0.example.mongodb.net"
    assert mask_mongo_uri(None) == "<unset>"


def test_ensure_mongo_indexes_creates_required_indexes():
    db = _mock_db()
    ensure_mongo_indexes(db)
    # Idempotent second call
    ensure_mongo_indexes(db)

    rules_idx = db["rules"].index_information()
    keys_list = [info["key"] for info in rules_idx.values()]
    assert [("rule_id", 1)] in keys_list
    assert [("authority", 1), ("category", 1)] in keys_list
    assert [("applies_to", 1)] in keys_list

    assert [("document_id", 1)] in [v["key"] for v in db["documents"].index_information().values()]
    assert [("document_id", 1), ("status", 1)] in [
        v["key"] for v in db["findings"].index_information().values()
    ]
    assert [("finding_id", 1)] in [v["key"] for v in db["reviews"].index_information().values()]
    assert [("run_id", 1)] in [v["key"] for v in db["runs"].index_information().values()]


def test_insert_read_by_rule_id_and_unique_index_rejects_duplicates():
    db = _mock_db()
    ensure_mongo_indexes(db)

    db["rules"].insert_one(
        {
            "rule_id": "IN-TEST-0001",
            "id": "IN-TEST-0001",
            "authority": "RBI",
            "category": "financial",
            "applies_to": ["all"],
        }
    )
    fetched = db["rules"].find_one({"rule_id": "IN-TEST-0001"})
    assert fetched is not None
    assert fetched["authority"] == "RBI"

    with pytest.raises(DuplicateKeyError):
        db["rules"].insert_one({"rule_id": "IN-TEST-0001", "id": "IN-TEST-0001-DUP"})


def test_seed_rules_to_mongo_is_idempotent():
    db = _mock_db()
    ensure_mongo_indexes(db)

    first = seed_rules_to_mongo(db)
    assert first["inserted"] > 0
    count_after_first = db["rules"].count_documents({})
    assert first["total_in_collection"] == count_after_first

    second = seed_rules_to_mongo(db)
    assert second["inserted"] == 0
    assert second["total_in_collection"] == count_after_first


def test_finding_round_trips_through_mongo_store():
    client = mongomock.MongoClient()
    db = client["compliance_shadow_test"]
    ensure_mongo_indexes(db)

    store = MongoStore()
    store._client = client
    store._db = db

    store.upsert_finding(
        {
            "id": "FIND-001",
            "document_id": "DOC-001",
            "rule_id": "IN-CERTIN-0001",
            "status": "candidate",
            "severity": "high",
        }
    )
    findings = store.list_findings(document_id="DOC-001")
    assert len(findings) == 1
    assert findings[0]["id"] == "FIND-001"
    assert findings[0]["rule_id"] == "IN-CERTIN-0001"


@pytest.mark.skipif(not os.getenv("MONGO_URI"), reason="MONGO_URI is unset")
def test_live_mongo_round_trip():
    ok, detail = ping_mongo()
    assert ok, detail
    db = get_db()
    assert db is not None
    ensure_mongo_indexes(db)
    first = seed_rules_to_mongo(db)
    second = seed_rules_to_mongo(db)
    assert first["total_in_collection"] == second["total_in_collection"]
    sample = db["rules"].find_one({})
    assert sample is not None
    fetched = db["rules"].find_one({"rule_id": sample["rule_id"]})
    assert fetched is not None
