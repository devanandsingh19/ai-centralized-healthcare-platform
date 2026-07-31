"""
Organization & Organization Settings API Endpoints.

Provides administrative and organization CRUD operations:
- POST   /api/v1/organizations                         (Create Organization)
- GET    /api/v1/organizations                         (List Organizations with pagination & filtering)
- GET    /api/v1/organizations/search                  (Search Organizations)
- GET    /api/v1/organizations/{org_id}                (Get Organization by ID)
- PUT    /api/v1/organizations/{org_id}                (Update Organization)
- DELETE /api/v1/organizations/{org_id}                (Soft Delete Organization)
- GET    /api/v1/organizations/{org_id}/settings       (Get Organization Settings)
- PUT    /api/v1/organizations/{org_id}/settings       (Update Organization Settings)
- GET    /api/v1/organizations/{org_id}/departments    (List Organization Departments)
"""

from __future__ import annotations

import logging
import math
import uuid
from datetime import datetime, timezone
from typing import Annotated, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import distinct, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database import get_db
from app.models.integration import Department, Organization, OrganizationSettings
from app.schemas.integration import (
    DepartmentPaginatedResponse,
    OrganizationCreate,
    OrganizationPaginatedResponse,
    OrganizationRead,
    OrganizationSettingsRead,
    OrganizationSettingsUpdate,
    OrganizationUpdate,
)
from app.security import RequirePermission
from app.services.audit import log_audit_event

router = APIRouter(prefix="/organizations", tags=["Organization Management"])


async def _get_org_or_404(db: AsyncSession, org_id: uuid.UUID) -> Organization:
    """Helper function to load active organization or raise HTTP 404."""
    stmt = (
        select(Organization)
        .options(selectinload(Organization.settings))
        .where(Organization.id == org_id, Organization.is_deleted.is_(False))
    )
    result = await db.execute(stmt)
    org = result.scalar_one_or_none()
    if not org:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Organization with ID '{org_id}' not found",
        )
    return org


@router.post(
    "",
    response_model=OrganizationRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create Organization",
    description="Create a new healthcare organization / hospital record.",
)
async def create_organization(
    body: OrganizationCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    _auth: Annotated[bool, Depends(RequirePermission("organization", "create"))],
) -> OrganizationRead:
    """Create a new organization record."""
    stmt = select(Organization).where(
        Organization.code == body.code.upper().strip(),
        Organization.is_deleted.is_(False),
    )
    existing_org = (await db.execute(stmt)).scalar_one_or_none()
    if existing_org:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Organization with code '{body.code}' already exists",
        )

    new_org = Organization(
        name=body.name.strip(),
        code=body.code.upper().strip(),
        type=body.type,
        license_number=body.license_number,
        email=body.email.lower().strip(),
        phone=body.phone,
        website=body.website,
        address_line_1=body.address_line_1,
        address_line_2=body.address_line_2,
        city=body.city,
        state=body.state,
        country=body.country,
        postal_code=body.postal_code,
        timezone=body.timezone or "UTC",
        onboarding_status=body.onboarding_status or "pending",
        logo_url=body.logo_url,
        metadata_json=body.metadata_json,
    )
    db.add(new_org)
    await log_audit_event(
        db,
        action="organization.create",
        resource_type="organization",
        resource_id=new_org.id,
        module="organization",
        new_values={
            "name": new_org.name,
            "code": new_org.code,
            "type": new_org.type,
            "email": new_org.email,
        },
    )
    await db.commit()
    return await _get_org_or_404(db, new_org.id)


@router.get(
    "",
    response_model=OrganizationPaginatedResponse,
    summary="List Organizations",
    description="Retrieve paginated list of organizations with filtering and sorting.",
)
async def list_organizations(
    db: Annotated[AsyncSession, Depends(get_db)],
    _auth: Annotated[bool, Depends(RequirePermission("organization", "read"))],
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(20, ge=1, le=100, description="Items per page"),
    org_type: Optional[str] = Query(None, alias="type", description="Filter by organization type"),
    onboarding_status: Optional[str] = Query(None, description="Filter by onboarding status"),
    state: Optional[str] = Query(None, description="Filter by state"),
    country: Optional[str] = Query(None, description="Filter by country"),
    sort_by: str = Query("created_at", description="Field to sort by"),
    order: str = Query("desc", description="Sort order (asc or desc)"),
) -> OrganizationPaginatedResponse:
    """List organizations with pagination, filtering, and sorting."""
    stmt = select(Organization).where(Organization.is_deleted.is_(False))

    if org_type:
        stmt = stmt.where(Organization.type == org_type)
    if onboarding_status:
        stmt = stmt.where(Organization.onboarding_status == onboarding_status)
    if state:
        stmt = stmt.where(Organization.state.ilike(f"%{state.strip()}%"))
    if country:
        stmt = stmt.where(Organization.country.ilike(f"%{country.strip()}%"))

    count_stmt = select(func.count(distinct(Organization.id))).select_from(stmt.subquery())
    total = (await db.execute(count_stmt)).scalar() or 0

    sort_col = getattr(Organization, sort_by, Organization.created_at)
    if order.lower() == "asc":
        stmt = stmt.order_by(sort_col.asc())
    else:
        stmt = stmt.order_by(sort_col.desc())

    offset = (page - 1) * limit
    stmt = stmt.offset(offset).limit(limit).options(selectinload(Organization.settings))

    orgs = (await db.execute(stmt)).scalars().all()
    total_pages = math.ceil(total / limit) if total > 0 else 0

    return OrganizationPaginatedResponse(
        items=list(orgs),
        total=total,
        page=page,
        limit=limit,
        total_pages=total_pages,
    )


@router.get(
    "/search",
    response_model=OrganizationPaginatedResponse,
    summary="Search Organizations",
    description="Search organizations by name, code, or email query.",
)
async def search_organizations(
    db: Annotated[AsyncSession, Depends(get_db)],
    _auth: Annotated[bool, Depends(RequirePermission("organization", "read"))],
    q: str = Query(..., min_length=1, description="Search query term"),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
) -> OrganizationPaginatedResponse:
    """Search organizations by name, code, or email term."""
    search_term = f"%{q.strip()}%"
    stmt = select(Organization).where(
        Organization.is_deleted.is_(False),
        (
            Organization.name.ilike(search_term)
            | Organization.code.ilike(search_term)
            | Organization.email.ilike(search_term)
        ),
    )

    count_stmt = select(func.count(distinct(Organization.id))).select_from(stmt.subquery())
    total = (await db.execute(count_stmt)).scalar() or 0

    offset = (page - 1) * limit
    stmt = (
        stmt.order_by(Organization.created_at.desc())
        .offset(offset)
        .limit(limit)
        .options(selectinload(Organization.settings))
    )

    orgs = (await db.execute(stmt)).scalars().all()
    total_pages = math.ceil(total / limit) if total > 0 else 0

    return OrganizationPaginatedResponse(
        items=list(orgs),
        total=total,
        page=page,
        limit=limit,
        total_pages=total_pages,
    )


@router.get(
    "/{org_id}",
    response_model=OrganizationRead,
    summary="Get Organization",
    description="Get detailed organization profile by UUID.",
)
async def get_organization(
    org_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    _auth: Annotated[bool, Depends(RequirePermission("organization", "read"))],
) -> OrganizationRead:
    """Get single organization profile by ID."""
    return await _get_org_or_404(db, org_id)


@router.put(
    "/{org_id}",
    response_model=OrganizationRead,
    summary="Update Organization",
    description="Update organization profile details.",
)
async def update_organization(
    org_id: uuid.UUID,
    body: OrganizationUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
    _auth: Annotated[bool, Depends(RequirePermission("organization", "update"))],
) -> OrganizationRead:
    """Update organization attributes."""
    org = await _get_org_or_404(db, org_id)

    if body.code and body.code.upper().strip() != org.code:
        stmt = select(Organization).where(
            Organization.code == body.code.upper().strip(),
            Organization.id != org_id,
            Organization.is_deleted.is_(False),
        )
        conflict = (await db.execute(stmt)).scalar_one_or_none()
        if conflict:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Organization code '{body.code}' is already in use",
            )
        org.code = body.code.upper().strip()

    if body.name is not None:
        org.name = body.name.strip()
    if body.type is not None:
        org.type = body.type
    if body.license_number is not None:
        org.license_number = body.license_number
    if body.email is not None:
        org.email = body.email.lower().strip()
    if body.phone is not None:
        org.phone = body.phone
    if body.website is not None:
        org.website = body.website
    if body.address_line_1 is not None:
        org.address_line_1 = body.address_line_1
    if body.address_line_2 is not None:
        org.address_line_2 = body.address_line_2
    if body.city is not None:
        org.city = body.city
    if body.state is not None:
        org.state = body.state
    if body.country is not None:
        org.country = body.country
    if body.postal_code is not None:
        org.postal_code = body.postal_code
    if body.timezone is not None:
        org.timezone = body.timezone
    if body.onboarding_status is not None:
        org.onboarding_status = body.onboarding_status
        if body.onboarding_status == "active" and not org.onboarded_at:
            org.onboarded_at = datetime.now(timezone.utc)
    if body.onboarded_at is not None:
        org.onboarded_at = body.onboarded_at
    if body.logo_url is not None:
        org.logo_url = body.logo_url
    if body.metadata_json is not None:
        org.metadata_json = body.metadata_json

    org.updated_at = datetime.now(timezone.utc)
    await db.commit()
    return await _get_org_or_404(db, org_id)


@router.delete(
    "/{org_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete Organization",
    description="Soft-delete an organization.",
)
async def delete_organization(
    org_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    _auth: Annotated[bool, Depends(RequirePermission("organization", "delete"))],
) -> Response:
    """Soft-delete organization record."""
    org = await _get_org_or_404(db, org_id)
    org.is_deleted = True
    org.deleted_at = datetime.now(timezone.utc)
    await db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ── Organization Settings Endpoints ─────────────────────────────────


@router.get(
    "/{org_id}/settings",
    response_model=OrganizationSettingsRead,
    summary="Get Organization Settings",
    description="Retrieve security, theme, and configuration settings for an organization.",
)
async def get_organization_settings(
    org_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    _auth: Annotated[bool, Depends(RequirePermission("organization", "read"))],
) -> OrganizationSettingsRead:
    """Get organization settings."""
    await _get_org_or_404(db, org_id)
    stmt = select(OrganizationSettings).where(
        OrganizationSettings.hospital_id == org_id,
        OrganizationSettings.is_deleted.is_(False),
    )
    settings_obj = (await db.execute(stmt)).scalar_one_or_none()
    if not settings_obj:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Settings for Organization ID '{org_id}' not found",
        )
    return settings_obj


@router.put(
    "/{org_id}/settings",
    response_model=OrganizationSettingsRead,
    summary="Update Organization Settings",
    description="Create or update security and operational settings for an organization.",
)
async def update_organization_settings(
    org_id: uuid.UUID,
    body: OrganizationSettingsUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
    _auth: Annotated[bool, Depends(RequirePermission("organization", "update"))],
) -> OrganizationSettingsRead:
    """Create or update organization settings."""
    await _get_org_or_404(db, org_id)
    stmt = select(OrganizationSettings).where(
        OrganizationSettings.hospital_id == org_id,
        OrganizationSettings.is_deleted.is_(False),
    )
    settings_obj = (await db.execute(stmt)).scalar_one_or_none()

    if not settings_obj:
        settings_obj = OrganizationSettings(
            hospital_id=org_id,
            theme=body.theme or "light",
            allowed_ip_ranges=body.allowed_ip_ranges,
            session_timeout_minutes=body.session_timeout_minutes or 30,
            require_mfa=body.require_mfa if body.require_mfa is not None else False,
            default_timezone=body.default_timezone or "UTC",
            notification_email=body.notification_email,
            features_enabled=body.features_enabled,
            settings_json=body.settings_json,
        )
        db.add(settings_obj)
    else:
        if body.theme is not None:
            settings_obj.theme = body.theme
        if body.allowed_ip_ranges is not None:
            settings_obj.allowed_ip_ranges = body.allowed_ip_ranges
        if body.session_timeout_minutes is not None:
            settings_obj.session_timeout_minutes = body.session_timeout_minutes
        if body.require_mfa is not None:
            settings_obj.require_mfa = body.require_mfa
        if body.default_timezone is not None:
            settings_obj.default_timezone = body.default_timezone
        if body.notification_email is not None:
            settings_obj.notification_email = body.notification_email
        if body.features_enabled is not None:
            settings_obj.features_enabled = body.features_enabled
        if body.settings_json is not None:
            settings_obj.settings_json = body.settings_json
        settings_obj.updated_at = datetime.now(timezone.utc)

    await db.commit()
    await db.refresh(settings_obj)
    return settings_obj


@router.get(
    "/{org_id}/departments",
    response_model=DepartmentPaginatedResponse,
    summary="List Organization Departments",
    description="Retrieve paginated list of departments belonging to an organization.",
)
async def list_organization_departments(
    org_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    _auth: Annotated[bool, Depends(RequirePermission("organization", "read"))],
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    is_active: Optional[bool] = Query(None),
) -> DepartmentPaginatedResponse:
    """List departments for a given organization ID."""
    await _get_org_or_404(db, org_id)

    stmt = select(Department).where(
        Department.hospital_id == org_id,
        Department.is_deleted.is_(False),
    )
    if is_active is not None:
        stmt = stmt.where(Department.is_active.is_(is_active))

    count_stmt = select(func.count(distinct(Department.id))).select_from(stmt.subquery())
    total = (await db.execute(count_stmt)).scalar() or 0

    offset = (page - 1) * limit
    stmt = stmt.order_by(Department.name.asc()).offset(offset).limit(limit)

    depts = (await db.execute(stmt)).scalars().all()
    total_pages = math.ceil(total / limit) if total > 0 else 0

    return DepartmentPaginatedResponse(
        items=list(depts),
        total=total,
        page=page,
        limit=limit,
        total_pages=total_pages,
    )
