"""
Security HTTP Headers Middleware.

Injects enterprise security headers (HSTS, CSP, X-Frame-Options, etc.) to harden platform HTTP responses.
"""

from __future__ import annotations

from collections.abc import Callable

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Middleware applying enterprise security HTTP headers."""

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        response: Response = await call_next(request)

        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "geolocation=(), camera=(), microphone=()"

        path = request.url.path
        if path in ("/docs", "/redoc", "/openapi.json"):
            # Allow Swagger UI and ReDoc to load CDN stylesheets/scripts and execute inline initialization
            response.headers["Content-Security-Policy"] = (
                "default-src 'self' https://cdn.jsdelivr.net; "
                "script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
                "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
                "img-src 'self' data: https://fastapi.tiangolo.com https://cdn.jsdelivr.net; "
                "frame-ancestors 'none'"
            )
        else:
            response.headers["Content-Security-Policy"] = "default-src 'self'; frame-ancestors 'none'"

        # HIPAA Privacy Standard: Prevent intermediate caching of sensitive PHI and auth tokens
        path = request.url.path
        phi_prefixes = (
            "/api/v1/patients",
            "/api/v1/auth",
            "/api/v1/medical-records",
            "/api/v1/prescriptions",
            "/api/v1/audit",
            "/api/v1/laboratory",
            "/api/v1/pharmacy",
            "/api/v1/diagnoses",
            "/api/v1/observations",
            "/api/v1/vital-signs",
            "/api/v1/encounters",
            "/api/v1/allergies",
            "/api/v1/immunizations",
            "/api/v1/clinical-validation",
            "/api/v1/document-pipeline",
            "/api/v1/imaging",
        )
        if any(path.startswith(prefix) for prefix in phi_prefixes):
            response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, private"
            response.headers["Pragma"] = "no-cache"

        return response
