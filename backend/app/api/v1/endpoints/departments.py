"""
Department API Endpoints.

Provides hospital department CRUD operations:
- POST   /api/v1/departments          (Create Department)
- GET    /api/v1/departments          (List Departments with pagination & filtering)
- GET    /api/v1/departments/search   (Search Departments)
- GET    /api/v1/departments/{dept_id} (Get Department by ID)
- PUT    /api/v1/departments/{dept_id} (Update Department)
- DELETE /api/v1/departments/{dept_id} (Soft Delete Department)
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

from app.database import get_db
from app.models.integration import Department, Organization
from app.schemas.integration import (
    DepartmentCreate,
    DepartmentPaginatedResponse,
    DepartmentRead,
    DepartmentUpdate,
)
from app.security import RequirePermission
from app.services.audit import log_audit_event

router = APIRouter(prefix="/departments", tags=["Department Management"])


async def _get_dept_or_404(db: AsyncSession, dept_id: uuid.UUID) -> Department:
    """Helper function to load active department or raise HTTP 404."""
    stmt = select(Department).where(Department.id == dept_id, Department.is_deleted.is_(False))
    result = await db.execute(stmt)
    dept = result.scalar_one_or_none()
    if not dept:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Department with ID '{dept_id}' not found",
        )
    return dept


@router.post(
    "",
    response_model=DepartmentRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create Department",
    description="Create a new hospital department within an organization.",
)
async def create_department(
    body: DepartmentCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    _auth: Annotated[bool, Depends(RequirePermission("department", "create"))],
) -> DepartmentRead:
    """Create a new department."""
    # Verify parent organization exists
    org_stmt = select(Organization).where(
        Organization.id == body.hospital_id,
        Organization.is_deleted.is_(False),
    )
    org_obj = (await db.execute(org_stmt)).scalar_one_or_none()
    if not org_obj:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Organization with ID '{body.hospital_id}' not found",
        )

    # Check composite unique constraint (hospital_id, code)
    stmt = select(Department).where(
        Department.hospital_id == body.hospital_id,
        Department.code == body.code.upper().strip(),
        Department.is_deleted.is_(False),
    )
    existing_dept = (await db.execute(stmt)).scalar_one_or_none()
    if existing_dept:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Department with code '{body.code}' already exists in this organization",
        )

    new_dept = Department(
        hospital_id=body.hospital_id,
        name=body.name.strip(),
        code=body.code.upper().strip(),
        description=body.description,
        head_doctor_id=body.head_doctor_id,
        floor=body.floor,
        phone_extension=body.phone_extension,
        is_active=body.is_active,
    )
    db.add(new_dept)
    await log_audit_event(
        db,
        action="department.create",
        resource_type="department",
        resource_id=new_dept.id,
        module="organization",
        new_values={
            "name": new_dept.name,
            "code": new_dept.code,
            "hospital_id": str(new_dept.hospital_id),
        },
    )
    await db.commit()
    return await _get_dept_or_404(db, new_dept.id)


@router.get(
    "",
    response_model=DepartmentPaginatedResponse,
    summary="List Departments",
    description="Retrieve paginated list of departments with filtering and sorting.",
)
async def list_departments(
    db: Annotated[AsyncSession, Depends(get_db)],
    _auth: Annotated[bool, Depends(RequirePermission("department", "read"))],
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(20, ge=1, le=100, description="Items per page"),
    hospital_id: Optional[uuid.UUID] = Query(
        None, description="Filter by Organization / Hospital ID"
    ),
    is_active: Optional[bool] = Query(None, description="Filter active/inactive departments"),
    sort_by: str = Query("created_at", description="Field to sort by"),
    order: str = Query("desc", description="Sort order (asc or desc)"),
) -> DepartmentPaginatedResponse:
    """List departments with pagination, filtering, and sorting."""
    stmt = select(Department).where(Department.is_deleted.is_(False))

    if hospital_id:
        stmt = stmt.where(Department.hospital_id == hospital_id)
    if is_active is not None:
        stmt = stmt.where(Department.is_active.is_(is_active))

    count_stmt = select(func.count(distinct(Department.id))).select_from(stmt.subquery())
    total = (await db.execute(count_stmt)).scalar() or 0

    sort_col = getattr(Department, sort_by, Department.created_at)
    if order.lower() == "asc":
        stmt = stmt.order_by(sort_col.asc())
    else:
        stmt = stmt.order_by(sort_col.desc())

    offset = (page - 1) * limit
    stmt = stmt.offset(offset).limit(limit)

    depts = (await db.execute(stmt)).scalars().all()
    total_pages = math.ceil(total / limit) if total > 0 else 0

    return DepartmentPaginatedResponse(
        items=list(depts),
        total=total,
        page=page,
        limit=limit,
        total_pages=total_pages,
    )


@router.get(
    "/search",
    response_model=DepartmentPaginatedResponse,
    summary="Search Departments",
    description="Search departments by name or code query.",
)
async def search_departments(
    db: Annotated[AsyncSession, Depends(get_db)],
    _auth: Annotated[bool, Depends(RequirePermission("department", "read"))],
    q: str = Query(..., min_length=1, description="Search query term"),
    hospital_id: Optional[uuid.UUID] = Query(None, description="Filter by Organization ID"),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
) -> DepartmentPaginatedResponse:
    """Search departments by name or code term."""
    search_term = f"%{q.strip()}%"
    stmt = select(Department).where(
        Department.is_deleted.is_(False),
        (Department.name.ilike(search_term) | Department.code.ilike(search_term)),
    )
    if hospital_id:
        stmt = stmt.where(Department.hospital_id == hospital_id)

    count_stmt = select(func.count(distinct(Department.id))).select_from(stmt.subquery())
    total = (await db.execute(count_stmt)).scalar() or 0

    offset = (page - 1) * limit
    stmt = stmt.order_by(Department.created_at.desc()).offset(offset).limit(limit)

    depts = (await db.execute(stmt)).scalars().all()
    total_pages = math.ceil(total / limit) if total > 0 else 0

    return DepartmentPaginatedResponse(
        items=list(depts),
        total=total,
        page=page,
        limit=limit,
        total_pages=total_pages,
    )


@router.get(
    "/{dept_id}",
    response_model=DepartmentRead,
    summary="Get Department",
    description="Get detailed department profile by UUID.",
)
async def get_department(
    dept_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    _auth: Annotated[bool, Depends(RequirePermission("department", "read"))],
) -> DepartmentRead:
    """Get single department profile by ID."""
    return await _get_dept_or_404(db, dept_id)


@router.put(
    "/{dept_id}",
    response_model=DepartmentRead,
    summary="Update Department",
    description="Update department details.",
)
async def update_department(
    dept_id: uuid.UUID,
    body: DepartmentUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
    _auth: Annotated[bool, Depends(RequirePermission("department", "update"))],
) -> DepartmentRead:
    """Update department attributes."""
    dept = await _get_dept_or_404(db, dept_id)

    target_hospital_id = body.hospital_id or dept.hospital_id
    if body.code and (body.code.upper().strip() != dept.code or body.hospital_id is not None):
        stmt = select(Department).where(
            Department.hospital_id == target_hospital_id,
            Department.code == body.code.upper().strip(),
            Department.id != dept_id,
            Department.is_deleted.is_(False),
        )
        conflict = (await db.execute(stmt)).scalar_one_or_none()
        if conflict:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Department code '{body.code}' is already in use in this organization",
            )
        dept.code = body.code.upper().strip()

    if body.hospital_id is not None:
        dept.hospital_id = body.hospital_id
    if body.name is not None:
        dept.name = body.name.strip()
    if body.description is not None:
        dept.description = body.description
    if body.head_doctor_id is not None:
        dept.head_doctor_id = body.head_doctor_id
    if body.floor is not None:
        dept.floor = body.floor
    if body.phone_extension is not None:
        dept.phone_extension = body.phone_extension
    if body.is_active is not None:
        dept.is_active = body.is_active

    dept.updated_at = datetime.now(timezone.utc)
    await db.commit()
    return await _get_dept_or_404(db, dept_id)


@router.delete(
    "/{dept_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete Department",
    description="Soft-delete a department.",
)
async def delete_department(
    dept_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    _auth: Annotated[bool, Depends(RequirePermission("department", "delete"))],
) -> Response:
    """Soft-delete department record."""
    dept = await _get_dept_or_404(db, dept_id)
    dept.is_deleted = True
    dept.deleted_at = datetime.now(timezone.utc)
    await db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
