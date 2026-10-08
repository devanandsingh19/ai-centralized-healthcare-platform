"""
Appointment Management REST API Endpoints.

Provides endpoints for:
- Appointment CRUD (Book, List, Read, Update/Reschedule/Cancel, Soft Delete)
- Role-based scoping (Patient, Doctor, Hospital Admin, Super Admin, Researcher)
- Real scheduling conflict detection (overlapping time slots on doctors)
- Status state workflow auditing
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
from sqlalchemy.orm import selectinload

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
from app.security.rbac import (
    get_patient_id_for_user,
    is_doctor,
    is_hospital_admin,
    is_patient,
    is_researcher,
    is_super_admin,
)
from app.services.audit import log_audit_event

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/appointments", tags=["Appointment Management"])


def _get_appointment_options():
    return (
        selectinload(Appointment.patient),
        selectinload(Appointment.doctor),
        selectinload(Appointment.hospital),
        selectinload(Appointment.department),
        selectinload(Appointment.appointment_type_obj),
    )


def _build_appointment_read(a: Appointment) -> AppointmentRead:
    read_obj = AppointmentRead.model_validate(a)
    if a.patient:
        read_obj.patient_name = f"{a.patient.first_name} {a.patient.last_name}".strip()
    if a.doctor:
        read_obj.doctor_name = f"Dr. {a.doctor.first_name} {a.doctor.last_name}".strip()
    if a.hospital:
        read_obj.hospital_name = a.hospital.name
    if a.department:
        read_obj.department_name = a.department.name
    return read_obj


# ── 1. Create / Book Appointment ─────────────────────────────────────────────
@router.post(
    "",
    response_model=AppointmentRead,
    status_code=status.HTTP_201_CREATED,
    include_in_schema=False,
)
@router.post(
    "/",
    response_model=AppointmentRead,
    status_code=status.HTTP_201_CREATED,
    summary="Book Appointment",
    description="Book a new patient appointment with doctor and facility with conflict detection.",
)
async def create_appointment(
    appointment_in: AppointmentCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("encounter", "create"))],
) -> AppointmentRead:
    """Book a new appointment with RBAC enforcement and double-booking conflict prevention."""
    user = getattr(current_user, "_user", current_user)

    # 1. Researchers are strictly prohibited from booking clinical appointments
    if is_researcher(user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Researchers do not have access to appointment scheduling.",
        )

    # 2. Patient role checks: must ONLY book for self
    if is_patient(user):
        patient_id = await get_patient_id_for_user(user, db)
        if not patient_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied: No registered patient profile associated with this account.",
            )
        if appointment_in.patient_id != patient_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied: Patients are strictly restricted to booking appointments for themselves.",
            )

    # 3. Hospital Admin scoping
    if is_hospital_admin(user) and user.hospital_id:
        if appointment_in.hospital_id != user.hospital_id:
            appointment_in.hospital_id = user.hospital_id

    # 4. Scheduling Conflict Detection (Double-booking prevention)
    if appointment_in.doctor_id and appointment_in.scheduled_start and appointment_in.scheduled_end:
        conflict_stmt = select(Appointment).where(
            Appointment.doctor_id == appointment_in.doctor_id,
            Appointment.is_deleted.is_(False),
            Appointment.status.notin_(["cancelled", "no_show"]),
            Appointment.scheduled_start < appointment_in.scheduled_end,
            Appointment.scheduled_end > appointment_in.scheduled_start,
        )
        conflict = (await db.execute(conflict_stmt)).scalars().first()
        if conflict:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    f"Scheduling conflict: The selected physician already has an active consultation booked "
                    f"from {conflict.scheduled_start.strftime('%Y-%m-%d %H:%M')} to {conflict.scheduled_end.strftime('%H:%M')}."
                ),
            )

    user_id = user.id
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

    # Re-query with eager relationships
    stmt = select(Appointment).options(*_get_appointment_options()).where(Appointment.id == appointment.id)
    created = (await db.execute(stmt)).scalar_one()

    await log_audit_event(
        db,
        user_id=user_id,
        action="create",
        resource="appointment",
        resource_id=str(appointment.id),
        details={"patient_id": str(appointment.patient_id), "status": appointment.status},
    )
    return _build_appointment_read(created)


# ── 2. List Appointments ─────────────────────────────────────────────────────
@router.get(
    "",
    response_model=AppointmentPaginatedResponse,
    include_in_schema=False,
)
@router.get(
    "/",
    response_model=AppointmentPaginatedResponse,
    summary="List Appointments",
    description="Search and filter appointments with role scoping, pagination, and sorting.",
)
async def list_appointments(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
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
    """Retrieve filtered and paginated appointments with multi-tenant and role scoping."""
    user = getattr(current_user, "_user", current_user)

    if is_researcher(user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Researchers do not have access to clinical appointment scheduling.",
        )

    stmt = select(Appointment).where(Appointment.is_deleted.is_(False))

    # Multi-tenant and role boundaries
    if is_patient(user):
        p_id = await get_patient_id_for_user(user, db)
        if not p_id:
            return AppointmentPaginatedResponse(items=[], total=0, page=page, page_size=page_size, total_pages=0)
        stmt = stmt.where(Appointment.patient_id == p_id)
    elif is_doctor(user):
        # Doctor views their own schedule
        stmt = stmt.where(Appointment.doctor_id == user.id)
    elif is_hospital_admin(user) and user.hospital_id:
        # Hospital Admin views only facility appointments
        stmt = stmt.where(Appointment.hospital_id == user.hospital_id)
    else:
        # Super Admin / Staff with optional query parameters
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
    stmt = stmt.offset(offset).limit(page_size).options(*_get_appointment_options())

    result = await db.execute(stmt)
    appointments = list(result.scalars().all())

    items = [_build_appointment_read(a) for a in appointments]
    total_pages = math.ceil(total / page_size) if total > 0 else 0

    return AppointmentPaginatedResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


# ── 3. Get Appointment Details ───────────────────────────────────────────────
@router.get(
    "/{appointment_id}",
    response_model=AppointmentRead,
    summary="Get Appointment Details",
    description="Retrieve a single appointment by its UUID with role access checks.",
)
async def get_appointment(
    appointment_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("encounter", "read"))],
) -> AppointmentRead:
    """Get appointment by ID with role authorization."""
    user = getattr(current_user, "_user", current_user)

    if is_researcher(user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Researchers do not have access to appointment scheduling.",
        )

    stmt = select(Appointment).where(Appointment.id == appointment_id, Appointment.is_deleted.is_(False)).options(*_get_appointment_options())
    appointment = (await db.execute(stmt)).scalar_one_or_none()
    if not appointment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Appointment '{appointment_id}' not found",
        )

    # Scoping validation
    if is_patient(user):
        p_id = await get_patient_id_for_user(user, db)
        if appointment.patient_id != p_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied: You are only authorized to view your own appointments.",
            )
    elif is_doctor(user):
        if appointment.doctor_id != user.id and (not user.hospital_id or appointment.hospital_id != user.hospital_id):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied: You are only authorized to view your own clinical appointments.",
            )
    elif is_hospital_admin(user) and user.hospital_id:
        if appointment.hospital_id != user.hospital_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied: Appointment belongs to another facility.",
            )

    return _build_appointment_read(appointment)


# ── 4. Update / Reschedule / Cancel Appointment ──────────────────────────────
@router.put(
    "/{appointment_id}",
    response_model=AppointmentRead,
    summary="Update Appointment",
    description="Update, reschedule, or change status of an appointment with role enforcement.",
)
async def update_appointment(
    appointment_id: uuid.UUID,
    appointment_in: AppointmentUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("encounter", "update"))],
) -> AppointmentRead:
    """Update existing appointment with state transitions and conflict detection."""
    user = getattr(current_user, "_user", current_user)
    user_id = user.id

    if is_researcher(user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Researchers do not have access to appointment scheduling.",
        )

    stmt = select(Appointment).where(Appointment.id == appointment_id, Appointment.is_deleted.is_(False)).options(*_get_appointment_options())
    appointment = (await db.execute(stmt)).scalar_one_or_none()
    if not appointment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Appointment '{appointment_id}' not found",
        )

    # Authorization checks
    if is_patient(user):
        p_id = await get_patient_id_for_user(user, db)
        if appointment.patient_id != p_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied: You can only update your own appointments.",
            )
        # Patients may only cancel or request reschedule
        if appointment_in.status and appointment_in.status not in ["cancelled", "requested", "scheduled"]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied: Patients cannot set clinical appointment status.",
            )
    elif is_doctor(user):
        if appointment.doctor_id != user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied: Doctors can only manage their own appointments.",
            )
    elif is_hospital_admin(user) and user.hospital_id:
        if appointment.hospital_id != user.hospital_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied: Appointment belongs to another facility.",
            )

    update_data = appointment_in.model_dump(exclude_unset=True)

    # Conflict check if rescheduling
    new_start = update_data.get("scheduled_start")
    new_end = update_data.get("scheduled_end")
    if new_start or new_end:
        start_to_check = new_start or appointment.scheduled_start
        end_to_check = new_end or appointment.scheduled_end
        doc_to_check = update_data.get("doctor_id") or appointment.doctor_id

        conflict_stmt = select(Appointment).where(
            Appointment.id != appointment.id,
            Appointment.doctor_id == doc_to_check,
            Appointment.is_deleted.is_(False),
            Appointment.status.notin_(["cancelled", "no_show"]),
            Appointment.scheduled_start < end_to_check,
            Appointment.scheduled_end > start_to_check,
        )
        conflict = (await db.execute(conflict_stmt)).scalars().first()
        if conflict:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Scheduling conflict: Doctor already has an active consultation during the requested reschedule slot.",
            )

    # Handle cancellation timestamp automatically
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
    return _build_appointment_read(appointment)


# ── 5. Delete / Cancel Appointment ───────────────────────────────────────────
@router.delete(
    "/{appointment_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete / Cancel Appointment",
    description="Soft delete an appointment record with role verification.",
)
async def delete_appointment(
    appointment_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("encounter", "update"))],
) -> None:
    """Soft delete appointment."""
    user = getattr(current_user, "_user", current_user)
    user_id = user.id

    if is_researcher(user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Researchers do not have access to appointment scheduling.",
        )

    stmt = select(Appointment).where(Appointment.id == appointment_id, Appointment.is_deleted.is_(False))
    appointment = (await db.execute(stmt)).scalar_one_or_none()
    if not appointment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Appointment '{appointment_id}' not found",
        )

    if is_patient(user):
        p_id = await get_patient_id_for_user(user, db)
        if appointment.patient_id != p_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied: You can only cancel your own appointments.",
            )
    elif is_doctor(user):
        if appointment.doctor_id != user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied: Doctors can only delete their own appointments.",
            )
    elif is_hospital_admin(user) and user.hospital_id:
        if appointment.hospital_id != user.hospital_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied: Appointment belongs to another facility.",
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
