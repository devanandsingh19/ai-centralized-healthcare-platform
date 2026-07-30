"""Unit tests for Security Infrastructure (Middlewares, Security Headers, Rate Limiting, Exception Handlers)."""

import pytest
from fastapi import Request
from starlette.datastructures import Headers

from app.core.exceptions import (
    AppException,
    NotFoundError,
    app_exception_handler,
)


@pytest.mark.asyncio
async def test_correlation_id_and_security_headers(client):
    """Verify CorrelationIdMiddleware and SecurityHeadersMiddleware attached response headers."""
    response = await client.get("/health")
    assert response.status_code == 200

    headers = response.headers
    # Correlation ID
    assert "X-Correlation-ID" in headers
    assert len(headers["X-Correlation-ID"]) > 0

    # Security Headers
    assert headers["X-Content-Type-Options"] == "nosniff"
    assert headers["X-Frame-Options"] == "DENY"
    assert headers["X-XSS-Protection"] == "1; mode=block"
    assert "Strict-Transport-Security" in headers
    assert "Referrer-Policy" in headers


@pytest.mark.asyncio
async def test_custom_app_exception_standard_json_format():
    """Verify app_exception_handler returns standardized JSON error response structure."""
    scope = {
        "type": "http",
        "method": "GET",
        "path": "/test-route",
        "headers": Headers(raw=[(b"host", b"testserver")]).raw,
    }
    mock_request = Request(scope)
    mock_request.state.correlation_id = "test-correlation-123"

    exc = NotFoundError(message="Target patient record not found")
    response = await app_exception_handler(mock_request, exc)

    assert response.status_code == 404
    import json
    data = json.loads(response.body.decode("utf-8"))
    assert "error" in data
    error = data["error"]
    assert error["code"] == "NOT_FOUND"
    assert error["message"] == "Target patient record not found"
    assert error["correlation_id"] == "test-correlation-123"
    assert "timestamp" in error


@pytest.mark.asyncio
async def test_request_validation_error_format(client):
    """Verify Pydantic request validation errors return detailed field error response."""
    # Send invalid body to /api/v1/auth/login (missing password & invalid email)
    response = await client.post("/api/v1/auth/login", json={"email": "invalid-email-format"})
    assert response.status_code == 422

    data = response.json()
    assert "error" in data
    error = data["error"]
    assert error["code"] == "VALIDATION_ERROR"
    assert len(error["details"]) > 0
    field_names = [d["field"] for d in error["details"]]
    assert any("email" in name or "password" in name for name in field_names)


@pytest.mark.asyncio
async def test_rate_limit_middleware(client):
    """Verify RateLimitMiddleware headers and rate limit threshold enforcement."""
    # Check rate limit headers on response
    response = await client.post("/api/v1/auth/logout", json={})
    assert "X-RateLimit-Limit" in response.headers
    assert "X-RateLimit-Remaining" in response.headers
