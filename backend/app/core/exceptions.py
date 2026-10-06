"""
Global Exception Handlers and Standardized Error Response Specifications.

Provides custom application exceptions and FastAPI exception handlers ensuring uniform JSON error format:
{
    "error": {
        "code": "ERR_NAME",
        "message": "Human readable message",
        "details": [...],
        "timestamp": "2026-07-30T12:00:00Z",
        "correlation_id": "uuid-str"
    }
}
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any, Optional

from fastapi import HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy.exc import SQLAlchemyError

logger = logging.getLogger("app.security.exceptions")


# ── Error Response Models ──────────────────────────────────────
class ErrorBody(BaseModel):
    """Inner error details payload."""

    code: str
    message: str
    details: Optional[list[Any]] = None
    timestamp: str
    correlation_id: Optional[str] = None


class ErrorResponse(BaseModel):
    """Standardized top-level JSON error container."""

    error: ErrorBody


# ── Custom Application Exceptions ──────────────────────────────
class AppException(Exception):
    """Base application exception."""

    def __init__(
        self,
        message: str,
        code: str = "INTERNAL_SERVER_ERROR",
        status_code: int = status.HTTP_500_INTERNAL_SERVER_ERROR,
        details: Optional[list[Any]] = None,
    ):
        self.message = message
        self.code = code
        self.status_code = status_code
        self.details = details or []
        super().__init__(message)


class NotFoundError(AppException):
    def __init__(self, message: str = "Resource not found", details: Optional[list[Any]] = None):
        super().__init__(
            message=message,
            code="NOT_FOUND",
            status_code=status.HTTP_404_NOT_FOUND,
            details=details,
        )


class UnauthorizedError(AppException):
    def __init__(
        self, message: str = "Authentication required", details: Optional[list[Any]] = None
    ):
        super().__init__(
            message=message,
            code="UNAUTHORIZED",
            status_code=status.HTTP_401_UNAUTHORIZED,
            details=details,
        )


class ForbiddenError(AppException):
    def __init__(self, message: str = "Access denied", details: Optional[list[Any]] = None):
        super().__init__(
            message=message,
            code="FORBIDDEN",
            status_code=status.HTTP_403_FORBIDDEN,
            details=details,
        )


class ValidationError(AppException):
    def __init__(
        self, message: str = "Request validation failed", details: Optional[list[Any]] = None
    ):
        super().__init__(
            message=message,
            code="VALIDATION_ERROR",
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            details=details,
        )


class ConflictError(AppException):
    def __init__(
        self, message: str = "Resource state conflict", details: Optional[list[Any]] = None
    ):
        super().__init__(
            message=message, code="CONFLICT", status_code=status.HTTP_409_CONFLICT, details=details
        )


class RateLimitError(AppException):
    def __init__(self, message: str = "Rate limit exceeded", details: Optional[list[Any]] = None):
        super().__init__(
            message=message,
            code="TOO_MANY_REQUESTS",
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            details=details,
        )


class BadRequestError(AppException):
    def __init__(self, message: str = "Bad request", details: Optional[list[Any]] = None):
        super().__init__(
            message=message,
            code="BAD_REQUEST",
            status_code=status.HTTP_400_BAD_REQUEST,
            details=details,
        )


class DatabaseError(AppException):
    def __init__(self, message: str = "Database operation failed", details: Optional[list[Any]] = None):
        super().__init__(
            message=message,
            code="DATABASE_ERROR",
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            details=details,
        )


class ServiceUnavailableError(AppException):
    def __init__(self, message: str = "Service temporarily unavailable", details: Optional[list[Any]] = None):
        super().__init__(
            message=message,
            code="SERVICE_UNAVAILABLE",
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            details=details,
        )


# ── Convenient Raise Helpers ──────────────────────────────────
def raise_not_found(resource: str, identifier: Any = None, message: Optional[str] = None) -> None:
    """Convenience helper to raise a formatted NotFoundError."""
    msg = message or (f"{resource} '{identifier}' not found" if identifier is not None else f"{resource} not found")
    raise NotFoundError(message=msg)


def raise_conflict(resource: str, reason: str) -> None:
    """Convenience helper to raise a formatted ConflictError."""
    raise ConflictError(message=f"Conflict on {resource}: {reason}")


def raise_bad_request(message: str, details: Optional[list[Any]] = None) -> None:
    """Convenience helper to raise a formatted BadRequestError."""
    raise BadRequestError(message=message, details=details)


def raise_forbidden(message: str = "Access denied") -> None:
    """Convenience helper to raise a formatted ForbiddenError."""
    raise ForbiddenError(message=message)


def raise_unauthorized(message: str = "Authentication required") -> None:
    """Convenience helper to raise a formatted UnauthorizedError."""
    raise UnauthorizedError(message=message)


def raise_validation_error(message: str, details: Optional[list[Any]] = None) -> None:
    """Convenience helper to raise a formatted ValidationError."""
    raise ValidationError(message=message, details=details)


# ── Helper to build ErrorResponse ──────────────────────────────
def create_error_response(
    code: str,
    message: str,
    status_code: int,
    request: Request,
    details: Optional[list[Any]] = None,
    headers: Optional[dict[str, str]] = None,
) -> JSONResponse:
    """Construct standardized JSONResponse with correlation ID and timestamp."""
    correlation_id = getattr(request.state, "correlation_id", None)
    timestamp = datetime.now(timezone.utc).isoformat()

    error_payload = {
        "error": {
            "code": code,
            "message": message,
            "details": details or [],
            "timestamp": timestamp,
            "correlation_id": correlation_id,
        }
    }
    return JSONResponse(status_code=status_code, content=error_payload, headers=headers)


# ── FastAPI Exception Handlers ─────────────────────────────────
async def app_exception_handler(request: Request, exc: AppException) -> JSONResponse:
    """Handle custom AppException instances."""
    return create_error_response(
        code=exc.code,
        message=exc.message,
        status_code=exc.status_code,
        request=request,
        details=exc.details,
    )


async def http_exception_handler(request: Request, exc: HTTPException) -> JSONResponse:
    """Handle FastAPI HTTPExceptions."""
    code_map = {
        400: "BAD_REQUEST",
        401: "UNAUTHORIZED",
        403: "FORBIDDEN",
        404: "NOT_FOUND",
        409: "CONFLICT",
        422: "UNPROCESSABLE_ENTITY",
        429: "TOO_MANY_REQUESTS",
        500: "INTERNAL_SERVER_ERROR",
    }
    code = code_map.get(exc.status_code, "HTTP_ERROR")
    headers = exc.headers if hasattr(exc, "headers") else None

    return create_error_response(
        code=code,
        message=str(exc.detail),
        status_code=exc.status_code,
        request=request,
        headers=headers,
    )


async def validation_exception_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    """Handle Pydantic RequestValidationErrors with field-level details."""
    details = []
    for err in exc.errors():
        location = " -> ".join([str(loc) for loc in err.get("loc", [])])
        details.append(
            {
                "field": location,
                "message": err.get("msg"),
                "type": err.get("type"),
            }
        )

    return create_error_response(
        code="VALIDATION_ERROR",
        message="Request payload validation failed",
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        request=request,
        details=details,
    )


async def sqlalchemy_exception_handler(request: Request, exc: SQLAlchemyError) -> JSONResponse:
    """Handle database query and ORM exceptions securely."""
    correlation_id = getattr(request.state, "correlation_id", "N/A")
    logger.error(f"[{correlation_id}] Database Exception: {exc}", exc_info=True)

    return create_error_response(
        code="DATABASE_ERROR",
        message="A database operation error occurred",
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        request=request,
    )


async def global_unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Handle all uncaught system exceptions."""
    correlation_id = getattr(request.state, "correlation_id", "N/A")
    logger.critical(f"[{correlation_id}] Uncaught System Exception: {exc}", exc_info=True)

    return create_error_response(
        code="INTERNAL_SERVER_ERROR",
        message="An unexpected internal server error occurred",
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        request=request,
    )
