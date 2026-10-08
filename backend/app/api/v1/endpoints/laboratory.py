"""
Laboratory Management REST API Endpoints.

Provides endpoints for:
- Laboratory Facilities, Departments, Categories, and Tests Catalog CRUD
- Laboratory Orders & Order Items CRUD
- Laboratory Results, Result Items, and Critical Values CRUD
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
from app.models.core.critical_value import CriticalValue
from app.models.core.lab_result import LabResult
from app.models.core.lab_result_item import LabResultItem
from app.models.core.laboratory import Laboratory
from app.models.core.laboratory_category import LaboratoryCategory
from app.models.core.laboratory_department import LaboratoryDepartment
from app.models.core.laboratory_order import LaboratoryOrder
from app.models.core.laboratory_order_item import LaboratoryOrderItem
from app.models.core.laboratory_test import LaboratoryTest
from app.models.security.user import User
from app.schemas.core.critical_value import (
    CriticalValueCreate,
    CriticalValueRead,
)
from app.schemas.core.lab_result import (
    LabResultCreate,
    LabResultPaginatedResponse,
    LabResultRead,
    LabResultUpdate,
)
from app.schemas.core.laboratory import (
    LaboratoryCreate,
    LaboratoryPaginatedResponse,
    LaboratoryRead,
    LaboratoryUpdate,
)
from app.schemas.core.laboratory_category import (
    LaboratoryCategoryCreate,
    LaboratoryCategoryPaginatedResponse,
    LaboratoryCategoryRead,
    LaboratoryCategoryUpdate,
)
from app.schemas.core.laboratory_department import (
    LaboratoryDepartmentCreate,
    LaboratoryDepartmentPaginatedResponse,
    LaboratoryDepartmentRead,
    LaboratoryDepartmentUpdate,
)
from app.schemas.core.laboratory_order import (
    LaboratoryOrderCreate,
    LaboratoryOrderPaginatedResponse,
    LaboratoryOrderRead,
    LaboratoryOrderUpdate,
)
from app.schemas.core.laboratory_test import (
    LaboratoryTestCreate,
    LaboratoryTestPaginatedResponse,
    LaboratoryTestRead,
    LaboratoryTestUpdate,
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

router = APIRouter(prefix="/laboratory", tags=["Laboratory Management"])


# ── 1. Laboratory Facilities CRUD ─────────────────────────────────────────────

@router.post(
    "/facilities",
    response_model=LaboratoryRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create Laboratory Facility",
    description="Register a new laboratory facility.",
)
async def create_laboratory_facility(
    lab_in: LaboratoryCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("laboratory", "create"))],
) -> Laboratory:
    """Create laboratory facility."""
    user_id = current_user.id
    lab = Laboratory(
        hospital_id=lab_in.hospital_id,
        name=lab_in.name,
        code=lab_in.code,
        license_number=lab_in.license_number,
        accreditation_details=lab_in.accreditation_details,
        address=lab_in.address,
        phone=lab_in.phone,
        email=lab_in.email,
        is_active=lab_in.is_active,
        created_by=user_id,
        updated_by=user_id,
    )
    db.add(lab)
    await db.commit()
    await db.refresh(lab)

    await log_audit_event(
        db,
        user_id=user_id,
        action="create",
        resource="laboratory",
        resource_id=str(lab.id),
        details={"code": lab.code, "name": lab.name},
    )
    return lab


@router.get(
    "/facilities",
    response_model=LaboratoryPaginatedResponse,
    summary="List Laboratory Facilities",
    description="Search and filter laboratory facilities with pagination.",
)
async def list_laboratory_facilities(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("laboratory", "read"))],
    hospital_id: Optional[uuid.UUID] = Query(None, description="Filter by Hospital ID"),
    is_active: Optional[bool] = Query(None, description="Filter by active status"),
    search: Optional[str] = Query(None, description="Search name or code"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
) -> dict:
    """List laboratory facilities."""
    stmt = select(Laboratory).where(Laboratory.is_deleted == False)

    if hospital_id:
        stmt = stmt.where(Laboratory.hospital_id == hospital_id)
    if is_active is not None:
        stmt = stmt.where(Laboratory.is_active == is_active)
    if search:
        s = f"%{search.strip()}%"
        stmt = stmt.where(Laboratory.name.ilike(s) | Laboratory.code.ilike(s))

    count_stmt = select(func.count()).select_from(stmt.subquery())
    total = (await db.execute(count_stmt)).scalar_one()

    stmt = stmt.order_by(Laboratory.name.asc()).offset((page - 1) * page_size).limit(page_size)
    items = (await db.execute(stmt)).scalars().all()

    total_pages = math.ceil(total / page_size) if total > 0 else 0
    return {
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages,
    }


@router.get(
    "/facilities/{lab_id}",
    response_model=LaboratoryRead,
    summary="Get Laboratory Facility",
    description="Get details of a laboratory facility by ID.",
)
async def get_laboratory_facility(
    lab_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("laboratory", "read"))],
) -> Laboratory:
    """Get laboratory facility by ID."""
    stmt = select(Laboratory).where(Laboratory.id == lab_id, Laboratory.is_deleted == False)
    lab = (await db.execute(stmt)).scalar_one_or_none()
    if not lab:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Laboratory facility not found")
    return lab


# ── 2. Laboratory Departments & Tests Catalog ───────────────────────────────────

@router.post(
    "/tests",
    response_model=LaboratoryTestRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create Laboratory Test Catalog Entry",
    description="Add a test definition to the laboratory catalog.",
)
async def create_laboratory_test(
    test_in: LaboratoryTestCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("laboratory", "create"))],
) -> LaboratoryTest:
    """Create laboratory test catalog item."""
    user_id = current_user.id
    test_item = LaboratoryTest(
        code=test_in.code,
        name=test_in.name,
        category_id=test_in.category_id,
        department_id=test_in.department_id,
        loinc_code=test_in.loinc_code,
        specimen_type=test_in.specimen_type,
        reference_range=test_in.reference_range,
        unit=test_in.unit,
        description=test_in.description,
        is_active=test_in.is_active,
        created_by=user_id,
        updated_by=user_id,
    )
    db.add(test_item)
    await db.commit()
    await db.refresh(test_item)
    return test_item


@router.get(
    "/tests",
    response_model=LaboratoryTestPaginatedResponse,
    summary="List Laboratory Test Catalog",
    description="Query test definitions catalog.",
)
async def list_laboratory_tests(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("laboratory", "read"))],
    category_id: Optional[uuid.UUID] = Query(None),
    department_id: Optional[uuid.UUID] = Query(None),
    search: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
) -> dict:
    """List test catalog items."""
    stmt = select(LaboratoryTest).where(LaboratoryTest.is_deleted == False)
    if category_id:
        stmt = stmt.where(LaboratoryTest.category_id == category_id)
    if department_id:
        stmt = stmt.where(LaboratoryTest.department_id == department_id)
    if search:
        s = f"%{search.strip()}%"
        stmt = stmt.where(
            LaboratoryTest.name.ilike(s) | LaboratoryTest.code.ilike(s) | LaboratoryTest.loinc_code.ilike(s)
        )

    count_stmt = select(func.count()).select_from(stmt.subquery())
    total = (await db.execute(count_stmt)).scalar_one()

    stmt = stmt.order_by(LaboratoryTest.name.asc()).offset((page - 1) * page_size).limit(page_size)
    items = (await db.execute(stmt)).scalars().all()

    total_pages = math.ceil(total / page_size) if total > 0 else 0
    return {
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages,
    }


# ── 3. Laboratory Orders ─────────────────────────────────────────────────────

@router.post(
    "/orders",
    response_model=LaboratoryOrderRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create Laboratory Order",
    description="Create a new laboratory order for a patient.",
)
async def create_laboratory_order(
    order_in: LaboratoryOrderCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("laboratory", "create"))],
) -> LaboratoryOrder:
    """Create laboratory order."""
    raw_user = getattr(current_user, "_user", current_user)
    if is_researcher(raw_user) or is_patient(raw_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Only clinical providers and administrators can create laboratory orders.",
        )
    await verify_patient_access(current_user, order_in.patient_id, db)

    user_id = current_user.id
    order = LaboratoryOrder(
        order_number=order_in.order_number,
        patient_id=order_in.patient_id,
        encounter_id=order_in.encounter_id,
        ordering_doctor_id=order_in.ordering_doctor_id or user_id,
        laboratory_id=order_in.laboratory_id,
        status=order_in.status,
        priority=order_in.priority,
        ordered_at=order_in.ordered_at,
        clinical_notes=order_in.clinical_notes,
        created_by=user_id,
        updated_by=user_id,
    )
    db.add(order)
    await db.commit()
    await db.refresh(order)

    await log_audit_event(
        db,
        user_id=user_id,
        action="create",
        resource="laboratory_order",
        resource_id=str(order.id),
        details={"order_number": order.order_number, "patient_id": str(order.patient_id)},
    )
    return order


@router.get(
    "/orders",
    response_model=LaboratoryOrderPaginatedResponse,
    summary="List Laboratory Orders",
    description="Filter laboratory orders by patient, status, priority, and date range.",
)
async def list_laboratory_orders(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("laboratory", "read"))],
    patient_id: Optional[uuid.UUID] = Query(None, description="Filter by Patient ID"),
    encounter_id: Optional[uuid.UUID] = Query(None, description="Filter by Encounter ID"),
    status: Optional[str] = Query(None, description="Filter by status"),
    priority: Optional[str] = Query(None, description="Filter by priority"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
) -> dict:
    """List laboratory orders."""
    raw_user = getattr(current_user, "_user", current_user)
    if is_researcher(raw_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Researchers cannot access clinical laboratory orders.",
        )

    stmt = select(LaboratoryOrder).options(selectinload(LaboratoryOrder.items)).where(LaboratoryOrder.is_deleted == False)

    if is_patient(raw_user):
        p_id = await get_patient_id_for_user(raw_user, db)
        if not p_id:
            return {"items": [], "total": 0, "page": page, "page_size": page_size, "total_pages": 0}
        stmt = stmt.where(LaboratoryOrder.patient_id == p_id)
    elif (is_doctor(raw_user) or is_hospital_admin(raw_user)) and getattr(raw_user, "hospital_id", None):
        from app.models.core.patient import Patient
        stmt = stmt.join(Patient, LaboratoryOrder.patient_id == Patient.id).where(Patient.hospital_id == raw_user.hospital_id)
        if patient_id:
            stmt = stmt.where(LaboratoryOrder.patient_id == patient_id)
    elif patient_id:
        stmt = stmt.where(LaboratoryOrder.patient_id == patient_id)

    if encounter_id:
        stmt = stmt.where(LaboratoryOrder.encounter_id == encounter_id)
    if status:
        stmt = stmt.where(LaboratoryOrder.status == status.lower().strip())
    if priority:
        stmt = stmt.where(LaboratoryOrder.priority == priority.lower().strip())

    count_stmt = select(func.count()).select_from(stmt.subquery())
    total = (await db.execute(count_stmt)).scalar() or 0

    stmt = stmt.order_by(LaboratoryOrder.ordered_at.desc()).offset((page - 1) * page_size).limit(page_size)
    items = (await db.execute(stmt)).scalars().all()

    total_pages = math.ceil(total / page_size) if total > 0 else 0
    return {
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages,
    }


@router.get(
    "/orders/{order_id}",
    response_model=LaboratoryOrderRead,
    summary="Get Laboratory Order Details",
    description="Fetch a laboratory order by ID.",
)
async def get_laboratory_order(
    order_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("laboratory", "read"))],
) -> LaboratoryOrder:
    """Get laboratory order by ID."""
    raw_user = getattr(current_user, "_user", current_user)
    if is_researcher(raw_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Researchers cannot access clinical laboratory orders.",
        )

    stmt = (
        select(LaboratoryOrder)
        .options(selectinload(LaboratoryOrder.items))
        .where(LaboratoryOrder.id == order_id, LaboratoryOrder.is_deleted == False)
    )
    order = (await db.execute(stmt)).scalar_one_or_none()
    if not order:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Laboratory order not found")

    if order.patient_id:
        await verify_patient_access(current_user, order.patient_id, db)
        try:
            await log_patient_access_audit(
                db=db,
                user_id=current_user.id,
                patient_id=order.patient_id,
                action="laboratory.order.read",
                details={"order_id": str(order.id), "order_number": order.order_number},
            )
        except Exception as exc:
            logger.debug("Laboratory order access audit notice: %s", exc)

    return order


@router.put(
    "/orders/{order_id}",
    response_model=LaboratoryOrderRead,
    summary="Update Laboratory Order Status",
    description="Update laboratory order details or status.",
)
async def update_laboratory_order(
    order_id: uuid.UUID,
    order_in: LaboratoryOrderUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("laboratory", "update"))],
) -> LaboratoryOrder:
    """Update laboratory order."""
    raw_user = getattr(current_user, "_user", current_user)
    if is_researcher(raw_user) or is_patient(raw_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Only clinical providers and administrators can update laboratory orders.",
        )

    stmt = select(LaboratoryOrder).where(LaboratoryOrder.id == order_id, LaboratoryOrder.is_deleted == False)
    order = (await db.execute(stmt)).scalar_one_or_none()
    if not order:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Laboratory order not found")

    if order.patient_id:
        await verify_patient_access(current_user, order.patient_id, db)

    user_id = current_user.id
    update_data = order_in.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(order, field, value)
    order.updated_by = user_id
    order.updated_at = datetime.now(timezone.utc)

    await db.commit()
    await db.refresh(order)

    await log_audit_event(
        db,
        user_id=user_id,
        action="update",
        resource="laboratory_order",
        resource_id=str(order.id),
        details={"status": order.status},
    )
    return order


# ── 4. Laboratory Results & Critical Values ───────────────────────────────────

@router.post(
    "/results",
    response_model=LabResultRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create Laboratory Result",
    description="Record a laboratory result for an order.",
)
async def create_laboratory_result(
    result_in: LabResultCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("laboratory", "create"))],
) -> LabResult:
    """Create laboratory result."""
    raw_user = getattr(current_user, "_user", current_user)
    if is_researcher(raw_user) or is_patient(raw_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Only clinical providers and administrators can create laboratory results.",
        )
    await verify_patient_access(current_user, result_in.patient_id, db)

    user_id = current_user.id
    result = LabResult(
        result_number=result_in.result_number,
        order_id=result_in.order_id,
        patient_id=result_in.patient_id,
        performed_by_id=result_in.performed_by_id or user_id,
        verified_by_id=result_in.verified_by_id,
        status=result_in.status,
        result_date=result_in.result_date,
        verified_at=result_in.verified_at,
        notes=result_in.notes,
        created_by=user_id,
        updated_by=user_id,
    )
    db.add(result)
    await db.commit()
    await db.refresh(result)

    await log_audit_event(
        db,
        user_id=user_id,
        action="create",
        resource="lab_result",
        resource_id=str(result.id),
        details={"result_number": result.result_number, "order_id": str(result.order_id)},
    )
    return result


@router.get(
    "/results",
    response_model=LabResultPaginatedResponse,
    summary="List Laboratory Results",
    description="List laboratory results with pagination and filtering.",
)
async def list_laboratory_results(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("laboratory", "read"))],
    patient_id: Optional[uuid.UUID] = Query(None, description="Filter by Patient ID"),
    order_id: Optional[uuid.UUID] = Query(None, description="Filter by Order ID"),
    status: Optional[str] = Query(None, description="Filter by status"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
) -> dict:
    """List laboratory results."""
    raw_user = getattr(current_user, "_user", current_user)
    if is_researcher(raw_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Researchers cannot access clinical laboratory results.",
        )

    stmt = (
        select(LabResult)
        .options(
            selectinload(LabResult.items).selectinload(LabResultItem.reference_ranges),
            selectinload(LabResult.attachments),
            selectinload(LabResult.critical_values),
            selectinload(LabResult.verifications),
        )
        .where(LabResult.is_deleted == False)
    )

    if is_patient(raw_user):
        p_id = await get_patient_id_for_user(raw_user, db)
        if not p_id:
            return {"items": [], "total": 0, "page": page, "page_size": page_size, "total_pages": 0}
        stmt = stmt.where(LabResult.patient_id == p_id)
    elif (is_doctor(raw_user) or is_hospital_admin(raw_user)) and getattr(raw_user, "hospital_id", None):
        from app.models.core.patient import Patient
        stmt = stmt.join(Patient, LabResult.patient_id == Patient.id).where(Patient.hospital_id == raw_user.hospital_id)
        if patient_id:
            stmt = stmt.where(LabResult.patient_id == patient_id)
    elif patient_id:
        stmt = stmt.where(LabResult.patient_id == patient_id)

    if order_id:
        stmt = stmt.where(LabResult.order_id == order_id)
    if status:
        stmt = stmt.where(LabResult.status == status.lower().strip())

    count_stmt = select(func.count()).select_from(stmt.subquery())
    total = (await db.execute(count_stmt)).scalar() or 0

    stmt = stmt.order_by(LabResult.result_date.desc()).offset((page - 1) * page_size).limit(page_size)
    items = (await db.execute(stmt)).scalars().all()

    total_pages = math.ceil(total / page_size) if total > 0 else 0
    return {
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages,
    }


@router.get(
    "/results/{result_id}",
    response_model=LabResultRead,
    summary="Get Laboratory Result Details",
    description="Get details of a laboratory result by ID.",
)
async def get_laboratory_result(
    result_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("laboratory", "read"))],
) -> LabResult:
    """Get laboratory result by ID."""
    raw_user = getattr(current_user, "_user", current_user)
    if is_researcher(raw_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Researchers cannot access clinical laboratory results.",
        )

    stmt = (
        select(LabResult)
        .options(
            selectinload(LabResult.items).selectinload(LabResultItem.reference_ranges),
            selectinload(LabResult.attachments),
            selectinload(LabResult.critical_values),
            selectinload(LabResult.verifications),
        )
        .where(LabResult.id == result_id, LabResult.is_deleted == False)
    )
    result = (await db.execute(stmt)).scalar_one_or_none()
    if not result:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Laboratory result not found")

    if result.patient_id:
        await verify_patient_access(current_user, result.patient_id, db)
        try:
            await log_patient_access_audit(
                db=db,
                user_id=current_user.id,
                patient_id=result.patient_id,
                action="laboratory.result.read",
                details={"result_id": str(result.id), "result_number": result.result_number},
            )
        except Exception as exc:
            logger.debug("Laboratory result access audit notice: %s", exc)

    return result


@router.post(
    "/critical-values",
    response_model=CriticalValueRead,
    status_code=status.HTTP_201_CREATED,
    summary="Record Critical Lab Value Notification",
    description="Log a critical laboratory result value notification.",
)
async def record_critical_value(
    cv_in: CriticalValueCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("laboratory", "create"))],
) -> CriticalValue:
    """Record critical value alert."""
    raw_user = getattr(current_user, "_user", current_user)
    if is_researcher(raw_user) or is_patient(raw_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Only clinical providers and administrators can record critical values.",
        )
    await verify_patient_access(current_user, cv_in.patient_id, db)

    user_id = current_user.id
    cv = CriticalValue(
        result_item_id=cv_in.result_item_id,
        patient_id=cv_in.patient_id,
        notified_doctor_id=cv_in.notified_doctor_id,
        notified_by_id=cv_in.notified_by_id or user_id,
        critical_value=cv_in.critical_value,
        reference_range=cv_in.reference_range,
        notified_at=cv_in.notified_at,
        acknowledgement_status=cv_in.acknowledgement_status,
        notes=cv_in.notes,
        created_by=user_id,
        updated_by=user_id,
    )
    db.add(cv)
    await db.commit()
    await db.refresh(cv)

    await log_audit_event(
        db,
        user_id=user_id,
        action="create",
        resource="critical_value",
        resource_id=str(cv.id),
        details={"critical_value": cv.critical_value, "patient_id": str(cv.patient_id)},
    )
    return cv
