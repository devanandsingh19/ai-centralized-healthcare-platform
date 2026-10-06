"""
Audit Log Management & Healthcare Disclosure Tracking Endpoints.

Provides:
- GET /api/v1/audit/logs              (Administrative query over immutable audit logs)
- GET /api/v1/audit/patient/{id}      (HIPAA Accounting of Disclosures: who accessed patient data and when)
"""

from __future__ import annotations

import math
import uuid
from datetime import datetime
from typing import Annotated, Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.security import AuditLog, User
from app.schemas.security.audit import AuditLogPaginatedResponse, AuditLogRead
from app.security import (
    RequireAdminRole,
    RequireAnyRole,
    RequirePermission,
    get_current_active_user,
)

router = APIRouter(prefix="/audit", tags=["Audit & Healthcare Privacy Compliance"])


@router.get(
    "/logs",
    response_model=AuditLogPaginatedResponse,
    status_code=status.HTTP_200_OK,
    summary="List Security & Domain Audit Logs",
    description="Retrieve system audit trail records with granular filtering. Restricted to Platform Administrators.",
)
async def list_audit_logs(
    db: Annotated[AsyncSession, Depends(get_db)],
    _admin: Annotated[User, Depends(RequireAdminRole())],
    user_id: Annotated[Optional[uuid.UUID], Query(description="Filter by acting User ID")] = None,
    resource_type: Annotated[Optional[str], Query(description="Filter by resource type (e.g. 'patient', 'user')")] = None,
    resource_id: Annotated[Optional[uuid.UUID], Query(description="Filter by target resource UUID")] = None,
    action: Annotated[Optional[str], Query(description="Filter by action name")] = None,
    severity: Annotated[Optional[str], Query(description="Filter by severity level")] = None,
    start_date: Annotated[Optional[datetime], Query(description="Filter logs from timestamp")] = None,
    end_date: Annotated[Optional[datetime], Query(description="Filter logs up to timestamp")] = None,
    page: Annotated[int, Query(ge=1, description="Page index")] = 1,
    limit: Annotated[int, Query(ge=1, le=100, description="Items per page")] = 20,
) -> AuditLogPaginatedResponse:
    """Query audit log history with administrative privileges."""
    stmt = select(AuditLog)

    if user_id:
        stmt = stmt.where(AuditLog.user_id == user_id)
    if resource_type:
        stmt = stmt.where(AuditLog.resource_type == resource_type)
    if resource_id:
        stmt = stmt.where(AuditLog.resource_id == resource_id)
    if action:
        stmt = stmt.where(AuditLog.action == action)
    if severity:
        stmt = stmt.where(AuditLog.severity == severity)
    if start_date:
        stmt = stmt.where(AuditLog.created_at >= start_date)
    if end_date:
        stmt = stmt.where(AuditLog.created_at <= end_date)

    # Count total
    count_stmt = select(func.count()).select_from(stmt.subquery())
    total_res = await db.execute(count_stmt)
    total = total_res.scalar() or 0

    # Sort & Paginate
    stmt = stmt.order_by(AuditLog.created_at.desc())
    offset = (page - 1) * limit
    stmt = stmt.offset(offset).limit(limit)

    res = await db.execute(stmt)
    logs = res.scalars().all()
    total_pages = math.ceil(total / limit) if total > 0 else 0

    return AuditLogPaginatedResponse(
        items=[AuditLogRead.model_validate(log) for log in logs],
        total=total,
        page=page,
        limit=limit,
        total_pages=total_pages,
    )


@router.get(
    "/patient/{patient_id}",
    response_model=AuditLogPaginatedResponse,
    status_code=status.HTTP_200_OK,
    summary="Patient PHI Access History (Accounting of Disclosures)",
    description="HIPAA Compliance: Track every clinical and administrative access to a specific patient's PHI.",
)
async def get_patient_access_history(
    patient_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    _auth: Annotated[User, Depends(RequireAnyRole(["super_admin", "hospital_admin", "doctor"]))],
    page: Annotated[int, Query(ge=1, description="Page index")] = 1,
    limit: Annotated[int, Query(ge=1, le=100, description="Items per page")] = 20,
) -> AuditLogPaginatedResponse:
    """Retrieve audit history of all access to a specific patient record."""
    stmt = select(AuditLog).where(
        AuditLog.resource_type == "patient",
        AuditLog.resource_id == patient_id,
    )

    count_stmt = select(func.count()).select_from(stmt.subquery())
    total_res = await db.execute(count_stmt)
    total = total_res.scalar() or 0

    stmt = stmt.order_by(AuditLog.created_at.desc())
    offset = (page - 1) * limit
    stmt = stmt.offset(offset).limit(limit)

    res = await db.execute(stmt)
    logs = res.scalars().all()
    total_pages = math.ceil(total / limit) if total > 0 else 0

    return AuditLogPaginatedResponse(
        items=[AuditLogRead.model_validate(log) for log in logs],
        total=total,
        page=page,
        limit=limit,
        total_pages=total_pages,
    )
