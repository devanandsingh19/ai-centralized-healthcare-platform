"""Unit tests for Audit Logging service and domain endpoint integration."""

import uuid
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.models.security import AuditLog
from app.services.audit import log_audit_event


@pytest.mark.asyncio
async def test_log_audit_event_helper():
    """Verify log_audit_event constructs AuditLog instance with required attributes."""
    mock_db = AsyncMock()
    mock_db.add = MagicMock()

    user_id = uuid.uuid4()
    resource_id = uuid.uuid4()

    audit_entry = await log_audit_event(
        db=mock_db,
        action="user.create",
        resource_type="user",
        user_id=user_id,
        resource_id=resource_id,
        module="security",
        new_values={"email": "audit.test@healthcare.org"},
    )

    assert isinstance(audit_entry, AuditLog)
    assert audit_entry.action == "user.create"
    assert audit_entry.resource_type == "user"
    assert audit_entry.user_id == user_id
    assert audit_entry.resource_id == resource_id
    assert audit_entry.new_values == {"email": "audit.test@healthcare.org"}
    assert mock_db.add.called
