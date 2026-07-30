"""
Rate Limiting Middleware.

In-memory sliding window rate limiter tracking client requests per minute per IP address.
Enforces X-RateLimit headers and returns HTTP 429 Too Many Requests when limits are exceeded.
"""

from __future__ import annotations

import time
from collections import defaultdict
from collections.abc import Callable

from fastapi import Request, Response, status
from starlette.middleware.base import BaseHTTPMiddleware

from app.core.exceptions import create_error_response


class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    In-memory rate limiting middleware.

    Args:
        requests_per_minute: Maximum allowed requests per 60-second window (default: 120).
        exempt_paths: List of path prefixes exempt from rate limits (e.g. /health, /docs).
    """

    def __init__(
        self,
        app: Callable,
        requests_per_minute: int = 120,
        exempt_paths: tuple[str, ...] = ("/health", "/docs", "/openapi.json", "/redoc"),
    ):
        super().__init__(app)
        self.requests_per_minute = requests_per_minute
        self.window_seconds = 60
        self.exempt_paths = exempt_paths
        self.client_records: dict[str, list[float]] = defaultdict(list)

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        path = request.url.path
        if any(path.startswith(prefix) for prefix in self.exempt_paths):
            return await call_next(request)

        client_ip = request.client.host if request.client else "127.0.0.1"
        now = time.time()
        window_start = now - self.window_seconds

        # Clean timestamps older than window_start
        timestamps = [ts for ts in self.client_records[client_ip] if ts > window_start]
        self.client_records[client_ip] = timestamps

        if len(timestamps) >= self.requests_per_minute:
            reset_time = (
                int(self.window_seconds - (now - timestamps[0]))
                if timestamps
                else self.window_seconds
            )
            headers = {
                "X-RateLimit-Limit": str(self.requests_per_minute),
                "X-RateLimit-Remaining": "0",
                "X-RateLimit-Reset": str(reset_time),
                "Retry-After": str(reset_time),
            }
            return create_error_response(
                code="TOO_MANY_REQUESTS",
                message=f"Rate limit exceeded. Maximum {self.requests_per_minute} requests per minute.",
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                request=request,
                headers=headers,
            )

        self.client_records[client_ip].append(now)
        remaining = self.requests_per_minute - len(self.client_records[client_ip])

        response: Response = await call_next(request)
        response.headers["X-RateLimit-Limit"] = str(self.requests_per_minute)
        response.headers["X-RateLimit-Remaining"] = str(max(0, remaining))
        response.headers["X-RateLimit-Reset"] = str(self.window_seconds)

        return response
