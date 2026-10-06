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
    resource_type: Optional[str] = None,
    user_id: Optional[uuid.UUID | str] = None,
    resource_id: Optional[uuid.UUID | str] = None,
    module: str = "core",
    old_values: Optional[dict[str, Any]] = None,
    new_values: Optional[dict[str, Any]] = None,
    metadata: Optional[dict[str, Any]] = None,
    ip_address: Optional[str] = None,
    user_agent: Optional[str] = None,
    severity: str = "info",
    *,
    resource: Optional[str] = None,
    details: Optional[dict[str, Any]] = None,
    **kwargs: Any,
) -> AuditLog:
    """
    Log an audit record to database and application log stream.

    Args:
        db: Active SQLAlchemy AsyncSession.
        action: Audit action name (e.g. 'user.create', 'role.assign', 'password.change').
        resource_type: Entity type name (e.g. 'user', 'organization', 'department'). Also accepts 'resource' alias.
        user_id: Optional acting User ID (UUID or UUID string).
        resource_id: Optional target entity UUID (UUID or UUID string).
        module: Platform subsystem module name (e.g. 'security', 'organization', 'auth').
        old_values: Optional snapshot dictionary before mutation.
        new_values: Optional snapshot dictionary after mutation.
        metadata: Optional contextual metadata. Also accepts 'details' alias.
        ip_address: Optional client IP address.
        user_agent: Optional client browser user-agent string.
        severity: Event severity level ('info', 'warning', 'critical').
        resource: Alias keyword argument for resource_type.
        details: Alias keyword argument for metadata.

    Returns:
        AuditLog: Instantiated ORM record.
    """
    effective_resource_type = resource_type or resource or kwargs.get("resource") or ""
    effective_metadata = metadata or details or kwargs.get("details")

    parsed_user_id = user_id
    if isinstance(user_id, str):
        try:
            parsed_user_id = uuid.UUID(user_id)
        except ValueError:
            parsed_user_id = None

    parsed_resource_id = resource_id
    if isinstance(resource_id, str):
        try:
            parsed_resource_id = uuid.UUID(resource_id)
        except ValueError:
            parsed_resource_id = None

    audit_entry = AuditLog(
        id=uuid.uuid4(),
        user_id=parsed_user_id,
        action=action,
        resource_type=effective_resource_type,
        resource_id=parsed_resource_id,
        module=module,
        ip_address=ip_address,
        user_agent=user_agent[:500] if user_agent else None,
        old_values=old_values,
        new_values=new_values,
        metadata_json=effective_metadata,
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
        effective_resource_type,
        parsed_resource_id,
    )
    return audit_entry


async def log_patient_access_audit(
    db: AsyncSession,
    user_id: Optional[uuid.UUID | str],
    patient_id: uuid.UUID | str,
    action: str = "patient.read",
    request: Any = None,
    module: str = "core",
    details: Optional[dict[str, Any]] = None,
    severity: str = "info",
) -> AuditLog:
    """
    HIPAA Compliance Audit Trail: Log access to sensitive patient data (PHI).

    Records who accessed what patient record, when, from what IP/client, and for what purpose.
    """
    ip_address = None
    user_agent = None
    meta: dict[str, Any] = details.copy() if details else {}

    if request is not None:
        try:
            if hasattr(request, "client") and request.client:
                ip_address = request.client.host
            if hasattr(request, "headers"):
                user_agent = request.headers.get("user-agent")
            if hasattr(request, "state") and hasattr(request.state, "correlation_id"):
                meta["correlation_id"] = request.state.correlation_id
        except Exception:
            pass

    return await log_audit_event(
        db=db,
        action=action,
        resource_type="patient",
        user_id=user_id,
        resource_id=patient_id,
        module=module,
        ip_address=ip_address,
        user_agent=user_agent,
        severity=severity,
        metadata=meta if meta else None,
    )

