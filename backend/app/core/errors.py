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
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from app.schemas.common import ErrorResponse


class RequestIdMiddleware(BaseHTTPMiddleware):
    """Generates a UUID request_id per request; exposes it in the response header."""

    async def dispatch(self, request: Request, call_next: Any) -> Any:
        request_id = str(uuid.uuid4())
        request.state.request_id = request_id
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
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

    @app.exception_handler(404)
    async def not_found_handler(request: Request, exc: Any) -> JSONResponse:
        request_id = _get_request_id(request)
        body = ErrorResponse(
            error_code="NOT_FOUND",
            message="The requested resource was not found.",
            request_id=request_id,
        )
        return JSONResponse(status_code=404, content=body.model_dump())


def add_cors_middleware(app: FastAPI, allowed_origins: list[str]) -> None:
    """Add CORS middleware with the given origin list."""
    app.add_middleware(
        CORSMiddleware,
        allow_origins=allowed_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
