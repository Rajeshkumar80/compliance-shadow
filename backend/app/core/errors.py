"""Middleware and global exception handling.

Provides:
- :class:`RequestIdMiddleware` — attaches a UUID ``request_id`` to every
  request and response.
- :func:`add_exception_handlers` — registers the global handler returning an
  :class:`~app.schemas.common.ErrorResponse`. Never leaks stack traces, secrets,
  prompts, or internal DB errors.
- :func:`add_cors_middleware` — adds CORS using ``ALLOWED_ORIGINS`` from settings.
"""

import uuid
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.middleware.base import BaseHTTPMiddleware

from app.schemas.common import ErrorResponse

_ERROR_CODES = {
    400: "BAD_REQUEST",
    401: "UNAUTHORIZED",
    403: "FORBIDDEN",
    404: "NOT_FOUND",
    409: "CONFLICT",
    422: "VALIDATION_ERROR",
    429: "RATE_LIMITED",
    500: "INTERNAL_ERROR",
}


class RequestIdMiddleware(BaseHTTPMiddleware):
    """Generates a UUID request_id per request; exposes it in the response header."""

    async def dispatch(self, request: Request, call_next: Any) -> Any:
        request_id = str(uuid.uuid4())
        request.state.request_id = request_id
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        return response


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Attach standard HTTP security headers (transport, framing, MIME, cache)."""

    async def dispatch(self, request: Request, call_next: Any) -> Any:
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault(
            "Permissions-Policy", "geolocation=(), microphone=(), camera=()"
        )
        response.headers.setdefault("Cache-Control", "no-store")
        if request.url.scheme == "https":
            response.headers.setdefault(
                "Strict-Transport-Security", "max-age=31536000; includeSubDomains"
            )
        return response


def _get_request_id(request: Request) -> str:
    return getattr(request.state, "request_id", str(uuid.uuid4()))


def add_exception_handlers(app: FastAPI) -> None:
    """Register the global exception handler on ``app``."""

    @app.exception_handler(Exception)
    async def global_exception_handler(request: Request, exc: Exception) -> JSONResponse:
        # Never expose stack traces, secrets, prompts, or internal DB errors.
        request_id = _get_request_id(request)
        body = ErrorResponse(
            error_code="INTERNAL_ERROR",
            message="An unexpected error occurred. Please contact support if the issue persists.",
            request_id=request_id,
        )
        return JSONResponse(status_code=500, content=body.model_dump())

    @app.exception_handler(StarletteHTTPException)
    async def http_exception_handler(
        request: Request, exc: StarletteHTTPException
    ) -> JSONResponse:
        request_id = _get_request_id(request)
        body = ErrorResponse(
            error_code=_ERROR_CODES.get(exc.status_code, "HTTP_ERROR"),
            message=str(exc.detail),
            request_id=request_id,
        )
        return JSONResponse(
            status_code=exc.status_code,
            content=body.model_dump(),
            headers=getattr(exc, "headers", None),
        )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        request_id = _get_request_id(request)
        # Keep field/type/message only; never echo raw request input.
        details = [
            {"loc": error.get("loc"), "type": error.get("type"), "msg": error.get("msg")}
            for error in exc.errors()
        ]
        body = ErrorResponse(
            error_code="VALIDATION_ERROR",
            message="Request validation failed.",
            request_id=request_id,
            details=details,
        )
        return JSONResponse(status_code=422, content=body.model_dump())


def add_cors_middleware(app: FastAPI, allowed_origins: list[str]) -> None:
    """Add CORS middleware with the given origin list."""
    app.add_middleware(
        CORSMiddleware,
        allow_origins=allowed_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
