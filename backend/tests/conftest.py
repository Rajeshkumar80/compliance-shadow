"""Pytest fixtures.

The ``client`` fixture wires a TestClient against a temporary in-memory SQLite
database, monkey-patches ``app.db.local_store`` engine + SessionLocal, calls
``init_db`` with the temp DB, and tears down cleanly.
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

import app.db.local_store as store_module
from app.db.local_store import DEFAULT_ORG_ID
from app.db.models import Base
from app.hana import factory as factory_module
from app.hana.local_repository import LocalRepository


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
    from app.db.models import Base
    Base.metadata.create_all(bind=test_engine)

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
