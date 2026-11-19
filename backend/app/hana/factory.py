"""Repository factory.

Returns the correct ``Repository`` implementation based on ``DATA_BACKEND``:

- ``"local"`` (default) → :class:`~app.hana.local_repository.LocalRepository`
  backed by SQLAlchemy / SQLite. No external services required.
- ``"hana"`` → raises ``NotImplementedError``. SAP HANA Cloud integration is
  deferred behind this interface and will be unlocked in a future phase.

The ``get_repository`` FastAPI dependency calls this factory and returns a
repository bound to the current request's database session.
"""

from typing import TYPE_CHECKING

from fastapi import Depends

from app.config import Settings, get_settings
from app.db.local_store import get_db
from app.hana.repository import Repository

if TYPE_CHECKING:
    from sqlalchemy.orm import Session


def get_repository(
    settings: Settings = Depends(get_settings),
    db: "Session" = Depends(get_db),
) -> Repository:
    """FastAPI dependency — yields a ``Repository`` for the current request."""
    backend = settings.data_backend.lower()
    if backend == "local":
        from app.hana.local_repository import LocalRepository

        return LocalRepository(session=db)
    raise NotImplementedError(
        f"HANA backend deferred — DATA_BACKEND={backend!r} is not supported yet. "
        "Set DATA_BACKEND=local or implement HanaRepository."
    )
