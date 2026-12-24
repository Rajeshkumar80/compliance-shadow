"""Auth & RBAC helpers: HS256/OIDC JWT decode, ``get_current_org``, and ``require_role``.

When ``AUTH_REQUIRE_TOKEN=false`` (the default) and no bearer token is present,
dev mode returns ``DEFAULT_ORG_ID`` with role ``admin`` so local dev and existing
tests continue to work seamlessly. Whenever a Bearer token IS supplied (or when
``AUTH_REQUIRE_TOKEN=true``), signature, expiry, optional issuer/audience, and
RBAC role permissions are strictly enforced.
"""

from __future__ import annotations

import logging
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from enum import Enum
from typing import Callable, Optional

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.config import Settings, get_settings
from app.db.local_store import DEFAULT_ORG_ID

logger = logging.getLogger(__name__)
_bearer = HTTPBearer(auto_error=False)
_ACCESS_TOKEN_EXPIRE_HOURS = 8
_DEFAULT_DEV_SECRET = "dev-default-secret-change-me-in-production"


class Role(str, Enum):
    viewer = "viewer"
    analyst = "analyst"
    reviewer = "reviewer"
    admin = "admin"


@dataclass(frozen=True)
class AuthUser:
    org_id: str
    role: Role
    subject: str


def create_access_token(
    org_id: str,
    secret_key: str,
    expires_delta: Optional[timedelta] = None,
    role: str = Role.analyst.value,
    subject: Optional[str] = None,
    issuer: Optional[str] = None,
    audience: Optional[str] = None,
) -> str:
    """Return a signed HS256 JWT with ``sub``, ``role``, ``jti``, ``iat``, and ``exp``."""
    now = datetime.now(timezone.utc)
    expire = now + (expires_delta or timedelta(hours=_ACCESS_TOKEN_EXPIRE_HOURS))
    payload: dict[str, object] = {
        "sub": org_id,
        "role": Role(role).value,
        "actor": subject or org_id,
        "jti": str(uuid.uuid4()),
        "exp": expire,
        "iat": now,
    }
    if issuer:
        payload["iss"] = issuer
    if audience:
        payload["aud"] = audience
    return jwt.encode(payload, secret_key, algorithm="HS256")


def decode_access_claims(
    token: str,
    secret_key: str,
    issuer: Optional[str] = None,
    audience: Optional[str] = None,
) -> Optional[AuthUser]:
    """Decode and validate a JWT into an ``AuthUser``, returning ``None`` on failure."""
    try:
        kwargs: dict[str, object] = {"algorithms": ["HS256"]}
        if issuer:
            kwargs["issuer"] = issuer
        if audience:
            kwargs["audience"] = audience
        else:
            kwargs["options"] = {"verify_aud": False}
        payload = jwt.decode(token, secret_key, **kwargs)
        org_id = payload.get("sub")
        if not org_id:
            return None
        raw_role = str(payload.get("role") or Role.analyst.value).lower()
        try:
            role = Role(raw_role)
        except ValueError:
            return None
        actor = str(payload.get("actor") or org_id)
        return AuthUser(org_id=str(org_id), role=role, subject=actor)
    except jwt.PyJWTError:
        return None


def decode_access_token(token: str, secret_key: str) -> Optional[str]:
    """Decode a JWT and return ``org_id`` (the ``sub`` claim), or ``None``."""
    user = decode_access_claims(token, secret_key)
    return user.org_id if user is not None else None


def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(_bearer),
    settings: Settings = Depends(get_settings),
) -> AuthUser:
    """Resolve the caller's tenant and RBAC role."""
    if settings.auth_require_token and settings.secret_key == _DEFAULT_DEV_SECRET:
        logger.warning("AUTH_REQUIRE_TOKEN=true while using default dev SECRET_KEY; override in environment.")

    if credentials is not None:
        user = decode_access_claims(
            credentials.credentials,
            settings.secret_key,
            issuer=settings.auth_issuer,
            audience=settings.auth_audience,
        )
        if user is None:
            raise HTTPException(status_code=401, detail="Invalid or expired token")
        return user

    if not settings.auth_require_token:
        return AuthUser(org_id=DEFAULT_ORG_ID, role=Role.admin, subject="dev-local")

    raise HTTPException(
        status_code=401,
        detail="Authentication required. Supply a Bearer token.",
    )


def get_current_org(user: AuthUser = Depends(get_current_user)) -> str:
    """Return the caller's ``organisation_id``."""
    return user.org_id


def require_role(*allowed_roles: str) -> Callable[..., AuthUser]:
    """Dependency factory enforcing one of ``allowed_roles`` via HTTP 403."""
    allowed = {Role(r) for r in allowed_roles}

    def _dependency(user: AuthUser = Depends(get_current_user)) -> AuthUser:
        if user.role not in allowed:
            raise HTTPException(
                status_code=403,
                detail=f"Role '{user.role.value}' lacks permission for this action.",
            )
        return user

    return _dependency
