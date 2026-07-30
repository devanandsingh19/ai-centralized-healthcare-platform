"""
FastAPI application factory.

Creates and configures the FastAPI application instance with middleware,
routers, exception handlers, and lifecycle events.
"""

from contextlib import asynccontextmanager
from collections.abc import AsyncGenerator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import api_router
from app.config import get_settings


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None]:
    """
    Application lifespan manager.

    Startup:  Initialize resources (database, cache, etc.)
    Shutdown: Release resources gracefully.
    """
    settings = get_settings()
    # ── Startup ──────────────────────────────────────────────
    # Future: initialize database pool, redis connection, etc.
    print(f"🚀 {settings.app_name} v{settings.app_version} starting in {settings.app_env} mode")

    yield

    # ── Shutdown ─────────────────────────────────────────────
    # Future: close database pool, redis connection, etc.
    print(f"⏹️  {settings.app_name} shutting down")


def create_application() -> FastAPI:
    """Build and return the configured FastAPI application."""
    settings = get_settings()

    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description=settings.app_description,
        docs_url="/docs" if settings.is_development else None,
        redoc_url="/redoc" if settings.is_development else None,
        openapi_url="/openapi.json" if settings.is_development else None,
        lifespan=lifespan,
    )

    # ── CORS ─────────────────────────────────────────────────
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=settings.cors_allow_credentials,
        allow_methods=settings.cors_allow_methods,
        allow_headers=settings.cors_allow_headers,
    )

    # ── Routers ──────────────────────────────────────────────
    app.include_router(api_router)

    return app
