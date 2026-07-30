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


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None]:
    """
    Application lifespan manager.

    Startup:  Initialize resources (database, cache, etc.)
    Shutdown: Release resources gracefully.
    """
    settings = get_settings()
    # ── Startup ──────────────────────────────────────────────
    print(f"🚀 {settings.app_name} v{settings.app_version} starting in {settings.app_env} mode")

    yield

    # ── Shutdown ─────────────────────────────────────────────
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

    # ── Security & Utility Middlewares ─────────────────────────
    # Note: Middlewares added via add_middleware wrap in reverse order (outermost first)
    app.add_middleware(RateLimitMiddleware, requests_per_minute=120)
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

    # ── Routers ──────────────────────────────────────────────
    app.include_router(api_router)

    return app
