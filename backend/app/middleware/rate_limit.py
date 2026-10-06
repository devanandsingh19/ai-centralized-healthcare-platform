"""
Rate Limiting Middleware.

In-memory sliding window rate limiter tracking client requests per minute per IP address.
Enforces X-RateLimit headers and returns HTTP 429 Too Many Requests when limits are exceeded.
"""

from __future__ import annotations

import time
from collections import defaultdict
from collections.abc import Callable
from typing import Optional

from fastapi import Request, Response, status
from starlette.middleware.base import BaseHTTPMiddleware

from app.core.exceptions import create_error_response


class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    Tiered sliding-window rate limiting middleware with brute-force protection.

    Enforces distinct thresholds:
    - Auth Tier (e.g. login, forgot-password): 15 req/min (anti-credential stuffing)
    - Sensitive PHI & Search Tier: 60 req/min
    - Default Tier: 120 req/min (customizable)

    Args:
        requests_per_minute: Default limit per 60-second window (default: 120).
        exempt_paths: List of path prefixes exempt from rate limits (e.g. /health, /docs).
        route_limits: Custom route-specific limits mapping path prefixes to limit numbers.
    """

    DEFAULT_ROUTE_TIERS: dict[str, int] = {
        "/api/v1/auth/login": 15,
        "/api/v1/auth/forgot-password": 10,
        "/api/v1/auth/reset-password": 10,
        "/api/v1/auth/resend-verification": 10,
        "/api/v1/auth/refresh": 30,
        "/api/v1/auth/change-password": 10,
        "/api/v1/patients/search": 60,
        "/api/v1/document-pipeline/process": 20,
        "/api/v1/audit": 30,
    }

    def __init__(
        self,
        app: Callable,
        requests_per_minute: int = 120,
        exempt_paths: tuple[str, ...] = ("/health", "/docs", "/openapi.json", "/redoc"),
        route_limits: Optional[dict[str, int]] = None,
    ):
        super().__init__(app)
        self.requests_per_minute = requests_per_minute
        self.window_seconds = 60
        self.exempt_paths = exempt_paths
        self.route_limits = {**self.DEFAULT_ROUTE_TIERS, **(route_limits or {})}
        self.client_records: dict[str, list[float]] = defaultdict(list)
        self._last_cleanup = time.time()

    def _get_client_ip(self, request: Request) -> str:
        """Extract client IP, handling proxies (X-Forwarded-For, X-Real-IP) securely."""
        forwarded = request.headers.get("x-forwarded-for")
        if forwarded:
            client_ip = forwarded.split(",")[0].strip()
            if client_ip:
                return client_ip
        real_ip = request.headers.get("x-real-ip")
        if real_ip:
            return real_ip.strip()
        return request.client.host if request.client else "127.0.0.1"

    def _get_limit_for_path(self, path: str) -> tuple[str, int]:
        """Determine rate limit tier and limit value for requested URL path."""
        for route_prefix, limit in self.route_limits.items():
            if path.startswith(route_prefix):
                return route_prefix, limit
        return "default", self.requests_per_minute

    def _cleanup_stale_records(self, now: float) -> None:
        """Periodic garbage collection of expired client IP records to prevent memory growth."""
        if now - self._last_cleanup > 300:  # Every 5 minutes
            cutoff = now - self.window_seconds
            stale_keys = [k for k, ts in self.client_records.items() if not ts or ts[-1] < cutoff]
            for k in stale_keys:
                self.client_records.pop(k, None)
            self._last_cleanup = now

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        path = request.url.path
        if any(path.startswith(prefix) for prefix in self.exempt_paths):
            return await call_next(request)

        client_ip = self._get_client_ip(request)
        tier_key, effective_limit = self._get_limit_for_path(path)
        record_key = f"{client_ip}:{tier_key}"

        now = time.time()
        window_start = now - self.window_seconds

        # Clean timestamps older than window_start for this record key
        timestamps = [ts for ts in self.client_records[record_key] if ts > window_start]
        self.client_records[record_key] = timestamps

        if len(timestamps) >= effective_limit:
            reset_time = (
                int(self.window_seconds - (now - timestamps[0]))
                if timestamps
                else self.window_seconds
            )
            headers = {
                "X-RateLimit-Limit": str(effective_limit),
                "X-RateLimit-Remaining": "0",
                "X-RateLimit-Reset": str(reset_time),
                "Retry-After": str(reset_time),
            }
            tier_desc = f" ({tier_key})" if tier_key != "default" else ""
            return create_error_response(
                code="TOO_MANY_REQUESTS",
                message=f"Rate limit exceeded{tier_desc}. Maximum {effective_limit} requests per minute.",
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                request=request,
                headers=headers,
            )

        self.client_records[record_key].append(now)
        remaining = effective_limit - len(self.client_records[record_key])

        response: Response = await call_next(request)
        response.headers["X-RateLimit-Limit"] = str(effective_limit)
        response.headers["X-RateLimit-Remaining"] = str(max(0, remaining))
        response.headers["X-RateLimit-Reset"] = str(self.window_seconds)

        self._cleanup_stale_records(now)

        return response

