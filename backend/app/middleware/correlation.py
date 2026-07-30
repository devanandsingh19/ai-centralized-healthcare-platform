"""
Correlation ID Middleware.

Extracts incoming X-Correlation-ID or X-Request-ID header, or generates a new UUID v4.
Attaches correlation_id to request.state and sets outgoing X-Correlation-ID response header.
"""

from __future__ import annotations

import uuid
from collections.abc import Callable

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware


class CorrelationIdMiddleware(BaseHTTPMiddleware):
    """Middleware attaching unique correlation ID to every HTTP request and response."""

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        header_correlation_id = request.headers.get("X-Correlation-ID") or request.headers.get(
            "X-Request-ID"
        )
        correlation_id = header_correlation_id if header_correlation_id else str(uuid.uuid4())

        request.state.correlation_id = correlation_id
        response: Response = await call_next(request)
        response.headers["X-Correlation-ID"] = correlation_id

        return response
