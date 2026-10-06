"""
Pharmacy & Medication Management REST API Endpoints.

Provides endpoints for:
- Medication Catalog & Category CRUD
- Inventory Reference Tracking
- Prescription & MedicationDispense CRUD (Support: Dispensed, Pending, Cancelled)
- Dispense Status Change Audit History
- Medication Administration Records (MAR) (Time, Administered By, Dose, Status)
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
from app.models.core.dispense_history import DispenseHistory
from app.models.core.inventory_reference import InventoryReference
from app.models.core.medication import Medication
from app.models.core.medication_administration import MedicationAdministration
from app.models.core.medication_category import MedicationCategory
from app.models.core.medication_dispense import MedicationDispense
from app.models.security.user import User
from app.schemas.core.dispense_history import DispenseHistoryRead
from app.schemas.core.inventory_reference import (
    InventoryReferenceCreate,
    InventoryReferencePaginatedResponse,
    InventoryReferenceRead,
)
from app.schemas.core.medication import (
    MedicationCreate,
    MedicationPaginatedResponse,
    MedicationRead,
    MedicationUpdate,
)
from app.schemas.core.medication_administration import (
    MedicationAdministrationCreate,
    MedicationAdministrationPaginatedResponse,
    MedicationAdministrationRead,
    MedicationAdministrationUpdate,
)
from app.schemas.core.medication_category import (
    MedicationCategoryCreate,
    MedicationCategoryPaginatedResponse,
    MedicationCategoryRead,
)
from app.schemas.core.medication_dispense import (
    MedicationDispenseCreate,
    MedicationDispensePaginatedResponse,
    MedicationDispenseRead,
    MedicationDispenseUpdate,
)
from app.security import RequirePermission, get_current_active_user
from app.services.audit import log_audit_event, log_patient_access_audit

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/pharmacy", tags=["Pharmacy & Medication Management"])


# ── 1. Medication Catalog CRUD ────────────────────────────────────────────────

@router.post(
    "/medications",
    response_model=MedicationRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create Medication Catalog Entry",
    description="Add a new medication definition to the pharmacy catalog.",
)
async def create_medication(
    med_in: MedicationCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("medication", "create"))],
) -> Medication:
    """Create medication catalog item."""
    user_id = current_user.id
    med = Medication(
        code=med_in.code,
        generic_name=med_in.generic_name,
        brand_name=med_in.brand_name,
        category_id=med_in.category_id,
        form=med_in.form,
        strength=med_in.strength,
        manufacturer=med_in.manufacturer,
        rxnorm_code=med_in.rxnorm_code,
        is_controlled=med_in.is_controlled,
        controlled_substance_schedule=med_in.controlled_substance_schedule,
        is_active=med_in.is_active,
        created_by=user_id,
        updated_by=user_id,
    )
    db.add(med)
    await db.commit()
    await db.refresh(med)

    await log_audit_event(
        db,
        user_id=user_id,
        action="create",
        resource="medication",
        resource_id=str(med.id),
        details={"code": med.code, "name": med.name},
    )
    return med


@router.get(
    "/medications",
    response_model=MedicationPaginatedResponse,
    summary="List Medication Catalog",
    description="Search and filter medications in pharmacy catalog.",
)
async def list_medications(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("medication", "read"))],
    category_id: Optional[uuid.UUID] = Query(None),
    is_active: Optional[bool] = Query(None),
    search: Optional[str] = Query(None, description="Search by name, code, generic_name, or rxnorm_code"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
) -> dict:
    """List medications."""
    stmt = select(Medication).where(Medication.is_deleted == False)
    if category_id:
        stmt = stmt.where(Medication.category_id == category_id)
    if is_active is not None:
        stmt = stmt.where(Medication.is_active == is_active)
    if search:
        s = f"%{search.strip()}%"
        stmt = stmt.where(
            Medication.generic_name.ilike(s)
            | Medication.brand_name.ilike(s)
            | Medication.code.ilike(s)
            | Medication.rxnorm_code.ilike(s)
        )

    count_stmt = select(func.count()).select_from(stmt.subquery())
    total = (await db.execute(count_stmt)).scalar_one()

    stmt = stmt.order_by(Medication.generic_name.asc()).offset((page - 1) * page_size).limit(page_size)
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
    "/medications/{medication_id}",
    response_model=MedicationRead,
    summary="Get Medication Details",
    description="Fetch a medication by ID.",
)
async def get_medication(
    medication_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("medication", "read"))],
) -> Medication:
    """Get medication by ID."""
    stmt = select(Medication).where(Medication.id == medication_id, Medication.is_deleted == False)
    med = (await db.execute(stmt)).scalar_one_or_none()
    if not med:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Medication not found")
    return med


# ── 2. Prescriptions / Medication Dispense CRUD ────────────────────────────────

@router.post(
    "/dispenses",
    response_model=MedicationDispenseRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create Medication Dispense / Prescription",
    description="Create a prescription or medication dispense record.",
)
async def create_medication_dispense(
    dispense_in: MedicationDispenseCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("medication", "create"))],
) -> MedicationDispense:
    """Create medication dispense record."""
    user_id = current_user.id
    dispense = MedicationDispense(
        dispense_number=dispense_in.dispense_number,
        pharmacy_id=dispense_in.pharmacy_id,
        patient_id=dispense_in.patient_id,
        encounter_id=dispense_in.encounter_id,
        medication_id=dispense_in.medication_id,
        inventory_ref_id=dispense_in.inventory_ref_id,
        prescriber_id=dispense_in.prescriber_id or user_id,
        dispenser_id=dispense_in.dispenser_id,
        status=dispense_in.status,
        quantity=dispense_in.quantity,
        days_supply=dispense_in.days_supply,
        dosage_instruction=dispense_in.dosage_instruction,
        prepared_at=dispense_in.prepared_at,
        handover_at=dispense_in.handover_at,
        notes=dispense_in.notes,
        created_by=user_id,
        updated_by=user_id,
    )
    db.add(dispense)
    await db.commit()
    await db.refresh(dispense)

    # Initial history log
    history = DispenseHistory(
        dispense_id=dispense.id,
        previous_status=None,
        new_status=dispense.status,
        changed_by_id=user_id,
        notes="Initial dispense creation",
        created_by=user_id,
        updated_by=user_id,
    )
    db.add(history)
    await db.commit()

    await log_audit_event(
        db,
        user_id=user_id,
        action="create",
        resource="medication_dispense",
        resource_id=str(dispense.id),
        details={"dispense_number": dispense.dispense_number, "status": dispense.status},
    )
    return dispense


@router.get(
    "/dispenses",
    response_model=MedicationDispensePaginatedResponse,
    summary="List Medication Dispenses / Prescriptions",
    description="Query prescriptions and dispenses by patient, status (Pending, Dispensed, Cancelled), or pharmacy.",
)
async def list_medication_dispenses(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("medication", "read"))],
    patient_id: Optional[uuid.UUID] = Query(None, description="Filter by Patient ID"),
    pharmacy_id: Optional[uuid.UUID] = Query(None, description="Filter by Pharmacy ID"),
    status: Optional[str] = Query(None, description="Filter by status e.g. pending, dispensed, cancelled"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
) -> dict:
    """List medication dispenses."""
    stmt = select(MedicationDispense).where(MedicationDispense.is_deleted == False)
    if patient_id:
        stmt = stmt.where(MedicationDispense.patient_id == patient_id)
    if pharmacy_id:
        stmt = stmt.where(MedicationDispense.pharmacy_id == pharmacy_id)
    if status:
        stmt = stmt.where(MedicationDispense.status == status.lower().strip())

    count_stmt = select(func.count()).select_from(stmt.subquery())
    total = (await db.execute(count_stmt)).scalar_one()

    stmt = stmt.order_by(MedicationDispense.created_at.desc()).offset((page - 1) * page_size).limit(page_size)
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
    "/dispenses/{dispense_id}",
    response_model=MedicationDispenseRead,
    summary="Get Medication Dispense Details",
    description="Get details of a dispense / prescription by ID.",
)
async def get_medication_dispense(
    dispense_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("medication", "read"))],
) -> MedicationDispense:
    """Get medication dispense by ID."""
    stmt = select(MedicationDispense).where(MedicationDispense.id == dispense_id, MedicationDispense.is_deleted == False)
    dispense = (await db.execute(stmt)).scalar_one_or_none()
    if not dispense:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Medication dispense not found")

    if dispense.patient_id:
        try:
            await log_patient_access_audit(
                db=db,
                user_id=current_user.id,
                patient_id=dispense.patient_id,
                action="pharmacy.dispense.read",
                details={"dispense_id": str(dispense.id), "status": dispense.status},
            )
        except Exception as exc:
            logger.debug("Pharmacy dispense access audit notice: %s", exc)

    return dispense


@router.put(
    "/dispenses/{dispense_id}",
    response_model=MedicationDispenseRead,
    summary="Update Medication Dispense Status",
    description="Update dispense status (e.g. pending -> dispensed -> cancelled).",
)
async def update_medication_dispense(
    dispense_id: uuid.UUID,
    dispense_in: MedicationDispenseUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("medication", "update"))],
) -> MedicationDispense:
    """Update medication dispense status."""
    user_id = current_user.id
    stmt = select(MedicationDispense).where(MedicationDispense.id == dispense_id, MedicationDispense.is_deleted == False)
    dispense = (await db.execute(stmt)).scalar_one_or_none()
    if not dispense:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Medication dispense not found")

    old_status = dispense.status
    update_data = dispense_in.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(dispense, field, value)
    dispense.updated_by = user_id
    dispense.updated_at = datetime.now(timezone.utc)

    await db.commit()
    await db.refresh(dispense)

    # Log status change in DispenseHistory
    if "status" in update_data and update_data["status"] != old_status:
        history = DispenseHistory(
            dispense_id=dispense.id,
            previous_status=old_status,
            new_status=dispense.status,
            changed_by_id=user_id,
            notes=f"Status transition from {old_status} to {dispense.status}",
            created_by=user_id,
            updated_by=user_id,
        )
        db.add(history)
        await db.commit()

    await log_audit_event(
        db,
        user_id=user_id,
        action="update",
        resource="medication_dispense",
        resource_id=str(dispense.id),
        details={"previous_status": old_status, "new_status": dispense.status},
    )
    return dispense


@router.get(
    "/dispenses/{dispense_id}/history",
    response_model=list[DispenseHistoryRead],
    summary="Get Dispense Audit History",
    description="Get status transition history for a prescription dispense.",
)
async def get_dispense_history(
    dispense_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("medication", "read"))],
) -> list[DispenseHistory]:
    """Get dispense audit history."""
    stmt = select(DispenseHistory).where(DispenseHistory.dispense_id == dispense_id).order_by(DispenseHistory.created_at.asc())
    history = (await db.execute(stmt)).scalars().all()
    return list(history)


# ── 3. Medication Administration Records (MAR) ───────────────────────────────────

@router.post(
    "/administrations",
    response_model=MedicationAdministrationRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create Medication Administration Record (MAR)",
    description="Log dose administration time, dose given, and administering practitioner.",
)
async def create_medication_administration(
    admin_in: MedicationAdministrationCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("medication", "create"))],
) -> MedicationAdministration:
    """Create MAR record."""
    user_id = current_user.id
    admin = MedicationAdministration(
        patient_id=admin_in.patient_id,
        encounter_id=admin_in.encounter_id,
        dispense_id=admin_in.dispense_id,
        medication_id=admin_in.medication_id,
        administered_by_id=admin_in.administered_by_id or user_id,
        administration_time=admin_in.administration_time,
        dose=admin_in.dose,
        unit=admin_in.unit,
        route=admin_in.route,
        status=admin_in.status,
        reason_not_given=admin_in.reason_not_given,
        notes=admin_in.notes,
        created_by=user_id,
        updated_by=user_id,
    )
    db.add(admin)
    await db.commit()
    await db.refresh(admin)

    await log_audit_event(
        db,
        user_id=user_id,
        action="create",
        resource="medication_administration",
        resource_id=str(admin.id),
        details={"patient_id": str(admin.patient_id), "dose": admin.dose, "status": admin.status},
    )
    return admin


@router.get(
    "/administrations",
    response_model=MedicationAdministrationPaginatedResponse,
    summary="List Medication Administration Records (MAR)",
    description="Query MAR records by patient, encounter, or status.",
)
async def list_medication_administrations(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("medication", "read"))],
    patient_id: Optional[uuid.UUID] = Query(None, description="Filter by Patient ID"),
    encounter_id: Optional[uuid.UUID] = Query(None, description="Filter by Encounter ID"),
    status: Optional[str] = Query(None, description="Filter by status e.g. given, refused, withheld"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
) -> dict:
    """List MAR records."""
    stmt = select(MedicationAdministration).where(MedicationAdministration.is_deleted == False)
    if patient_id:
        stmt = stmt.where(MedicationAdministration.patient_id == patient_id)
    if encounter_id:
        stmt = stmt.where(MedicationAdministration.encounter_id == encounter_id)
    if status:
        stmt = stmt.where(MedicationAdministration.status == status.lower().strip())

    count_stmt = select(func.count()).select_from(stmt.subquery())
    total = (await db.execute(count_stmt)).scalar_one()

    stmt = (
        stmt.order_by(MedicationAdministration.administration_time.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    items = (await db.execute(stmt)).scalars().all()

    total_pages = math.ceil(total / page_size) if total > 0 else 0
    return {
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages,
    }
