"""
Request Logging Middleware.

Logs HTTP method, request path, client IP, processing time (ms), status code, and correlation ID.
"""

from __future__ import annotations

import logging
import time
from collections.abc import Callable

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

logger = logging.getLogger("app.middleware.request")


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """Middleware logging HTTP request metadata and execution latency."""

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        start_time = time.perf_counter()
        correlation_id = getattr(request.state, "correlation_id", "N/A")
        client_ip = request.client.host if request.client else "unknown"

        response: Response = await call_next(request)
        process_time_ms = (time.perf_counter() - start_time) * 1000

        response.headers["X-Process-Time-Ms"] = f"{process_time_ms:.2f}"

        logger.info(
            f"[{correlation_id}] {request.method} {request.url.path} "
            f"-> Status: {response.status_code} ({process_time_ms:.2f}ms) [IP: {client_ip}]"
        )

        return response
