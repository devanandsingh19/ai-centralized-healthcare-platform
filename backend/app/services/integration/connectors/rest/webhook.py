"""
Webhook Receiver and Signature Validator for hospital REST push webhooks.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import logging
from datetime import datetime, timezone
from typing import Any, Optional

from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


class WebhookEvent(BaseModel):
    """Normalized internal webhook event payload."""

    event_id: str = Field(..., description="Unique event identifier or UUID")
    event_type: str = Field(..., description="Hospital webhook event topic/type (e.g. patient.updated)")
    hospital_id: Optional[str] = Field(None, description="Origin hospital ID")
    payload: dict[str, Any] = Field(default_factory=dict, description="Raw event payload content")
    received_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class WebhookReceiver:
    """
    Handles incoming webhook verification, signature checks, and event parsing.
    """

    def __init__(self, secret: Optional[str] = None) -> None:
        self.secret = secret

    def verify_signature(
        self,
        raw_body: bytes,
        signature: str,
        header_name: str = "X-Webhook-Signature",
    ) -> bool:
        """
        Verify HMAC SHA256 signature of raw request body.

        :param raw_body: Raw binary payload body.
        :param signature: Signature value received in HTTP header.
        :param header_name: Header name used for signing.
        :return: True if valid signature, False otherwise.
        """
        if not self.secret:
            logger.warning("No webhook secret configured; skipping signature verification")
            return True

        if not signature:
            logger.error("Missing webhook signature header '%s'", header_name)
            return False

        # Clean prefix if format is sha256=xxx
        expected_sig = signature.split("=")[-1].strip()

        computed_hmac = hmac.new(
            self.secret.encode("utf-8"),
            raw_body,
            hashlib.sha256,
        ).hexdigest()

        is_valid = hmac.compare_digest(computed_hmac.lower(), expected_sig.lower())
        if not is_valid:
            logger.warning("Invalid webhook signature received for header '%s'", header_name)
        return is_valid

    def parse_event(
        self,
        raw_body: bytes,
        event_type_header: Optional[str] = None,
    ) -> WebhookEvent:
        """
        Parse raw JSON payload body into normalized WebhookEvent.

        :param raw_body: Raw binary request body bytes.
        :param event_type_header: Optional header value providing event type name.
        :return: WebhookEvent object.
        """
        data = json.loads(raw_body.decode("utf-8"))
        if not isinstance(data, dict):
            data = {"data": data}

        event_id = data.get("event_id") or data.get("id") or f"evt_{datetime.now(timezone.utc).timestamp()}"
        event_type = (
            event_type_header
            or data.get("event_type")
            or data.get("event")
            or data.get("topic")
            or "unknown.event"
        )

        return WebhookEvent(
            event_id=str(event_id),
            event_type=str(event_type),
            payload=data,
        )
