"""Compliance Shadow — FastAPI application entry point.

Lifespan:
  - Calls ``init_db()`` on startup to create tables and seed sample data.

Middleware / error handling registered here:
  - :class:`~app.core.errors.RequestIdMiddleware` (UUID per request)
  - CORS (from ``ALLOWED_ORIGINS`` setting)
  - Global exception handler → :class:`~app.schemas.common.ErrorResponse`

Routes:
  - ``GET /`` and ``GET /health`` return ``{"status": "ok"}``.
  - ``/api/v1`` router placeholder (populated by FEAT-007).
  - ``/docs`` (Swagger) and ``/openapi.json`` auto-served by FastAPI.
"""

from contextlib import asynccontextmanager
from typing import Any, AsyncGenerator

from fastapi import FastAPI

from app.config import get_settings
from app.core.errors import RequestIdMiddleware, add_cors_middleware, add_exception_handlers
from app.db.local_store import init_db


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, Any]:
    init_db()
    yield


settings = get_settings()

app = FastAPI(
    title="Compliance Shadow",
    version="0.1.0",
    description=(
        "AI-Powered Regulatory and Source-Code Compliance Intelligence. "
        "Every finding includes evidence, rule version, and confidence."
    ),
    lifespan=lifespan,
)

# --- Middleware (order matters: add before routes) --------------------------
app.add_middleware(RequestIdMiddleware)
add_cors_middleware(app, settings.allowed_origins_list)
add_exception_handlers(app)

# --- Health / root ----------------------------------------------------------


@app.get("/", tags=["health"], summary="Root")
def root() -> dict[str, str]:
    return {"status": "ok", "service": "compliance-shadow"}


@app.get("/health", tags=["health"], summary="Health check")
def health() -> dict[str, str]:
    return {"status": "ok"}


# --- API v1 router (placeholder; filled by FEAT-007) -----------------------
from fastapi import APIRouter

v1_router = APIRouter(prefix="/api/v1")


@v1_router.get("/status", tags=["v1"])
def v1_status() -> dict[str, str]:
    return {"version": "v1", "status": "ok"}


app.include_router(v1_router)
