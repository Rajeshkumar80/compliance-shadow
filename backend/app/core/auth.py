"""Auth helpers: HS256 JWT creation/decode and the ``get_current_org`` FastAPI
dependency.

When ``AUTH_REQUIRE_TOKEN=false`` (the default) and no bearer token is present,
the dependency returns the seeded default org id so local dev and verification
work without any auth setup.
"""

from datetime import datetime, timedelta, timezone
from typing import Optional

import jwt
from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.config import Settings, get_settings
from app.db.local_store import DEFAULT_ORG_ID

_bearer = HTTPBearer(auto_error=False)

# Token expiry (default generous for local dev).
_ACCESS_TOKEN_EXPIRE_HOURS = 24


def create_access_token(
    org_id: str,
    secret_key: str,
    expires_delta: Optional[timedelta] = None,
) -> str:
    """Return a signed HS256 JWT with ``sub=org_id``."""
    expire = datetime.now(timezone.utc) + (
        expires_delta or timedelta(hours=_ACCESS_TOKEN_EXPIRE_HOURS)
    )
    payload = {"sub": org_id, "exp": expire, "iat": datetime.now(timezone.utc)}
    return jwt.encode(payload, secret_key, algorithm="HS256")


def decode_access_token(token: str, secret_key: str) -> Optional[str]:
    """Decode a JWT and return ``org_id`` (the ``sub`` claim), or ``None``."""
    try:
        payload = jwt.decode(token, secret_key, algorithms=["HS256"])
        return payload.get("sub")
    except jwt.PyJWTError:
        return None


def get_current_org(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(_bearer),
    settings: Settings = Depends(get_settings),
) -> str:
    """FastAPI dependency returning the caller's ``organisation_id``.

    Resolution order:
    1. ``Authorization: Bearer <token>`` header present → decode the JWT.
    2. No token + ``AUTH_REQUIRE_TOKEN=false`` → fall back to ``DEFAULT_ORG_ID``.
    3. No token + ``AUTH_REQUIRE_TOKEN=true`` → 401.
    """
    if credentials is not None:
        org_id = decode_access_token(credentials.credentials, settings.secret_key)
        if org_id is None:
            raise HTTPException(status_code=401, detail="Invalid or expired token")
        return org_id

    if not settings.auth_require_token:
        return DEFAULT_ORG_ID

    raise HTTPException(
        status_code=401,
        detail="Authentication required. Supply a Bearer token.",
    )
