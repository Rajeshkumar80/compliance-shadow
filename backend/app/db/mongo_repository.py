"""MongoDB implementation of the Repository interface.

Implements all 50+ abstract methods from ``app.repository.repository.Repository``
using Motor (async MongoDB driver) with Pydantic models for validation.

Usage:
    from app.db.mongo_repository import MongoRepository
    repo = MongoRepository(mongo_uri, database_name)
    await repo.connect()
    org = await repo.create_organisation({"name": "Acme", "jurisdiction": "IN"})
"""

import uuid
from datetime import datetime
from typing import Any, Optional

from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from pymongo import ASCENDING, DESCENDING
from pymongo.errors import DuplicateKeyError

from app.db.mongo_models import COLLECTION_MODELS, INDEXES
from app.repository.repository import Repository


def _uuid() -> str:
    return str(uuid.uuid4())


def _now() -> datetime:
    return datetime.utcnow()


class MongoRepository(Repository):
    """Async MongoDB repository implementing the full Repository interface."""

    def __init__(self, mongo_uri: str, database_name: str = "compliance_shadow"):
        self._client: Optional[AsyncIOMotorClient] = None
        self._db: Optional[AsyncIOMotorDatabase] = None
        self._mongo_uri = mongo_uri
        self._database_name = database_name

    async def connect(self) -> None:
        """Initialize connection and create indexes."""
        if self._client is not None:
            return
        self._client = AsyncIOMotorClient(self._mongo_uri)
        self._db = self._client[self._database_name]
        await self._create_indexes()

    async def close(self) -> None:
        if self._client:
            self._client.close()
            self._client = None
            self._db = None

    @property
    def db(self) -> AsyncIOMotorDatabase:
        if self._db is None:
            raise RuntimeError("MongoRepository not connected. Call connect() first.")
        return self._db

    def _col(self, name: str):
        return self.db[name]

    async def _create_indexes(self) -> None:
        for coll_name, fields in INDEXES.items():
            coll = self._col(coll_name)
            for field in fields:
                await coll.create_index([(field, ASCENDING)])

    # ==================== Helpers ====================

    def _add_org_and_timestamps(self, data: dict, organisation_id: str) -> dict:
        data = dict(data)
        data.setdefault("organisation_id", organisation_id)
        data.setdefault("created_at", _now())
        data.setdefault("updated_at", _now())
        return data

    def _update_timestamps(self, data: dict) -> dict:
        data = dict(data)
        data["updated_at"] = _now()
        return data

    async def _insert_one(self, coll_name: str, doc: dict) -> Any:
        model = COLLECTION_MODELS[coll_name]
        validated = model(**doc)
        await self._col(coll_name).insert_one(validated.model_dump(by_alias=True))
        return validated

    async def _find_one(self, coll_name: str, query: dict) -> Optional[Any]:
        model = COLLECTION_MODELS[coll_name]
        doc = await self._col(coll_name).find_one(query)
        return model(**doc) if doc else None

    async def _find_list(
        self, coll_name: str, query: dict, limit: int = 20, offset: int = 0
    ) -> tuple[list[Any], int]:
        model = COLLECTION_MODELS[coll_name]
        coll = self._col(coll_name)
        total = await coll.count_documents(query)
        cursor = coll.find(query).sort("created_at", DESCENDING).skip(offset).limit(limit)
        docs = await cursor.to_list(length=limit)
        return [model(**doc) for doc in docs], total

    async def _update_one(self, coll_name: str, query: dict, update: dict) -> Optional[Any]:
        model = COLLECTION_MODELS[coll_name]
        update = self._update_timestamps(update)
        result = await self._col(coll_name).find_one_and_update(
            query, {"$set": update}, return_document=True
        )
        return model(**result) if result else None

    # ==================== Organisation ====================

    async def create_organisation(self, data: dict[str, Any]) -> Any:
        data = dict(data)
        data.setdefault("organisation_id", _uuid())
        data.setdefault("created_at", _now())
        data.setdefault("updated_at", _now())
        return await self._insert_one("organisations", data)

    async def get_organisation(self, organisation_id: str) -> Optional[Any]:
        return await self._find_one("organisations", {"_id": organisation_id})

    async def list_organisations(
        self, limit: int = 20, offset: int = 0
    ) -> tuple[list[Any], int]:
        return await self._find_list("organisations", {}, limit, offset)

    # ==================== SourceDocument ====================

    async def create_source_document(
        self, organisation_id: str, data: dict[str, Any]
    ) -> Any:
        data = self._add_org_and_timestamps(data, organisation_id)
        data.setdefault("source_id", _uuid())
        return await self._insert_one("source_documents", data)

    async def get_source_document(self, source_id: str) -> Optional[Any]:
        return await self._find_one("source_documents", {"_id": source_id})

    async def list_source_documents(
        self, organisation_id: str, limit: int = 20, offset: int = 0
    ) -> tuple[list[Any], int]:
        return await self._find_list(
            "source_documents", {"organisation_id": organisation_id}, limit, offset
        )

    # ==================== DocumentVersion ====================

    async def create_document_version(
        self, organisation_id: str, document_id: str, data: dict[str, Any]
    ) -> Any:
        data = self._add_org_and_timestamps(data, organisation_id)
        data.setdefault("version_id", _uuid())
        data.setdefault("document_id", document_id)
        return await self._insert_one("document_versions", data)

    async def get_document_version(self, version_id: str) -> Optional[Any]:
        return await self._find_one("document_versions", {"_id": version_id})

    async def list_document_versions(
        self, document_id: str, organisation_id: str, limit: int = 20, offset: int = 0
    ) -> tuple[list[Any], int]:
        return await self._find_list(
            "document_versions",
            {"document_id": document_id, "organisation_id": organisation_id},
            limit,
            offset,
        )

    # ==================== RegulatoryRule (versioned) ====================

    async def create_regulatory_rule(
        self, organisation_id: str, data: dict[str, Any]
    ) -> Any:
        """Insert a new version row for the rule (keeps all prior versions)."""
        data = self._add_org_and_timestamps(data, organisation_id)
        data.setdefault("id", _uuid())
        data.setdefault("rule_id", data.get("rule_id") or _uuid())
        return await self._insert_one("regulatory_rules", data)

    async def get_regulatory_rule(self, row_pk: str) -> Optional[Any]:
        """Fetch a row by its surrogate PK (id column)."""
        return await self._find_one("regulatory_rules", {"_id": row_pk})

    async def list_regulatory_rules(
        self, organisation_id: str, limit: int = 20, offset: int = 0
    ) -> tuple[list[Any], int]:
        return await self._find_list(
            "regulatory_rules", {"organisation_id": organisation_id}, limit, offset
        )

    async def list_rule_versions(
        self, rule_id: str, organisation_id: str
    ) -> list[Any]:
        """Return all version rows for the given logical rule_id."""
        coll = self._col("regulatory_rules")
        cursor = coll.find(
            {"rule_id": rule_id, "organisation_id": organisation_id}
        ).sort("created_at", ASCENDING)
        docs = await cursor.to_list(length=1000)
        model = COLLECTION_MODELS["regulatory_rules"]
        return [model(**doc) for doc in docs]

    # ==================== RuleEvidence ====================

    async def create_rule_evidence(
        self, organisation_id: str, data: dict[str, Any]
    ) -> Any:
        data = self._add_org_and_timestamps(data, organisation_id)
        data.setdefault("evidence_id", _uuid())
        return await self._insert_one("rule_evidence", data)

    async def get_rule_evidence(self, evidence_id: str) -> Optional[Any]:
        return await self._find_one("rule_evidence", {"_id": evidence_id})

    async def list_rule_evidence(
        self, rule_id: str, organisation_id: str, limit: int = 20, offset: int = 0
    ) -> tuple[list[Any], int]:
        return await self._find_list(
            "rule_evidence",
            {"rule_id": rule_id, "organisation_id": organisation_id},
            limit,
            offset,
        )

    # ==================== RegulatoryChange ====================

    async def create_regulatory_change(
        self, organisation_id: str, data: dict[str, Any]
    ) -> Any:
        data = self._add_org_and_timestamps(data, organisation_id)
        data.setdefault("change_id", _uuid())
        return await self._insert_one("regulatory_changes", data)

    async def get_regulatory_change(self, change_id: str) -> Optional[Any]:
        return await self._find_one("regulatory_changes", {"_id": change_id})

    async def list_regulatory_changes(
        self, organisation_id: str, limit: int = 20, offset: int = 0
    ) -> tuple[list[Any], int]:
        return await self._find_list(
            "regulatory_changes", {"organisation_id": organisation_id}, limit, offset
        )

    # ==================== OrganizationProfile ====================

    async def create_organization_profile(
        self, organisation_id: str, data: dict[str, Any]
    ) -> Any:
        data = self._add_org_and_timestamps(data, organisation_id)
        data.setdefault("profile_id", _uuid())
        return await self._insert_one("organization_profiles", data)

    async def get_organization_profile(self, profile_id: str) -> Optional[Any]:
        return await self._find_one("organization_profiles", {"_id": profile_id})

    # ==================== BusinessRecord ====================

    async def create_business_record(
        self, organisation_id: str, data: dict[str, Any]
    ) -> Any:
        data = self._add_org_and_timestamps(data, organisation_id)
        data.setdefault("record_id", _uuid())
        return await self._insert_one("business_records", data)

    async def get_business_record(self, record_id: str) -> Optional[Any]:
        return await self._find_one("business_records", {"_id": record_id})

    async def list_business_records(
        self, organisation_id: str, limit: int = 20, offset: int = 0
    ) -> tuple[list[Any], int]:
        return await self._find_list(
            "business_records", {"organisation_id": organisation_id}, limit, offset
        )

    # ==================== RepositoryScan ====================

    async def create_repository_scan(
        self, organisation_id: str, data: dict[str, Any]
    ) -> Any:
        data = self._add_org_and_timestamps(data, organisation_id)
        data.setdefault("scan_id", _uuid())
        return await self._insert_one("repository_scans", data)

    async def get_repository_scan(self, scan_id: str) -> Optional[Any]:
        return await self._find_one("repository_scans", {"_id": scan_id})

    async def update_repository_scan(
        self, scan_id: str, data: dict[str, Any]
    ) -> Optional[Any]:
        return await self._update_one("repository_scans", {"_id": scan_id}, data)

    async def list_repository_scans(
        self, organisation_id: str, limit: int = 20, offset: int = 0
    ) -> tuple[list[Any], int]:
        return await self._find_list(
            "repository_scans", {"organisation_id": organisation_id}, limit, offset
        )

    # ==================== RepositoryFinding ====================

    async def create_repository_finding(
        self, organisation_id: str, scan_id: str, data: dict[str, Any]
    ) -> Any:
        data = self._add_org_and_timestamps(data, organisation_id)
        data.setdefault("finding_id", _uuid())
        data.setdefault("scan_id", scan_id)
        return await self._insert_one("repository_findings", data)

    async def get_repository_finding(self, finding_id: str) -> Optional[Any]:
        return await self._find_one("repository_findings", {"_id": finding_id})

    async def update_repository_finding(
        self, finding_id: str, data: dict[str, Any]
    ) -> Optional[Any]:
        return await self._update_one("repository_findings", {"_id": finding_id}, data)

    async def list_repository_findings(
        self, organisation_id: str, limit: int = 20, offset: int = 0
    ) -> tuple[list[Any], int]:
        return await self._find_list(
            "repository_findings", {"organisation_id": organisation_id}, limit, offset
        )

    # ==================== FindingEvidence ====================

    async def create_finding_evidence(
        self, organisation_id: str, finding_id: str, data: dict[str, Any]
    ) -> Any:
        data = self._add_org_and_timestamps(data, organisation_id)
        data.setdefault("evidence_id", _uuid())
        data.setdefault("finding_id", finding_id)
        return await self._insert_one("finding_evidence", data)

    async def get_finding_evidence(self, evidence_id: str) -> Optional[Any]:
        return await self._find_one("finding_evidence", {"_id": evidence_id})

    async def list_finding_evidence(
        self, finding_id: str, organisation_id: str, limit: int = 20, offset: int = 0
    ) -> tuple[list[Any], int]:
        return await self._find_list(
            "finding_evidence",
            {"finding_id": finding_id, "organisation_id": organisation_id},
            limit,
            offset,
        )

    # ==================== LangSmithRun ====================

    async def create_langsmith_run(
        self, organisation_id: str, data: dict[str, Any]
    ) -> Any:
        data = self._add_org_and_timestamps(data, organisation_id)
        data.setdefault("run_id", _uuid())
        return await self._insert_one("langsmith_runs", data)

    async def get_langsmith_run(self, run_id: str) -> Optional[Any]:
        return await self._find_one("langsmith_runs", {"_id": run_id})

    # ==================== RemediationProposal ====================

    async def create_remediation_proposal(
        self, organisation_id: str, finding_id: str, data: dict[str, Any]
    ) -> Any:
        data = self._add_org_and_timestamps(data, organisation_id)
        data.setdefault("proposal_id", _uuid())
        data.setdefault("finding_id", finding_id)
        return await self._insert_one("remediation_proposals", data)

    async def get_remediation_proposal(self, proposal_id: str) -> Optional[Any]:
        return await self._find_one("remediation_proposals", {"_id": proposal_id})

    async def list_remediation_proposals(
        self, organisation_id: str, limit: int = 20, offset: int = 0
    ) -> tuple[list[Any], int]:
        return await self._find_list(
            "remediation_proposals", {"organisation_id": organisation_id}, limit, offset
        )

    # ==================== ReviewDecision ====================

    async def create_review_decision(
        self, organisation_id: str, finding_id: str, data: dict[str, Any]
    ) -> Any:
        data = self._add_org_and_timestamps(data, organisation_id)
        data.setdefault("decision_id", _uuid())
        data.setdefault("finding_id", finding_id)
        return await self._insert_one("review_decisions", data)

    async def get_review_decision(self, decision_id: str) -> Optional[Any]:
        return await self._find_one("review_decisions", {"_id": decision_id})

    async def list_review_decisions(
        self, finding_id: str, organisation_id: str, limit: int = 20, offset: int = 0
    ) -> tuple[list[Any], int]:
        return await self._find_list(
            "review_decisions",
            {"finding_id": finding_id, "organisation_id": organisation_id},
            limit,
            offset,
        )

    # ==================== ImpactAssessment ====================

    async def create_impact_assessment(
        self, organisation_id: str, data: dict[str, Any]
    ) -> Any:
        data = self._add_org_and_timestamps(data, organisation_id)
        data.setdefault("assessment_id", _uuid())
        return await self._insert_one("impact_assessments", data)

    async def get_impact_assessment(self, assessment_id: str) -> Optional[Any]:
        return await self._find_one("impact_assessments", {"_id": assessment_id})

    async def list_impact_assessments(
        self, organisation_id: str, limit: int = 20, offset: int = 0
    ) -> tuple[list[Any], int]:
        return await self._find_list(
            "impact_assessments", {"organisation_id": organisation_id}, limit, offset
        )


# ==================== Factory for sync compatibility ====================

class SyncMongoRepository:
    """Synchronous wrapper for MongoRepository (for FastAPI sync routes).

    Motor binds its client to one event loop. A dedicated background loop
    keeps every call on the same loop, so this works from sync routes,
    background jobs and async routes alike (``asyncio.run`` per call does not).
    """

    def __init__(self, mongo_uri: str, database_name: str = "compliance_shadow"):
        self._async_repo = MongoRepository(mongo_uri, database_name)
        self._loop = None
        self._thread = None
        self._connected = False

    def _ensure_loop(self) -> None:
        if self._loop is not None:
            return
        import asyncio
        import threading

        loop = asyncio.new_event_loop()
        thread = threading.Thread(target=loop.run_forever, daemon=True)
        thread.start()
        self._loop, self._thread = loop, thread

    def _run(self, coroutine):
        import asyncio

        self._ensure_loop()
        return asyncio.run_coroutine_threadsafe(coroutine, self._loop).result()

    def _ensure_connected(self) -> None:
        if not self._connected:
            self._run(self._async_repo.connect())
            self._connected = True

    def __getattr__(self, name: str):
        """Delegate to async repo with sync wrapper."""
        attr = getattr(self._async_repo, name)
        if callable(attr):
            def sync_wrapper(*args, **kwargs):
                self._ensure_connected()
                return self._run(attr(*args, **kwargs))
            return sync_wrapper
        return attr

    def ping(self) -> None:
        """Connect and ping MongoDB (raises when unreachable)."""
        self._ensure_connected()
        self._run(self._async_repo.db.command("ping"))

    def close(self) -> None:
        if self._connected:
            self._run(self._async_repo.close())
            self._connected = False
        if self._loop is not None:
            self._loop.call_soon_threadsafe(self._loop.stop)
            self._thread.join(timeout=5)
            self._loop, self._thread = None, None