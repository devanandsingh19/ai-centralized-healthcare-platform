"""
FastAPI application factory.

Creates and configures the FastAPI application instance with middleware,
routers, exception handlers, and lifecycle events.
"""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.exc import SQLAlchemyError

from app.api.router import api_router
from app.config import get_settings
from app.core.exceptions import (
    AppException,
    app_exception_handler,
    global_unhandled_exception_handler,
    http_exception_handler,
    sqlalchemy_exception_handler,
    validation_exception_handler,
)
from app.middleware import (
    CorrelationIdMiddleware,
    RateLimitMiddleware,
    RequestLoggingMiddleware,
    SecurityHeadersMiddleware,
)


import logging
from app.core.cache import get_cache_service

logger = logging.getLogger("app.core.application")


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None]:
    """
    Application lifespan manager.

    Startup:  Initialize resources (database, cache, etc.)
    Shutdown: Release resources gracefully.
    """
    settings = get_settings()
    # ── Startup ──────────────────────────────────────────────
    logger.info("🚀 %s v%s starting in %s mode", settings.app_name, settings.app_version, settings.app_env)
    cache = get_cache_service()
    try:
        await cache.initialize()
    except Exception as exc:
        logger.warning("Cache service initialization warning: %s", exc)

    try:
        import app.models  # Ensure all model tables are registered in metadata
        from app.database import Base, engine
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        logger.info("Database tables verified/initialized successfully")
    except Exception as exc:
        logger.warning("Database schema initialization warning: %s", exc)

    yield

    # ── Shutdown ─────────────────────────────────────────────
    logger.info("⏹️  %s shutting down", settings.app_name)
    try:
        await cache.close()
    except Exception as exc:
        logger.warning("Cache service shutdown warning: %s", exc)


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

    # ── Security & Utility Middlewares ─────────────────────────
    # Note: Middlewares added via add_middleware wrap in reverse order (outermost first)
    app.add_middleware(RateLimitMiddleware, requests_per_minute=600)
    app.add_middleware(SecurityHeadersMiddleware)
    app.add_middleware(RequestLoggingMiddleware)
    app.add_middleware(CorrelationIdMiddleware)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=settings.cors_allow_credentials,
        allow_methods=settings.cors_allow_methods,
        allow_headers=settings.cors_allow_headers,
    )

    # ── Exception Handlers ─────────────────────────────────────
    app.add_exception_handler(AppException, app_exception_handler)
    app.add_exception_handler(HTTPException, http_exception_handler)
    app.add_exception_handler(RequestValidationError, validation_exception_handler)
    app.add_exception_handler(SQLAlchemyError, sqlalchemy_exception_handler)
    app.add_exception_handler(Exception, global_unhandled_exception_handler)

    # ── Static Files (Medical Imaging & Documents) ────────────
    from pathlib import Path
    from fastapi.staticfiles import StaticFiles
    static_img_dir = Path(__file__).resolve().parents[3] / "data" / "imaging" / "test_images"
    if static_img_dir.exists():
        app.mount("/static/imaging", StaticFiles(directory=str(static_img_dir)), name="imaging_static")

    # ── Routers ──────────────────────────────────────────────
    app.include_router(api_router)

    return app

