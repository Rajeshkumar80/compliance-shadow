"""Pytest fixtures.

The ``client`` fixture wires a TestClient against a temporary SQLite database,
monkey-patches ``app.db.local_store`` engine + SessionLocal, calls ``init_db``
with the temp DB, and tears down cleanly. A session-scoped database is created
and seeded first so tests that build their own app still have a schema.
"""

import os
import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, inspect
from sqlalchemy.orm import sessionmaker

# Point the module-level engine at a throwaway DB before any app module binds
# to it. Tests that call create_app() without the ``client`` fixture then still
# get an initialised schema instead of an empty checkout-local database.
_TEST_DB = Path(tempfile.mkdtemp(prefix="compliance-shadow-tests-")) / "session.db"
os.environ["DATABASE_URL"] = f"sqlite:///{_TEST_DB.as_posix()}"

import app.db.local_store as store_module
from app.db.local_store import DEFAULT_ORG_ID
from app.db.models import Base, RegulatoryRule, RuleEvidence
from app.repository import factory as factory_module
from app.repository.local_repository import LocalRepository


@pytest.fixture(scope="session", autouse=True)
def _initialised_session_db():
    """Create + seed the session database used by tests that skip ``client``."""
    store_module.init_db()


@pytest.fixture(scope="function")
def db_session():
    """Yield a SQLAlchemy session against a fresh in-memory SQLite DB."""
    engine = create_engine(
        "sqlite:///:memory:", connect_args={"check_same_thread": False}, future=True
    )
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False, future=True)
    session = Session()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


@pytest.fixture(scope="function")
def repo(db_session):
    """Yield a LocalRepository backed by the in-memory session."""
    return LocalRepository(session=db_session)


@pytest.fixture(scope="function")
def client(tmp_path, monkeypatch):
    """TestClient with an isolated temp SQLite database."""
    db_path = tmp_path / "test.db"
    db_url = f"sqlite:///{db_path.as_posix()}"

    test_engine = create_engine(
        db_url, connect_args={"check_same_thread": False}, future=True
    )
    TestSession = sessionmaker(
        bind=test_engine, autoflush=False, expire_on_commit=False, future=True
    )

    # Create all tables on the test engine BEFORE importing app modules
    Base.metadata.create_all(bind=test_engine)
    tables = set(inspect(test_engine).get_table_names())
    assert {
        RegulatoryRule.__tablename__,
        RuleEvidence.__tablename__,
    } <= tables, f"missing tables: {tables}"

    # Patch module-level engine + SessionLocal in local_store.
    monkeypatch.setattr(store_module, "engine", test_engine)
    monkeypatch.setattr(store_module, "SessionLocal", TestSession)
    monkeypatch.setattr(store_module, "DATABASE_URL", db_url)

    # Patch get_db to use the patched SessionLocal.
    def patched_get_db():
        db = TestSession()
        try:
            yield db
        finally:
            db.close()

    monkeypatch.setattr(store_module, "get_db", patched_get_db)

    # Import app after patches are in place.
    from app.db.local_store import init_db as _init_db
    _init_db()

    from app.main import app as fastapi_app

    # The DI dependency graph captured factory_module.get_db at import time;
    # override that exact callable so every route uses the temp database.
    fastapi_app.dependency_overrides[factory_module.get_db] = patched_get_db
    with TestClient(fastapi_app) as c:
        yield c
    fastapi_app.dependency_overrides.clear()
