"""
Console/Mock Email Provider Implementation.

Logs outgoing transactional emails to system logger/stdout without external dependencies.
Ideal for development, automated testing, and standalone local environments.
"""

from __future__ import annotations

import logging
from typing import Optional

from app.services.email.base import BaseEmailProvider

logger = logging.getLogger("app.services.email.console")


class ConsoleEmailProvider(BaseEmailProvider):
    """Console / Logger Email Provider for local development & testing."""

    async def send_email(
        self,
        to_email: str,
        subject: str,
        body: str,
        html_body: Optional[str] = None,
    ) -> bool:
        """Log transactional email dispatch to system console."""
        logger.info(
            "\n%s\n--- [OUTGOING TRANSACTIONAL EMAIL] ---\nTo: %s\nSubject: %s\nBody:\n%s\n%s",
            "=" * 60,
            to_email,
            subject,
            body,
            "=" * 60,
        )
        return True
