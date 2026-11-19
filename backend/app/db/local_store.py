"""Local SQLite store: engine, session factory, schema init + seed, and the
``get_db`` FastAPI dependency.

``DATA_BACKEND=local`` (the default) selects this store. The module-level
``engine`` and ``SessionLocal`` are reference-replaced by the test fixture to
point at a temp database.
"""

import os
from datetime import datetime
from pathlib import Path
from typing import Generator, Optional

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.db.models import (
    Base,
    BusinessRecord,
    DocumentVersion,
    Organisation,
    RegulatoryRule,
    RuleEvidence,
    SourceDocument,
)

# The id of the organisation seeded by init_db(); used as the default org by the
# auth dependency when no bearer token is supplied.
DEFAULT_ORG_ID = "ORG001"


def _default_db_path() -> Path:
    """Path to ``backend/.data/compliance.db`` (created if missing)."""
    # __file__ is backend/app/db/local_store.py → .parent.parent.parent = backend/
    backend_dir = Path(__file__).resolve().parent.parent.parent
    data_dir = backend_dir / ".data"
    data_dir.mkdir(parents=True, exist_ok=True)
    return data_dir / "compliance.db"


DATABASE_URL: str = os.environ.get(
    "DATABASE_URL", f"sqlite:///{_default_db_path().as_posix()}"
)

engine = create_engine(
    DATABASE_URL, connect_args={"check_same_thread": False}, future=True
)

SessionLocal = sessionmaker(
    bind=engine, autoflush=False, expire_on_commit=False, future=True
)


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency yielding a scoped session (closed on exit)."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def _seed(db: Session) -> None:
    """Seed sample data so list endpoints return data with no cloud keys."""
    if db.get(Organisation, DEFAULT_ORG_ID) is not None:
        return

    db.add(
        Organisation(
            organisation_id=DEFAULT_ORG_ID,
            name="Acme Exports Pvt Ltd",
            jurisdiction="IN",
            industry="export",
            policy_profile="default",
        )
    )

    db.add(
        SourceDocument(
            source_id="SRC001",
            organisation_id=DEFAULT_ORG_ID,
            source_url="https://example.gov.in/notification.pdf",
            authority="DGFT",
            title="Sample Export Documentation Notification",
            publication_date="2024-01-15",
            content_hash="sha256:sample",
            duckduckgo_query="DGFT export notification",
        )
    )

    db.add(
        DocumentVersion(
            version_id="VER001",
            document_id="SRC001",
            organisation_id=DEFAULT_ORG_ID,
            version_label="v1",
            retrieval_timestamp=datetime.utcnow(),
            extraction_status="complete",
        )
    )

    # A versioned rule — a single version is seeded here.
    db.add(
        RegulatoryRule(
            rule_id="RULE001",
            organisation_id=DEFAULT_ORG_ID,
            version_label="v1",
            title="Maintain valid export documentation",
            obligation="Exporters shall maintain valid export documentation for each shipment.",
            effective_date="2024-04-01",
            jurisdiction="IN",
            status="active",
        )
    )

    db.add(
        RuleEvidence(
            rule_id="RULE001",
            organisation_id=DEFAULT_ORG_ID,
            document_version="v1",
            page=4,
            clause_reference="3.2",
            supporting_excerpt="Exporters shall maintain valid export documentation for each shipment.",
            pinecone_vector_id=None,
        )
    )

    for shipment_id in ("SHIP001", "SHIP002"):
        db.add(
            BusinessRecord(
                organisation_id=DEFAULT_ORG_ID,
                record_type="shipment",
                shipment_id=shipment_id,
                record_metadata={"destination": "sample-destination"},
            )
        )

    db.commit()


def init_db() -> None:
    """Create all tables (if absent) and seed sample data (idempotent)."""
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as session:
        _seed(session)


__all__ = [
    "DEFAULT_ORG_ID",
    "DATABASE_URL",
    "engine",
    "SessionLocal",
    "get_db",
    "init_db",
]
