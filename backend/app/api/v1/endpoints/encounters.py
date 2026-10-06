"""
Encounter Management REST API Endpoints.

Provides endpoints for:
- Creating medical encounters
- Listing encounters with filtering, sorting, and pagination
- Retrieving single encounter by ID
- Updating encounter details
- Closing an encounter (setting status to completed and discharge timestamp)
"""

from __future__ import annotations

import logging
import math
import uuid
from datetime import datetime, timezone
from typing import Annotated, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.core.encounter import Encounter
from app.models.security.user import User
from app.schemas.core.encounter import (
    EncounterCreate,
    EncounterPaginatedResponse,
    EncounterRead,
    EncounterUpdate,
)
from app.security import RequirePermission, get_current_active_user
from app.services.audit import log_audit_event, log_patient_access_audit

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/encounters", tags=["Encounter Management"])


@router.post(
    "/",
    response_model=EncounterRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create Encounter",
    description="Create a new clinical encounter record for a patient.",
)
async def create_encounter(
    encounter_in: EncounterCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("encounter", "create"))],
) -> Encounter:
    """Create a new medical encounter."""
    user_id = current_user.id
    encounter = Encounter(
        patient_id=encounter_in.patient_id,
        hospital_id=encounter_in.hospital_id,
        doctor_id=encounter_in.doctor_id or user_id,
        department_id=encounter_in.department_id,
        visit_id=encounter_in.visit_id,
        visit_type_id=encounter_in.visit_type_id,
        status_id=encounter_in.status_id,
        encounter_type=encounter_in.encounter_type,
        status=encounter_in.status,
        priority=encounter_in.priority,
        admission_date=encounter_in.admission_date or datetime.now(timezone.utc),
        discharge_date=encounter_in.discharge_date,
        chief_complaint=encounter_in.chief_complaint,
        discharge_summary=encounter_in.discharge_summary,
        discharge_disposition=encounter_in.discharge_disposition,
        length_of_stay_days=encounter_in.length_of_stay_days,
        source_system_id=encounter_in.source_system_id,
        source_hospital_id=encounter_in.source_hospital_id,
        created_by=user_id,
        updated_by=user_id,
    )
    db.add(encounter)
    await db.commit()
    await db.refresh(encounter)

    await log_audit_event(
        db,
        user_id=user_id,
        action="create",
        resource="encounter",
        resource_id=str(encounter.id),
        details={"patient_id": str(encounter.patient_id), "encounter_type": encounter.encounter_type},
    )
    return encounter


@router.get(
    "/",
    response_model=EncounterPaginatedResponse,
    summary="List Encounters",
    description="Search and filter encounters with pagination and sorting.",
)
async def list_encounters(
    db: Annotated[AsyncSession, Depends(get_db)],
    _auth: Annotated[bool, Depends(RequirePermission("encounter", "read"))],
    patient_id: Optional[uuid.UUID] = Query(None, description="Filter by Patient ID"),
    doctor_id: Optional[uuid.UUID] = Query(None, description="Filter by Doctor User ID"),
    hospital_id: Optional[uuid.UUID] = Query(None, description="Filter by Hospital ID"),
    status_filter: Optional[str] = Query(None, alias="status", description="Filter by encounter status"),
    encounter_type: Optional[str] = Query(None, description="Filter by encounter type"),
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page"),
    sort_by: str = Query("created_at", description="Field to sort by"),
    order: str = Query("desc", pattern="^(asc|desc)$", description="Sort order (asc or desc)"),
) -> EncounterPaginatedResponse:
    """Retrieve filtered and paginated medical encounters."""
    stmt = (
        select(Encounter)
        .options(
            selectinload(Encounter.participants),
            selectinload(Encounter.visit_type_ref),
            selectinload(Encounter.status_ref),
        )
        .where(Encounter.is_deleted == False)
    )

    if patient_id:
        stmt = stmt.where(Encounter.patient_id == patient_id)
    if doctor_id:
        stmt = stmt.where(Encounter.doctor_id == doctor_id)
    if hospital_id:
        stmt = stmt.where(Encounter.hospital_id == hospital_id)
    if status_filter:
        stmt = stmt.where(Encounter.status == status_filter)
    if encounter_type:
        stmt = stmt.where(Encounter.encounter_type == encounter_type)

    count_stmt = select(func.count()).select_from(
        select(Encounter.id)
        .where(Encounter.is_deleted == False)
        .where(Encounter.patient_id == patient_id if patient_id else True)
        .where(Encounter.doctor_id == doctor_id if doctor_id else True)
        .where(Encounter.hospital_id == hospital_id if hospital_id else True)
        .where(Encounter.status == status_filter if status_filter else True)
        .where(Encounter.encounter_type == encounter_type if encounter_type else True)
        .subquery()
    )
    total = (await db.execute(count_stmt)).scalar() or 0

    sort_col = getattr(Encounter, sort_by, Encounter.created_at)
    if order == "desc":
        stmt = stmt.order_by(sort_col.desc())
    else:
        stmt = stmt.order_by(sort_col.asc())

    offset = (page - 1) * page_size
    stmt = stmt.offset(offset).limit(page_size)

    result = await db.execute(stmt)
    encounters = list(result.scalars().all())

    total_pages = math.ceil(total / page_size) if total > 0 else 0

    return EncounterPaginatedResponse(
        items=encounters,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.get(
    "/{encounter_id}",
    response_model=EncounterRead,
    summary="Get Encounter Details",
    description="Retrieve a single medical encounter by its UUID.",
)
async def get_encounter(
    encounter_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("encounter", "read"))],
) -> Encounter:
    """Get encounter by ID with HIPAA access audit logging."""
    stmt = (
        select(Encounter)
        .options(
            selectinload(Encounter.participants),
            selectinload(Encounter.visit_type_ref),
            selectinload(Encounter.status_ref),
        )
        .where(Encounter.id == encounter_id, Encounter.is_deleted == False)
    )
    encounter = (await db.execute(stmt)).scalar_one_or_none()
    if not encounter:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Encounter '{encounter_id}' not found",
        )

    if encounter.patient_id:
        try:
            await log_patient_access_audit(
                db=db,
                user_id=current_user.id,
                patient_id=encounter.patient_id,
                action="encounter.read",
                details={"encounter_id": str(encounter.id), "encounter_type": getattr(encounter, "encounter_type", None)},
            )
        except Exception as exc:
            logger.debug("Encounter access audit notice: %s", exc)

    return encounter


@router.put(
    "/{encounter_id}",
    response_model=EncounterRead,
    summary="Update Encounter",
    description="Update encounter attributes.",
)
async def update_encounter(
    encounter_id: uuid.UUID,
    encounter_in: EncounterUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("encounter", "update"))],
) -> Encounter:
    """Update existing encounter."""
    user_id = current_user.id
    stmt = select(Encounter).where(Encounter.id == encounter_id, Encounter.is_deleted == False)
    encounter = (await db.execute(stmt)).scalar_one_or_none()
    if not encounter:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Encounter '{encounter_id}' not found",
        )

    update_data = encounter_in.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(encounter, field, value)

    encounter.updated_by = user_id
    encounter.updated_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(encounter)

    await log_audit_event(
        db,
        user_id=user_id,
        action="update",
        resource="encounter",
        resource_id=str(encounter.id),
        details=update_data,
    )
    return encounter


@router.post(
    "/{encounter_id}/close",
    response_model=EncounterRead,
    summary="Close Encounter",
    description="Close/complete an active encounter.",
)
async def close_encounter(
    encounter_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("encounter", "update"))],
    discharge_summary: Optional[str] = Query(None, description="Optional discharge summary"),
) -> Encounter:
    """Close an encounter setting status to completed and setting discharge date."""
    user_id = current_user.id
    stmt = select(Encounter).where(Encounter.id == encounter_id, Encounter.is_deleted == False)
    encounter = (await db.execute(stmt)).scalar_one_or_none()
    if not encounter:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Encounter '{encounter_id}' not found",
        )

    now = datetime.now(timezone.utc)
    encounter.status = "completed"
    encounter.discharge_date = encounter.discharge_date or now
    if discharge_summary:
        encounter.discharge_summary = discharge_summary

    if encounter.admission_date and encounter.discharge_date:
        delta = encounter.discharge_date - encounter.admission_date
        encounter.length_of_stay_days = max(1, delta.days)

    encounter.updated_by = user_id
    encounter.updated_at = now
    await db.commit()
    await db.refresh(encounter)

    await log_audit_event(
        db,
        user_id=user_id,
        action="close",
        resource="encounter",
        resource_id=str(encounter.id),
        details={"status": "completed", "discharge_date": str(now)},
    )
    return encounter
