"""
Hospital Management API Endpoints.

Provides RESTful operations for Hospital organization entities:
- POST   /api/v1/hospitals                     (Create Hospital)
- GET    /api/v1/hospitals                     (List Hospitals with pagination & filtering)
- GET    /api/v1/hospitals/{hospital_id}        (Get Hospital by ID)
- PUT    /api/v1/hospitals/{hospital_id}        (Update Hospital)
- DELETE /api/v1/hospitals/{hospital_id}        (Delete Hospital)
"""

from __future__ import annotations

import logging
import math
import uuid
from datetime import datetime, timezone
from typing import Annotated, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database import get_db
from app.models.integration import Organization, OrganizationSettings
from app.schemas.integration import (
    HospitalCreate,
    HospitalPaginatedResponse,
    HospitalRead,
    HospitalUpdate,
)
from app.security import RequirePermission
from app.services.audit import log_audit_event

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/hospitals", tags=["Hospital Management"])


async def _get_hospital_or_404(db: AsyncSession, hospital_id: uuid.UUID) -> Organization:
    """Helper function to load active hospital or raise HTTP 404."""
    stmt = (
        select(Organization)
        .options(selectinload(Organization.settings))
        .where(Organization.id == hospital_id, Organization.is_deleted.is_(False))
    )
    result = await db.execute(stmt)
    hospital = result.scalar_one_or_none()
    if not hospital:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Hospital with ID '{hospital_id}' not found",
        )
    return hospital


@router.post(
    "",
    response_model=HospitalRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create Hospital",
    description="Creates a new Hospital organization record with default configuration settings.",
    dependencies=[Depends(RequirePermission("hospital", "create"))],
)
async def create_hospital(
    payload: HospitalCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Organization:
    """Create a new Hospital entity."""
    stmt = select(Organization).where(Organization.code == payload.code, Organization.is_deleted.is_(False))
    existing = (await db.execute(stmt)).scalar_one_or_none()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Hospital with code '{payload.code}' already exists",
        )

    hospital = Organization(
        name=payload.name,
        code=payload.code,
        type=payload.type or "hospital",
        license_number=payload.license_number,
        email=payload.email,
        phone=payload.phone,
        website=payload.website,
        address_line_1=payload.address_line_1,
        address_line_2=payload.address_line_2,
        city=payload.city,
        state=payload.state,
        postal_code=payload.postal_code,
        country=payload.country or "USA",
        timezone=payload.timezone or "UTC",
        onboarding_status=payload.onboarding_status or "active",
    )
    db.add(hospital)
    await db.flush()

    # Create default settings record
    settings = OrganizationSettings(
        hospital_id=hospital.id,
        default_timezone="UTC",
    )
    db.add(settings)
    await db.commit()

    return await _get_hospital_or_404(db, hospital.id)


@router.get(
    "",
    response_model=HospitalPaginatedResponse,
    status_code=status.HTTP_200_OK,
    summary="List Hospitals",
    description="Retrieves a paginated list of active Hospital organizations with search & status filtering.",
    dependencies=[Depends(RequirePermission("hospital", "read"))],
)
async def list_hospitals(
    db: Annotated[AsyncSession, Depends(get_db)],
    page: int = Query(1, ge=1, description="Page number"),
    size: int = Query(20, ge=1, le=100, description="Page size limit"),
    search: Optional[str] = Query(None, description="Filter by hospital name or code"),
    status_filter: Optional[str] = Query(None, alias="status", description="Filter by status: active, inactive, pending"),
) -> dict:
    """List Hospitals with filtering and pagination."""
    query = select(Organization).options(selectinload(Organization.settings)).where(Organization.is_deleted.is_(False))

    if search:
        pattern = f"%{search.strip()}%"
        query = query.where(Organization.name.ilike(pattern) | Organization.code.ilike(pattern))

    if status_filter:
        query = query.where(Organization.onboarding_status == status_filter)

    # Count total
    count_stmt = select(func.count()).select_from(query.subquery())
    total = (await db.execute(count_stmt)).scalar() or 0

    # Paginate
    offset = (page - 1) * size
    query = query.order_by(Organization.created_at.desc()).offset(offset).limit(size)
    items = (await db.execute(query)).scalars().all()

    pages = math.ceil(total / size) if total > 0 else 0

    return {
        "items": items,
        "total": total,
        "page": page,
        "limit": size,
        "total_pages": pages,
    }


@router.get(
    "/{hospital_id}",
    response_model=HospitalRead,
    status_code=status.HTTP_200_OK,
    summary="Get Hospital by ID",
    description="Retrieves details for a specific Hospital organization.",
    dependencies=[Depends(RequirePermission("hospital", "read"))],
)
async def get_hospital(
    hospital_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Organization:
    """Get Hospital details."""
    return await _get_hospital_or_404(db, hospital_id)


@router.put(
    "/{hospital_id}",
    response_model=HospitalRead,
    status_code=status.HTTP_200_OK,
    summary="Update Hospital",
    description="Updates information for an existing Hospital organization.",
    dependencies=[Depends(RequirePermission("hospital", "update"))],
)
async def update_hospital(
    hospital_id: uuid.UUID,
    payload: HospitalUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Organization:
    """Update Hospital details."""
    hospital = await _get_hospital_or_404(db, hospital_id)

    update_data = payload.model_dump(exclude_unset=True)
    for key, val in update_data.items():
        setattr(hospital, key, val)

    await db.commit()
    return await _get_hospital_or_404(db, hospital_id)


@router.delete(
    "/{hospital_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete Hospital",
    description="Soft-deletes a Hospital organization.",
    dependencies=[Depends(RequirePermission("hospital", "delete"))],
)
async def delete_hospital(
    hospital_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Response:
    """Soft delete Hospital."""
    hospital = await _get_hospital_or_404(db, hospital_id)
    hospital.is_deleted = True
    await db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
