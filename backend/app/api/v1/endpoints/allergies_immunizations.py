"""
Allergies and Immunizations Management REST API Endpoints.

Provides endpoints for:
- Allergy CRUD (Create, List, Read, Update, Soft Delete)
- Immunization CRUD (Create, List, Read, Update, Soft Delete)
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
from app.models.core.allergy import Allergy
from app.models.core.immunization import Immunization
from app.models.security.user import User
from app.schemas.core.allergy import (
    AllergyCreate,
    AllergyPaginatedResponse,
    AllergyRead,
    AllergyUpdate,
)
from app.schemas.core.immunization import (
    ImmunizationCreate,
    ImmunizationPaginatedResponse,
    ImmunizationRead,
    ImmunizationUpdate,
)
from app.security import RequirePermission, get_current_active_user
from app.services.audit import log_audit_event

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Allergies & Immunizations Management"])


# ── Allergies Endpoints ───────────────────────────────────────────────────────

@router.post(
    "/allergies",
    response_model=AllergyRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create Allergy",
    description="Record a new patient allergy or adverse reaction.",
)
async def create_allergy(
    allergy_in: AllergyCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("patient", "update"))],
) -> Allergy:
    """Create a new allergy entry."""
    user_id = current_user.id
    allergy = Allergy(
        patient_id=allergy_in.patient_id,
        encounter_id=allergy_in.encounter_id,
        allergy_type=allergy_in.allergy_type,
        allergen=allergy_in.allergen,
        substance_code=allergy_in.substance_code,
        severity=allergy_in.severity,
        status=allergy_in.status,
        onset_date=allergy_in.onset_date,
        recorded_date=allergy_in.recorded_date or datetime.now(timezone.utc),
        recorded_by=allergy_in.recorded_by or user_id,
        notes=allergy_in.notes,
        created_by=user_id,
        updated_by=user_id,
    )
    db.add(allergy)
    await db.commit()
    await db.refresh(allergy)

    await log_audit_event(
        db,
        user_id=user_id,
        action="create",
        resource="allergy",
        resource_id=str(allergy.id),
        details={"allergen": allergy.allergen, "patient_id": str(allergy.patient_id)},
    )
    return allergy


@router.get(
    "/allergies",
    response_model=AllergyPaginatedResponse,
    summary="List Allergies",
    description="Search and filter allergies with pagination and sorting.",
)
async def list_allergies(
    db: Annotated[AsyncSession, Depends(get_db)],
    _auth: Annotated[bool, Depends(RequirePermission("patient", "read"))],
    patient_id: Optional[uuid.UUID] = Query(None, description="Filter by Patient ID"),
    allergy_type: Optional[str] = Query(None, description="Filter by allergy type (drug, food, environmental, biologic)"),
    severity: Optional[str] = Query(None, description="Filter by severity"),
    status_filter: Optional[str] = Query(None, alias="status", description="Filter by status"),
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page"),
    sort_by: str = Query("created_at", description="Field to sort by"),
    order: str = Query("desc", pattern="^(asc|desc)$", description="Sort order (asc or desc)"),
) -> AllergyPaginatedResponse:
    """Retrieve filtered and paginated allergies."""
    stmt = select(Allergy).where(Allergy.is_deleted == False)

    if patient_id:
        stmt = stmt.where(Allergy.patient_id == patient_id)
    if allergy_type:
        stmt = stmt.where(Allergy.allergy_type == allergy_type)
    if severity:
        stmt = stmt.where(Allergy.severity == severity)
    if status_filter:
        stmt = stmt.where(Allergy.status == status_filter)

    count_stmt = select(func.count()).select_from(stmt.subquery())
    total = (await db.execute(count_stmt)).scalar() or 0

    sort_col = getattr(Allergy, sort_by, Allergy.created_at)
    if order == "desc":
        stmt = stmt.order_by(sort_col.desc())
    else:
        stmt = stmt.order_by(sort_col.asc())

    offset = (page - 1) * page_size
    stmt = stmt.offset(offset).limit(page_size)

    result = await db.execute(stmt)
    allergies = list(result.scalars().all())

    total_pages = math.ceil(total / page_size) if total > 0 else 0

    return AllergyPaginatedResponse(
        items=allergies,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.get(
    "/allergies/{allergy_id}",
    response_model=AllergyRead,
    summary="Get Allergy Details",
    description="Retrieve a single allergy by its UUID.",
)
async def get_allergy(
    allergy_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    _auth: Annotated[bool, Depends(RequirePermission("patient", "read"))],
) -> Allergy:
    """Get allergy by ID."""
    stmt = select(Allergy).where(Allergy.id == allergy_id, Allergy.is_deleted == False)
    allergy = (await db.execute(stmt)).scalar_one_or_none()
    if not allergy:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Allergy '{allergy_id}' not found",
        )
    return allergy


@router.put(
    "/allergies/{allergy_id}",
    response_model=AllergyRead,
    summary="Update Allergy",
    description="Update allergy details.",
)
async def update_allergy(
    allergy_id: uuid.UUID,
    allergy_in: AllergyUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("patient", "update"))],
) -> Allergy:
    """Update existing allergy record."""
    user_id = current_user.id
    stmt = select(Allergy).where(Allergy.id == allergy_id, Allergy.is_deleted == False)
    allergy = (await db.execute(stmt)).scalar_one_or_none()
    if not allergy:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Allergy '{allergy_id}' not found",
        )

    update_data = allergy_in.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(allergy, field, value)

    allergy.updated_by = user_id
    allergy.updated_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(allergy)

    await log_audit_event(
        db,
        user_id=user_id,
        action="update",
        resource="allergy",
        resource_id=str(allergy.id),
        details=update_data,
    )
    return allergy


@router.delete(
    "/allergies/{allergy_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete Allergy",
    description="Soft delete an allergy record.",
)
async def delete_allergy(
    allergy_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("patient", "update"))],
) -> None:
    """Soft delete allergy."""
    user_id = current_user.id
    stmt = select(Allergy).where(Allergy.id == allergy_id, Allergy.is_deleted == False)
    allergy = (await db.execute(stmt)).scalar_one_or_none()
    if not allergy:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Allergy '{allergy_id}' not found",
        )

    now = datetime.now(timezone.utc)
    allergy.is_deleted = True
    allergy.deleted_at = now
    allergy.updated_by = user_id
    await db.commit()

    await log_audit_event(
        db,
        user_id=user_id,
        action="delete",
        resource="allergy",
        resource_id=str(allergy.id),
        details={"deleted_at": str(now)},
    )


# ── Immunizations Endpoints ───────────────────────────────────────────────────

@router.post(
    "/immunizations",
    response_model=ImmunizationRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create Immunization",
    description="Record a new patient vaccination / immunization entry.",
)
async def create_immunization(
    immunization_in: ImmunizationCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("patient", "update"))],
) -> Immunization:
    """Create a new immunization record."""
    user_id = current_user.id
    immunization = Immunization(
        patient_id=immunization_in.patient_id,
        encounter_id=immunization_in.encounter_id,
        vaccine_id=immunization_in.vaccine_id,
        vaccine_name=immunization_in.vaccine_name,
        cvx_code=immunization_in.cvx_code,
        dose_number=immunization_in.dose_number,
        total_doses=immunization_in.total_doses,
        administration_date=immunization_in.administration_date,
        expiration_date=immunization_in.expiration_date,
        lot_number=immunization_in.lot_number,
        site=immunization_in.site,
        route=immunization_in.route,
        status=immunization_in.status,
        administered_by=immunization_in.administered_by or user_id,
        notes=immunization_in.notes,
        created_by=user_id,
        updated_by=user_id,
    )
    db.add(immunization)
    await db.commit()
    await db.refresh(immunization)

    await log_audit_event(
        db,
        user_id=user_id,
        action="create",
        resource="immunization",
        resource_id=str(immunization.id),
        details={"vaccine_name": immunization.vaccine_name, "patient_id": str(immunization.patient_id)},
    )
    return immunization


@router.get(
    "/immunizations",
    response_model=ImmunizationPaginatedResponse,
    summary="List Immunizations",
    description="Search and filter immunizations with pagination and sorting.",
)
async def list_immunizations(
    db: Annotated[AsyncSession, Depends(get_db)],
    _auth: Annotated[bool, Depends(RequirePermission("patient", "read"))],
    patient_id: Optional[uuid.UUID] = Query(None, description="Filter by Patient ID"),
    vaccine_id: Optional[uuid.UUID] = Query(None, description="Filter by Vaccine Catalog ID"),
    status_filter: Optional[str] = Query(None, alias="status", description="Filter by status"),
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page"),
    sort_by: str = Query("administration_date", description="Field to sort by"),
    order: str = Query("desc", pattern="^(asc|desc)$", description="Sort order (asc or desc)"),
) -> ImmunizationPaginatedResponse:
    """Retrieve filtered and paginated immunization records."""
    stmt = select(Immunization).where(Immunization.is_deleted == False)

    if patient_id:
        stmt = stmt.where(Immunization.patient_id == patient_id)
    if vaccine_id:
        stmt = stmt.where(Immunization.vaccine_id == vaccine_id)
    if status_filter:
        stmt = stmt.where(Immunization.status == status_filter)

    count_stmt = select(func.count()).select_from(stmt.subquery())
    total = (await db.execute(count_stmt)).scalar() or 0

    sort_col = getattr(Immunization, sort_by, Immunization.administration_date)
    if order == "desc":
        stmt = stmt.order_by(sort_col.desc())
    else:
        stmt = stmt.order_by(sort_col.asc())

    offset = (page - 1) * page_size
    stmt = stmt.offset(offset).limit(page_size)

    result = await db.execute(stmt)
    immunizations = list(result.scalars().all())

    total_pages = math.ceil(total / page_size) if total > 0 else 0

    return ImmunizationPaginatedResponse(
        items=immunizations,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.get(
    "/immunizations/{immunization_id}",
    response_model=ImmunizationRead,
    summary="Get Immunization Details",
    description="Retrieve a single immunization by its UUID.",
)
async def get_immunization(
    immunization_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    _auth: Annotated[bool, Depends(RequirePermission("patient", "read"))],
) -> Immunization:
    """Get immunization record by ID."""
    stmt = select(Immunization).where(Immunization.id == immunization_id, Immunization.is_deleted == False)
    immunization = (await db.execute(stmt)).scalar_one_or_none()
    if not immunization:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Immunization record '{immunization_id}' not found",
        )
    return immunization


@router.put(
    "/immunizations/{immunization_id}",
    response_model=ImmunizationRead,
    summary="Update Immunization",
    description="Update immunization record details.",
)
async def update_immunization(
    immunization_id: uuid.UUID,
    immunization_in: ImmunizationUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("patient", "update"))],
) -> Immunization:
    """Update existing immunization record."""
    user_id = current_user.id
    stmt = select(Immunization).where(Immunization.id == immunization_id, Immunization.is_deleted == False)
    immunization = (await db.execute(stmt)).scalar_one_or_none()
    if not immunization:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Immunization record '{immunization_id}' not found",
        )

    update_data = immunization_in.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(immunization, field, value)

    immunization.updated_by = user_id
    immunization.updated_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(immunization)

    await log_audit_event(
        db,
        user_id=user_id,
        action="update",
        resource="immunization",
        resource_id=str(immunization.id),
        details=update_data,
    )
    return immunization


@router.delete(
    "/immunizations/{immunization_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete Immunization",
    description="Soft delete an immunization record.",
)
async def delete_immunization(
    immunization_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("patient", "update"))],
) -> None:
    """Soft delete immunization record."""
    user_id = current_user.id
    stmt = select(Immunization).where(Immunization.id == immunization_id, Immunization.is_deleted == False)
    immunization = (await db.execute(stmt)).scalar_one_or_none()
    if not immunization:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Immunization record '{immunization_id}' not found",
        )

    now = datetime.now(timezone.utc)
    immunization.is_deleted = True
    immunization.deleted_at = now
    immunization.updated_by = user_id
    await db.commit()

    await log_audit_event(
        db,
        user_id=user_id,
        action="delete",
        resource="immunization",
        resource_id=str(immunization.id),
        details={"deleted_at": str(now)},
    )
