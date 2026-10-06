"""
Medical Records REST API Endpoints.

Provides endpoints for:
- Creating medical record containers
- Listing medical records with filtering, pagination, and sorting
- Retrieving medical record by ID
- Updating medical record summary and status
"""

from __future__ import annotations

import logging
import math
import uuid
from datetime import datetime, timezone
from typing import Annotated, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.core.medical_record import MedicalRecord
from app.models.security.user import User
from app.schemas.core.medical_record import (
    MedicalRecordCreate,
    MedicalRecordPaginatedResponse,
    MedicalRecordRead,
    MedicalRecordUpdate,
)
from app.security import RequirePermission, get_current_active_user
from app.services.audit import log_audit_event, log_patient_access_audit

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/medical-records", tags=["Medical Records"])


@router.post(
    "/",
    response_model=MedicalRecordRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create Medical Record",
    description="Create a new medical record container for a patient.",
)
async def create_medical_record(
    record_in: MedicalRecordCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("patient", "create"))],
) -> MedicalRecord:
    """Create a new medical record container."""
    user_id = current_user.id
    medical_record = MedicalRecord(
        patient_id=record_in.patient_id,
        encounter_id=record_in.encounter_id,
        hospital_id=record_in.hospital_id,
        record_number=record_in.record_number or f"MR-{uuid.uuid4().hex[:8].upper()}",
        record_date=record_in.record_date or datetime.now(timezone.utc),
        status=record_in.status,
        summary=record_in.summary,
        created_by=user_id,
        updated_by=user_id,
    )
    db.add(medical_record)
    await db.commit()
    await db.refresh(medical_record)

    await log_audit_event(
        db,
        user_id=user_id,
        action="create",
        resource="medical_record",
        resource_id=str(medical_record.id),
        details={"patient_id": str(medical_record.patient_id), "record_number": medical_record.record_number},
    )
    return medical_record


@router.get(
    "/",
    response_model=MedicalRecordPaginatedResponse,
    summary="List Medical Records",
    description="Search and filter medical records with pagination and sorting.",
)
async def list_medical_records(
    db: Annotated[AsyncSession, Depends(get_db)],
    _auth: Annotated[bool, Depends(RequirePermission("patient", "read"))],
    patient_id: Optional[uuid.UUID] = Query(None, description="Filter by Patient ID"),
    encounter_id: Optional[uuid.UUID] = Query(None, description="Filter by Encounter ID"),
    hospital_id: Optional[uuid.UUID] = Query(None, description="Filter by Hospital ID"),
    status_filter: Optional[str] = Query(None, alias="status", description="Filter by record status"),
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page"),
    sort_by: str = Query("record_date", description="Field to sort by"),
    order: str = Query("desc", pattern="^(asc|desc)$", description="Sort order (asc or desc)"),
) -> MedicalRecordPaginatedResponse:
    """Retrieve filtered and paginated medical records."""
    stmt = select(MedicalRecord).where(MedicalRecord.is_deleted == False)

    if patient_id:
        stmt = stmt.where(MedicalRecord.patient_id == patient_id)
    if encounter_id:
        stmt = stmt.where(MedicalRecord.encounter_id == encounter_id)
    if hospital_id:
        stmt = stmt.where(MedicalRecord.hospital_id == hospital_id)
    if status_filter:
        stmt = stmt.where(MedicalRecord.status == status_filter)

    count_stmt = select(func.count()).select_from(stmt.subquery())
    total = (await db.execute(count_stmt)).scalar() or 0

    sort_col = getattr(MedicalRecord, sort_by, MedicalRecord.record_date)
    if order == "desc":
        stmt = stmt.order_by(sort_col.desc())
    else:
        stmt = stmt.order_by(sort_col.asc())

    offset = (page - 1) * page_size
    stmt = stmt.offset(offset).limit(page_size)

    result = await db.execute(stmt)
    records = list(result.scalars().all())

    total_pages = math.ceil(total / page_size) if total > 0 else 0

    return MedicalRecordPaginatedResponse(
        items=records,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.get(
    "/{record_id}",
    response_model=MedicalRecordRead,
    summary="Get Medical Record Details",
    description="Retrieve a single medical record by its UUID with HIPAA access audit logging.",
)
async def get_medical_record(
    record_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("patient", "read"))],
    request: Request = None,
) -> MedicalRecord:
    """Get medical record by ID."""
    stmt = select(MedicalRecord).where(MedicalRecord.id == record_id, MedicalRecord.is_deleted == False)
    record = (await db.execute(stmt)).scalar_one_or_none()
    if not record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Medical Record '{record_id}' not found",
        )

    if record.patient_id:
        try:
            await log_patient_access_audit(
                db=db,
                user_id=current_user.id if current_user else None,
                patient_id=record.patient_id,
                action="medical_record.read",
                request=request,
                details={"record_id": str(record.id), "record_number": record.record_number},
            )
        except Exception as exc:
            logger.debug("Medical record access audit notice: %s", exc)

    return record


@router.put(
    "/{record_id}",
    response_model=MedicalRecordRead,
    summary="Update Medical Record",
    description="Update medical record summary or status.",
)
async def update_medical_record(
    record_id: uuid.UUID,
    record_in: MedicalRecordUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("patient", "update"))],
) -> MedicalRecord:
    """Update medical record details."""
    user_id = current_user.id
    stmt = select(MedicalRecord).where(MedicalRecord.id == record_id, MedicalRecord.is_deleted == False)
    record = (await db.execute(stmt)).scalar_one_or_none()
    if not record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Medical Record '{record_id}' not found",
        )

    update_data = record_in.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(record, field, value)

    record.updated_by = user_id
    record.updated_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(record)

    await log_audit_event(
        db,
        user_id=user_id,
        action="update",
        resource="medical_record",
        resource_id=str(record.id),
        details=update_data,
    )
    return record
