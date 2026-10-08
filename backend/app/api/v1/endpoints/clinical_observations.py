"""
Clinical Observations and Vital Signs Management REST API Endpoints.

Provides endpoints for:
- Observation CRUD (Create, List, Read, Update, Soft Delete)
- Vital Signs CRUD (Create, List, Read, Update, Soft Delete)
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
from app.models.core.observation import Observation
from app.models.core.vital_signs import VitalSigns
from app.models.security.user import User
from app.schemas.core.observation import (
    ObservationCreate,
    ObservationPaginatedResponse,
    ObservationRead,
    ObservationUpdate,
)
from app.schemas.core.vital_signs import (
    VitalSignsCreate,
    VitalSignsPaginatedResponse,
    VitalSignsRead,
    VitalSignsUpdate,
)
from app.security import RequirePermission, get_current_active_user
from app.security.rbac import (
    get_patient_id_for_user,
    is_doctor,
    is_hospital_admin,
    is_patient,
    is_researcher,
    is_super_admin,
    verify_patient_access,
)
from app.services.audit import log_audit_event, log_patient_access_audit

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Clinical Observations & Vital Signs Management"])


# ── Observations Endpoints ───────────────────────────────────────────────────

@router.post(
    "/observations",
    response_model=ObservationRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create Observation",
    description="Record a new FHIR-aligned clinical observation.",
)
async def create_observation(
    observation_in: ObservationCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("observation", "create"))],
) -> Observation:
    """Create a new clinical observation."""
    raw_user = getattr(current_user, "_user", current_user)
    if is_researcher(raw_user) or is_patient(raw_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Only clinical providers and administrators can create observations.",
        )
    await verify_patient_access(current_user, observation_in.patient_id, db)

    user_id = current_user.id
    observation = Observation(
        patient_id=observation_in.patient_id,
        encounter_id=observation_in.encounter_id,
        doctor_id=observation_in.doctor_id or user_id,
        category_id=observation_in.category_id,
        vital_signs_id=observation_in.vital_signs_id,
        category=observation_in.category,
        observation_code=observation_in.observation_code,
        observation_name=observation_in.observation_name,
        value_string=observation_in.value_string,
        value_numeric=observation_in.value_numeric,
        value_boolean=observation_in.value_boolean,
        unit=observation_in.unit,
        reference_range=observation_in.reference_range,
        interpretation=observation_in.interpretation,
        observed_at=observation_in.observed_at or datetime.now(timezone.utc),
        body_site=observation_in.body_site,
        method=observation_in.method,
        status=observation_in.status,
        notes=observation_in.notes,
        created_by=user_id,
        updated_by=user_id,
    )
    db.add(observation)
    await db.commit()
    await db.refresh(observation)

    await log_audit_event(
        db,
        user_id=user_id,
        action="create",
        resource="observation",
        resource_id=str(observation.id),
        details={"observation_name": observation.observation_name, "patient_id": str(observation.patient_id)},
    )
    return observation


@router.get(
    "/observations",
    response_model=ObservationPaginatedResponse,
    summary="List Observations",
    description="Search and filter clinical observations with pagination and sorting.",
)
async def list_observations(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("observation", "read"))],
    patient_id: Optional[uuid.UUID] = Query(None, description="Filter by Patient ID"),
    encounter_id: Optional[uuid.UUID] = Query(None, description="Filter by Encounter ID"),
    category: Optional[str] = Query(None, description="Filter by category code"),
    status_filter: Optional[str] = Query(None, alias="status", description="Filter by status"),
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page"),
    sort_by: str = Query("observed_at", description="Field to sort by"),
    order: str = Query("desc", pattern="^(asc|desc)$", description="Sort order (asc or desc)"),
) -> ObservationPaginatedResponse:
    """Retrieve filtered and paginated clinical observations."""
    raw_user = getattr(current_user, "_user", current_user)
    if is_researcher(raw_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Researchers cannot access clinical observations.",
        )

    stmt = select(Observation).where(Observation.is_deleted == False)

    if is_patient(raw_user):
        p_id = await get_patient_id_for_user(raw_user, db)
        if not p_id:
            return ObservationPaginatedResponse(items=[], total=0, page=page, page_size=page_size, total_pages=0)
        stmt = stmt.where(Observation.patient_id == p_id)
    elif (is_doctor(raw_user) or is_hospital_admin(raw_user)) and getattr(raw_user, "hospital_id", None):
        from app.models.core.patient import Patient
        stmt = stmt.join(Patient, Observation.patient_id == Patient.id).where(Patient.hospital_id == raw_user.hospital_id)
        if patient_id:
            stmt = stmt.where(Observation.patient_id == patient_id)
    elif patient_id:
        stmt = stmt.where(Observation.patient_id == patient_id)

    if encounter_id:
        stmt = stmt.where(Observation.encounter_id == encounter_id)
    if category:
        stmt = stmt.where(Observation.category == category)
    if status_filter:
        stmt = stmt.where(Observation.status == status_filter)

    count_stmt = select(func.count()).select_from(stmt.subquery())
    total = (await db.execute(count_stmt)).scalar() or 0

    sort_col = getattr(Observation, sort_by, Observation.observed_at)
    if order == "desc":
        stmt = stmt.order_by(sort_col.desc())
    else:
        stmt = stmt.order_by(sort_col.asc())

    offset = (page - 1) * page_size
    stmt = stmt.offset(offset).limit(page_size)

    result = await db.execute(stmt)
    observations = list(result.scalars().all())

    total_pages = math.ceil(total / page_size) if total > 0 else 0

    return ObservationPaginatedResponse(
        items=observations,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.get(
    "/observations/{observation_id}",
    response_model=ObservationRead,
    summary="Get Observation Details",
    description="Retrieve a single clinical observation by its UUID.",
)
async def get_observation(
    observation_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("observation", "read"))],
) -> Observation:
    """Get observation by ID with HIPAA access audit logging."""
    raw_user = getattr(current_user, "_user", current_user)
    if is_researcher(raw_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Researchers cannot access clinical observations.",
        )

    stmt = select(Observation).where(Observation.id == observation_id, Observation.is_deleted == False)
    observation = (await db.execute(stmt)).scalar_one_or_none()
    if not observation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Observation '{observation_id}' not found",
        )

    if observation.patient_id:
        await verify_patient_access(current_user, observation.patient_id, db)
        try:
            await log_patient_access_audit(
                db=db,
                user_id=current_user.id,
                patient_id=observation.patient_id,
                action="observation.read",
                details={"observation_id": str(observation.id), "code": observation.observation_code},
            )
        except Exception as exc:
            logger.debug("Observation access audit notice: %s", exc)

    return observation


@router.put(
    "/observations/{observation_id}",
    response_model=ObservationRead,
    summary="Update Observation",
    description="Update observation details.",
)
async def update_observation(
    observation_id: uuid.UUID,
    observation_in: ObservationUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("observation", "create"))],
) -> Observation:
    """Update existing observation record."""
    raw_user = getattr(current_user, "_user", current_user)
    if is_researcher(raw_user) or is_patient(raw_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Only clinical providers and administrators can update observations.",
        )

    stmt = select(Observation).where(Observation.id == observation_id, Observation.is_deleted == False)
    observation = (await db.execute(stmt)).scalar_one_or_none()
    if not observation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Observation '{observation_id}' not found",
        )

    if observation.patient_id:
        await verify_patient_access(current_user, observation.patient_id, db)

    user_id = current_user.id
    update_data = observation_in.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(observation, field, value)

    observation.updated_by = user_id
    observation.updated_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(observation)

    await log_audit_event(
        db,
        user_id=user_id,
        action="update",
        resource="observation",
        resource_id=str(observation.id),
        details=update_data,
    )
    return observation


@router.delete(
    "/observations/{observation_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete Observation",
    description="Soft delete a clinical observation.",
)
async def delete_observation(
    observation_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("observation", "create"))],
) -> None:
    """Soft delete observation."""
    raw_user = getattr(current_user, "_user", current_user)
    if is_researcher(raw_user) or is_patient(raw_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Only clinical providers and administrators can delete observations.",
        )

    stmt = select(Observation).where(Observation.id == observation_id, Observation.is_deleted == False)
    observation = (await db.execute(stmt)).scalar_one_or_none()
    if not observation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Observation '{observation_id}' not found",
        )

    if observation.patient_id:
        await verify_patient_access(current_user, observation.patient_id, db)

    user_id = current_user.id
    now = datetime.now(timezone.utc)
    observation.is_deleted = True
    observation.deleted_at = now
    observation.updated_by = user_id
    await db.commit()

    await log_audit_event(
        db,
        user_id=user_id,
        action="delete",
        resource="observation",
        resource_id=str(observation.id),
        details={"deleted_at": str(now)},
    )


# ── Vital Signs Endpoints ────────────────────────────────────────────────────

@router.post(
    "/vital-signs",
    response_model=VitalSignsRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create Vital Signs",
    description="Record a structured vital signs snapshot for a patient.",
)
async def create_vital_signs(
    vitals_in: VitalSignsCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("observation", "create"))],
) -> VitalSigns:
    """Create a new vital signs record."""
    raw_user = getattr(current_user, "_user", current_user)
    if is_researcher(raw_user) or is_patient(raw_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Only clinical providers and administrators can record vital signs.",
        )
    await verify_patient_access(current_user, vitals_in.patient_id, db)

    user_id = current_user.id
    vitals = VitalSigns(
        patient_id=vitals_in.patient_id,
        encounter_id=vitals_in.encounter_id,
        recorded_by=vitals_in.recorded_by or user_id,
        recorded_at=vitals_in.recorded_at or datetime.now(timezone.utc),
        systolic_bp=vitals_in.systolic_bp,
        diastolic_bp=vitals_in.diastolic_bp,
        heart_rate=vitals_in.heart_rate,
        respiratory_rate=vitals_in.respiratory_rate,
        temperature=vitals_in.temperature,
        temperature_unit=vitals_in.temperature_unit,
        weight=vitals_in.weight,
        weight_unit=vitals_in.weight_unit,
        height=vitals_in.height,
        height_unit=vitals_in.height_unit,
        bmi=vitals_in.bmi,
        blood_sugar=vitals_in.blood_sugar,
        blood_sugar_context=vitals_in.blood_sugar_context,
        oxygen_saturation=vitals_in.oxygen_saturation,
        notes=vitals_in.notes,
        created_by=user_id,
        updated_by=user_id,
    )
    db.add(vitals)
    await db.commit()
    await db.refresh(vitals)

    await log_audit_event(
        db,
        user_id=user_id,
        action="create",
        resource="vital_signs",
        resource_id=str(vitals.id),
        details={"patient_id": str(vitals.patient_id), "systolic_bp": vitals.systolic_bp, "diastolic_bp": vitals.diastolic_bp},
    )
    return vitals


@router.get(
    "/vital-signs",
    response_model=VitalSignsPaginatedResponse,
    summary="List Vital Signs",
    description="Search and filter vital signs records with pagination and sorting.",
)
async def list_vital_signs(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("observation", "read"))],
    patient_id: Optional[uuid.UUID] = Query(None, description="Filter by Patient ID"),
    encounter_id: Optional[uuid.UUID] = Query(None, description="Filter by Encounter ID"),
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page"),
    sort_by: str = Query("recorded_at", description="Field to sort by"),
    order: str = Query("desc", pattern="^(asc|desc)$", description="Sort order (asc or desc)"),
) -> VitalSignsPaginatedResponse:
    """Retrieve filtered and paginated vital signs records."""
    raw_user = getattr(current_user, "_user", current_user)
    if is_researcher(raw_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Researchers cannot access clinical vital signs.",
        )

    stmt = select(VitalSigns).where(VitalSigns.is_deleted == False)

    if is_patient(raw_user):
        p_id = await get_patient_id_for_user(raw_user, db)
        if not p_id:
            return VitalSignsPaginatedResponse(items=[], total=0, page=page, page_size=page_size, total_pages=0)
        stmt = stmt.where(VitalSigns.patient_id == p_id)
    elif (is_doctor(raw_user) or is_hospital_admin(raw_user)) and getattr(raw_user, "hospital_id", None):
        from app.models.core.patient import Patient
        stmt = stmt.join(Patient, VitalSigns.patient_id == Patient.id).where(Patient.hospital_id == raw_user.hospital_id)
        if patient_id:
            stmt = stmt.where(VitalSigns.patient_id == patient_id)
    elif patient_id:
        stmt = stmt.where(VitalSigns.patient_id == patient_id)

    if encounter_id:
        stmt = stmt.where(VitalSigns.encounter_id == encounter_id)

    count_stmt = select(func.count()).select_from(stmt.subquery())
    total = (await db.execute(count_stmt)).scalar() or 0

    sort_col = getattr(VitalSigns, sort_by, VitalSigns.recorded_at)
    if order == "desc":
        stmt = stmt.order_by(sort_col.desc())
    else:
        stmt = stmt.order_by(sort_col.asc())

    offset = (page - 1) * page_size
    stmt = stmt.offset(offset).limit(page_size)

    result = await db.execute(stmt)
    vitals_list = list(result.scalars().all())

    total_pages = math.ceil(total / page_size) if total > 0 else 0

    return VitalSignsPaginatedResponse(
        items=vitals_list,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.get(
    "/vital-signs/{vitals_id}",
    response_model=VitalSignsRead,
    summary="Get Vital Signs Details",
    description="Retrieve a single vital signs record by its UUID.",
)
async def get_vital_signs(
    vitals_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("observation", "read"))],
) -> VitalSigns:
    """Get vital signs by ID with HIPAA access audit logging."""
    raw_user = getattr(current_user, "_user", current_user)
    if is_researcher(raw_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Researchers cannot access clinical vital signs.",
        )

    stmt = select(VitalSigns).where(VitalSigns.id == vitals_id, VitalSigns.is_deleted == False)
    vitals = (await db.execute(stmt)).scalar_one_or_none()
    if not vitals:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Vital signs record '{vitals_id}' not found",
        )

    if vitals.patient_id:
        await verify_patient_access(current_user, vitals.patient_id, db)
        try:
            await log_patient_access_audit(
                db=db,
                user_id=current_user.id,
                patient_id=vitals.patient_id,
                action="vital_signs.read",
                details={"vitals_id": str(vitals.id)},
            )
        except Exception as exc:
            logger.debug("Vital signs access audit notice: %s", exc)

    return vitals


@router.put(
    "/vital-signs/{vitals_id}",
    response_model=VitalSignsRead,
    summary="Update Vital Signs",
    description="Update vital signs record details.",
)
async def update_vital_signs(
    vitals_id: uuid.UUID,
    vitals_in: VitalSignsUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("observation", "create"))],
) -> VitalSigns:
    """Update existing vital signs record."""
    raw_user = getattr(current_user, "_user", current_user)
    if is_researcher(raw_user) or is_patient(raw_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Only clinical providers and administrators can update vital signs.",
        )

    stmt = select(VitalSigns).where(VitalSigns.id == vitals_id, VitalSigns.is_deleted == False)
    vitals = (await db.execute(stmt)).scalar_one_or_none()
    if not vitals:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Vital signs record '{vitals_id}' not found",
        )

    if vitals.patient_id:
        await verify_patient_access(current_user, vitals.patient_id, db)

    user_id = current_user.id
    update_data = vitals_in.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(vitals, field, value)

    vitals.updated_by = user_id
    vitals.updated_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(vitals)

    await log_audit_event(
        db,
        user_id=user_id,
        action="update",
        resource="vital_signs",
        resource_id=str(vitals.id),
        details=update_data,
    )
    return vitals


@router.delete(
    "/vital-signs/{vitals_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete Vital Signs",
    description="Soft delete a vital signs record.",
)
async def delete_vital_signs(
    vitals_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("observation", "create"))],
) -> None:
    """Soft delete vital signs record."""
    raw_user = getattr(current_user, "_user", current_user)
    if is_researcher(raw_user) or is_patient(raw_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Only clinical providers and administrators can delete vital signs.",
        )

    stmt = select(VitalSigns).where(VitalSigns.id == vitals_id, VitalSigns.is_deleted == False)
    vitals = (await db.execute(stmt)).scalar_one_or_none()
    if not vitals:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Vital signs record '{vitals_id}' not found",
        )

    if vitals.patient_id:
        await verify_patient_access(current_user, vitals.patient_id, db)

    user_id = current_user.id
    now = datetime.now(timezone.utc)
    vitals.is_deleted = True
    vitals.deleted_at = now
    vitals.updated_by = user_id
    await db.commit()

    await log_audit_event(
        db,
        user_id=user_id,
        action="delete",
        resource="vital_signs",
        resource_id=str(vitals.id),
        details={"deleted_at": str(now)},
    )
