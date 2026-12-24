"""Compliance Shadow — FastAPI application entry point."""

from contextlib import asynccontextmanager
from typing import Any, AsyncGenerator

from fastapi import FastAPI

from app.config import get_settings
from app.core.errors import (
    RequestIdMiddleware,
    SecurityHeadersMiddleware,
    add_cors_middleware,
    add_exception_handlers,
)
from app.db.local_store import init_db


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, Any]:
    init_db()
    yield


def create_app() -> FastAPI:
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

    app.add_middleware(SecurityHeadersMiddleware)
    app.add_middleware(RequestIdMiddleware)
    add_cors_middleware(app, settings.allowed_origins_list)
    add_exception_handlers(app)

    @app.get("/", tags=["health"], summary="Root")
    def root() -> dict[str, str]:
        return {"status": "ok", "service": "compliance-shadow"}

    @app.get("/health", tags=["health"], summary="Health check")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    from app.api.router import api_router

    app.include_router(api_router)
    return app


app = create_app()

__all__ = ["app", "create_app"]
