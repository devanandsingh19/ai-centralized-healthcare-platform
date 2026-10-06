"""
Audit Log Pydantic Schemas for Security & HIPAA Compliance Auditing.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field


class AuditLogRead(BaseModel):
    """Schema representing an immutable security/domain audit trail event."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: Optional[uuid.UUID] = None
    action: str
    resource_type: str
    resource_id: Optional[uuid.UUID] = None
    module: str
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None
    old_values: Optional[dict[str, Any]] = None
    new_values: Optional[dict[str, Any]] = None
    metadata_json: Optional[dict[str, Any]] = None
    severity: str
    created_at: datetime


class AuditLogPaginatedResponse(BaseModel):
    """Paginated list of audit events."""

    items: list[AuditLogRead]
    total: int
    page: int
    limit: int
    total_pages: int
