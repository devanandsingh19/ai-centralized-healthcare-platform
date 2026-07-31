"""
Audit Logging Service.

Provides centralized function to record security-critical and domain events into `security.audit_logs`.
"""

from __future__ import annotations

import inspect
import logging
import uuid
from datetime import datetime, timezone
from typing import Any, Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.security import AuditLog

logger = logging.getLogger("app.services.audit")


async def log_audit_event(
    db: AsyncSession,
    action: str,
    resource_type: str,
    user_id: Optional[uuid.UUID] = None,
    resource_id: Optional[uuid.UUID] = None,
    module: str = "core",
    old_values: Optional[dict[str, Any]] = None,
    new_values: Optional[dict[str, Any]] = None,
    metadata: Optional[dict[str, Any]] = None,
    ip_address: Optional[str] = None,
    user_agent: Optional[str] = None,
    severity: str = "info",
) -> AuditLog:
    """
    Log an audit record to database and application log stream.

    Args:
        db: Active SQLAlchemy AsyncSession.
        action: Audit action name (e.g. 'user.create', 'role.assign', 'password.change').
        resource_type: Entity type name (e.g. 'user', 'organization', 'department').
        user_id: Optional acting User ID.
        resource_id: Optional target entity UUID.
        module: Platform subsystem module name (e.g. 'security', 'organization', 'auth').
        old_values: Optional snapshot dictionary before mutation.
        new_values: Optional snapshot dictionary after mutation.
        metadata: Optional contextual metadata.
        ip_address: Optional client IP address.
        user_agent: Optional client browser user-agent string.
        severity: Event severity level ('info', 'warning', 'critical').

    Returns:
        AuditLog: Instantiated ORM record.
    """
    audit_entry = AuditLog(
        id=uuid.uuid4(),
        user_id=user_id,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        module=module,
        ip_address=ip_address,
        user_agent=user_agent[:500] if user_agent else None,
        old_values=old_values,
        new_values=new_values,
        metadata_json=metadata,
        severity=severity,
        created_at=datetime.now(timezone.utc),
    )
    res = db.add(audit_entry)
    if inspect.isawaitable(res):
        await res

    logger.info(
        "AUDIT LOG [%s]: Action='%s', Resource='%s' (%s)",
        severity.upper(),
        action,
        resource_type,
        resource_id,
    )
    return audit_entry
