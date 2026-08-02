"""
Appointment Management REST API Endpoints.

Provides endpoints for:
- Appointment CRUD (Book, List, Read, Update/Reschedule/Cancel, Soft Delete)
"""

from __future__ import annotations

import logging
import math
import uuid
from datetime import datetime, timezone
from typing import Annotated, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.core.appointment import Appointment
from app.models.security.user import User
from app.schemas.core.appointment import (
    AppointmentCreate,
    AppointmentPaginatedResponse,
    AppointmentRead,
    AppointmentUpdate,
)
from app.security import RequirePermission, get_current_active_user
from app.services.audit import log_audit_event

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/appointments", tags=["Appointment Management"])


@router.post(
    "/",
    response_model=AppointmentRead,
    status_code=status.HTTP_201_CREATED,
    summary="Book Appointment",
    description="Book a new patient appointment with doctor and facility.",
)
async def create_appointment(
    appointment_in: AppointmentCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("encounter", "create"))],
) -> Appointment:
    """Book a new appointment."""
    user_id = current_user.id
    appointment = Appointment(
        patient_id=appointment_in.patient_id,
        doctor_id=appointment_in.doctor_id,
        hospital_id=appointment_in.hospital_id,
        department_id=appointment_in.department_id,
        encounter_id=appointment_in.encounter_id,
        appointment_type_id=appointment_in.appointment_type_id,
        appointment_type=appointment_in.appointment_type,
        status=appointment_in.status,
        scheduled_start=appointment_in.scheduled_start,
        scheduled_end=appointment_in.scheduled_end,
        actual_start=appointment_in.actual_start,
        actual_end=appointment_in.actual_end,
        reason=appointment_in.reason,
        notes=appointment_in.notes,
        cancellation_reason=appointment_in.cancellation_reason,
        cancelled_at=appointment_in.cancelled_at,
        cancelled_by=appointment_in.cancelled_by,
        rescheduled_from_id=appointment_in.rescheduled_from_id,
        reschedule_reason=appointment_in.reschedule_reason,
        created_by=user_id,
        updated_by=user_id,
    )
    db.add(appointment)
    await db.commit()
    await db.refresh(appointment)

    await log_audit_event(
        db,
        user_id=user_id,
        action="create",
        resource="appointment",
        resource_id=str(appointment.id),
        details={"patient_id": str(appointment.patient_id), "status": appointment.status},
    )
    return appointment


@router.get(
    "/",
    response_model=AppointmentPaginatedResponse,
    summary="List Appointments",
    description="Search and filter appointments with pagination and sorting.",
)
async def list_appointments(
    db: Annotated[AsyncSession, Depends(get_db)],
    _auth: Annotated[bool, Depends(RequirePermission("encounter", "read"))],
    patient_id: Optional[uuid.UUID] = Query(None, description="Filter by Patient ID"),
    doctor_id: Optional[uuid.UUID] = Query(None, description="Filter by Doctor User ID"),
    hospital_id: Optional[uuid.UUID] = Query(None, description="Filter by Hospital ID"),
    department_id: Optional[uuid.UUID] = Query(None, description="Filter by Department ID"),
    status_filter: Optional[str] = Query(None, alias="status", description="Filter by status"),
    appointment_type: Optional[str] = Query(None, description="Filter by appointment type"),
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page"),
    sort_by: str = Query("scheduled_start", description="Field to sort by"),
    order: str = Query("asc", pattern="^(asc|desc)$", description="Sort order (asc or desc)"),
) -> AppointmentPaginatedResponse:
    """Retrieve filtered and paginated appointments."""
    stmt = select(Appointment).where(Appointment.is_deleted == False)

    if patient_id:
        stmt = stmt.where(Appointment.patient_id == patient_id)
    if doctor_id:
        stmt = stmt.where(Appointment.doctor_id == doctor_id)
    if hospital_id:
        stmt = stmt.where(Appointment.hospital_id == hospital_id)
    if department_id:
        stmt = stmt.where(Appointment.department_id == department_id)
    if status_filter:
        stmt = stmt.where(Appointment.status == status_filter)
    if appointment_type:
        stmt = stmt.where(Appointment.appointment_type == appointment_type)

    count_stmt = select(func.count()).select_from(stmt.subquery())
    total = (await db.execute(count_stmt)).scalar() or 0

    sort_col = getattr(Appointment, sort_by, Appointment.scheduled_start)
    if order == "desc":
        stmt = stmt.order_by(sort_col.desc())
    else:
        stmt = stmt.order_by(sort_col.asc())

    offset = (page - 1) * page_size
    stmt = stmt.offset(offset).limit(page_size)

    result = await db.execute(stmt)
    appointments = list(result.scalars().all())

    total_pages = math.ceil(total / page_size) if total > 0 else 0

    return AppointmentPaginatedResponse(
        items=appointments,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.get(
    "/{appointment_id}",
    response_model=AppointmentRead,
    summary="Get Appointment Details",
    description="Retrieve a single appointment by its UUID.",
)
async def get_appointment(
    appointment_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    _auth: Annotated[bool, Depends(RequirePermission("encounter", "read"))],
) -> Appointment:
    """Get appointment by ID."""
    stmt = select(Appointment).where(Appointment.id == appointment_id, Appointment.is_deleted == False)
    appointment = (await db.execute(stmt)).scalar_one_or_none()
    if not appointment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Appointment '{appointment_id}' not found",
        )
    return appointment


@router.put(
    "/{appointment_id}",
    response_model=AppointmentRead,
    summary="Update Appointment",
    description="Update, reschedule, or cancel appointment.",
)
async def update_appointment(
    appointment_id: uuid.UUID,
    appointment_in: AppointmentUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("encounter", "update"))],
) -> Appointment:
    """Update existing appointment."""
    user_id = current_user.id
    stmt = select(Appointment).where(Appointment.id == appointment_id, Appointment.is_deleted == False)
    appointment = (await db.execute(stmt)).scalar_one_or_none()
    if not appointment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Appointment '{appointment_id}' not found",
        )

    update_data = appointment_in.model_dump(exclude_unset=True)

    # Handle cancellation timestamp automatically if status changed to cancelled
    if update_data.get("status") == "cancelled" and not update_data.get("cancelled_at"):
        update_data["cancelled_at"] = datetime.now(timezone.utc)
        update_data["cancelled_by"] = user_id

    for field, value in update_data.items():
        setattr(appointment, field, value)

    appointment.updated_by = user_id
    appointment.updated_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(appointment)

    await log_audit_event(
        db,
        user_id=user_id,
        action="update",
        resource="appointment",
        resource_id=str(appointment.id),
        details=update_data,
    )
    return appointment


@router.delete(
    "/{appointment_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete / Cancel Appointment",
    description="Soft delete an appointment record.",
)
async def delete_appointment(
    appointment_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("encounter", "update"))],
) -> None:
    """Soft delete appointment."""
    user_id = current_user.id
    stmt = select(Appointment).where(Appointment.id == appointment_id, Appointment.is_deleted == False)
    appointment = (await db.execute(stmt)).scalar_one_or_none()
    if not appointment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Appointment '{appointment_id}' not found",
        )

    now = datetime.now(timezone.utc)
    appointment.is_deleted = True
    appointment.deleted_at = now
    appointment.status = "cancelled"
    appointment.cancelled_at = now
    appointment.cancelled_by = user_id
    appointment.updated_by = user_id
    await db.commit()

    await log_audit_event(
        db,
        user_id=user_id,
        action="delete",
        resource="appointment",
        resource_id=str(appointment.id),
        details={"deleted_at": str(now)},
    )
