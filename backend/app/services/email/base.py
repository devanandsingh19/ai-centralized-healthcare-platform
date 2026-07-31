"""
Abstract Base Email Provider Interface.

Defines standard asynchronous contract for dispatching transactional emails.
Enables pluggable email integrations (SMTP, SendGrid, AWS SES, Console/Mock).
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Optional


class BaseEmailProvider(ABC):
    """Abstract Base Class for Email Delivery Providers."""

    @abstractmethod
    async def send_email(
        self,
        to_email: str,
        subject: str,
        body: str,
        html_body: Optional[str] = None,
    ) -> bool:
        """
        Send an email asynchronously.

        Args:
            to_email: Recipient email address.
            subject: Email subject line.
            body: Plain text message content.
            html_body: Optional HTML formatted body.

        Returns:
            bool: True if email was queued or delivered successfully, False otherwise.
        """
        pass
