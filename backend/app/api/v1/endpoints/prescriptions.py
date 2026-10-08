"""
Prescription Management REST API Endpoints.

Provides endpoints for:
- Listing prescriptions with pagination, patient filtering, status filtering
- Retrieving single prescription by ID
- Creating clinical prescriptions with line items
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
from app.models.core.patient import Patient
from app.models.core.prescription import Prescription
from app.models.core.prescription_item import PrescriptionItem
from app.models.core.medication import Medication
from app.models.security.user import User
from app.schemas.core.prescription import (
    PrescriptionCreate,
    PrescriptionPaginatedResponse,
    PrescriptionRead,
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

router = APIRouter(prefix="/prescriptions", tags=["Prescription Management"])


@router.get(
    "",
    summary="List Prescriptions",
    description="Retrieve paginated prescriptions for clinical review and pharmacy dispatch.",
)
async def list_prescriptions(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("prescription", "read"))],
    patient_id: Optional[uuid.UUID] = Query(None, description="Filter by Patient ID"),
    status: Optional[str] = Query(None, description="Filter by status (active, draft, completed, cancelled)"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
) -> dict:
    raw_user = getattr(current_user, "_user", current_user)
    if is_researcher(raw_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Researchers cannot access clinical prescriptions.",
        )

    stmt = (
        select(Prescription)
        .options(
            selectinload(Prescription.items),
            selectinload(Prescription.patient),
            selectinload(Prescription.doctor),
        )
        .where(Prescription.is_deleted == False)
    )

    if is_patient(raw_user):
        p_id = await get_patient_id_for_user(raw_user, db)
        if not p_id:
            return {"items": [], "total": 0, "page": page, "page_size": page_size, "total_pages": 0}
        stmt = stmt.where(Prescription.patient_id == p_id)
    elif (is_doctor(raw_user) or is_hospital_admin(raw_user)) and raw_user.hospital_id:
        stmt = stmt.where(Prescription.hospital_id == raw_user.hospital_id)
    elif patient_id:
        stmt = stmt.where(Prescription.patient_id == patient_id)

    if status:
        stmt = stmt.where(Prescription.status == status.lower().strip())

    count_stmt = select(func.count()).select_from(
        select(Prescription.id)
        .where(Prescription.is_deleted == False)
        .where(Prescription.patient_id == patient_id if patient_id else True)
        .where(Prescription.status == status.lower().strip() if status else True)
        .subquery()
    )
    total = (await db.execute(count_stmt)).scalar() or 0

    stmt = stmt.order_by(Prescription.prescribed_date.desc()).offset((page - 1) * page_size).limit(page_size)
    prescriptions = (await db.execute(stmt)).scalars().all()

    # Preload medications for items if any
    med_ids = [item.medication_id for rx in prescriptions for item in rx.items if item.medication_id]
    med_map = {}
    if med_ids:
        med_rows = (await db.execute(select(Medication).where(Medication.id.in_(med_ids)))).scalars().all()
        med_map = {m.id: m for m in med_rows}

    # Format items to support both backend standard and frontend table shape
    formatted_items = []
    for rx in prescriptions:
        pat_name = f"{rx.patient.first_name} {rx.patient.last_name}" if rx.patient else "Patient Record"
        doc_name = f"Dr. {rx.doctor.first_name} {rx.doctor.last_name}" if rx.doctor else "Attending Physician"
        
        first_item = rx.items[0] if rx.items else None
        med_name = "Prescribed Medication"
        dosage = "Standard dose"
        frequency = "As directed"
        instructions = ""
        refills = 0
        
        if first_item:
            med_obj = med_map.get(first_item.medication_id)
            if med_obj:
                med_name = f"{med_obj.brand_name} ({med_obj.generic_name})" if med_obj.brand_name else med_obj.generic_name
            dosage = first_item.dosage or dosage
            frequency = first_item.frequency or frequency
            instructions = first_item.instructions or ""
            refills = max(0, first_item.refills_allowed - first_item.refills_used)

        formatted_items.append({
            "id": str(rx.id),
            "prescriptionNumber": rx.prescription_number,
            "prescription_number": rx.prescription_number,
            "patientId": str(rx.patient_id),
            "patient_id": str(rx.patient_id),
            "patientName": pat_name,
            "doctorName": doc_name,
            "doctor_id": str(rx.doctor_id) if rx.doctor_id else None,
            "hospital_id": str(rx.hospital_id),
            "medication": med_name,
            "dosage": dosage,
            "frequency": frequency,
            "duration": f"{first_item.duration_days} days" if first_item and first_item.duration_days else "30 days",
            "refills": refills,
            "status": rx.status.capitalize(),
            "prescribedDate": rx.prescribed_date.isoformat(),
            "instructions": instructions,
            "notes": rx.notes,
            "created_at": rx.created_at.isoformat() if rx.created_at else None,
            "items": [
                {
                    "id": str(item.id),
                    "medication_id": str(item.medication_id),
                    "dosage": item.dosage,
                    "frequency": item.frequency,
                    "refills_allowed": item.refills_allowed,
                    "instructions": item.instructions,
                    "status": item.status,
                }
                for item in rx.items
            ],
        })

    total_pages = math.ceil(total / page_size) if total > 0 else 0
    return {
        "items": formatted_items,
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages,
    }


@router.get(
    "/{prescription_id}",
    summary="Get Prescription Details",
    description="Fetch single prescription by UUID.",
)
async def get_prescription(
    prescription_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("prescription", "read"))],
) -> dict:
    """Fetch single prescription."""
    stmt = (
        select(Prescription)
        .options(
            selectinload(Prescription.items),
            selectinload(Prescription.patient),
            selectinload(Prescription.doctor),
        )
        .where(Prescription.id == prescription_id, Prescription.is_deleted == False)
    )
    rx = (await db.execute(stmt)).scalar_one_or_none()
    if not rx:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Prescription not found")

    if rx.patient_id:
        await verify_patient_access(current_user, rx.patient_id, db)
        try:
            await log_patient_access_audit(
                db=db,
                user_id=current_user.id,
                patient_id=rx.patient_id,
                access_type="view_prescription",
                resource_id=str(rx.id),
            )
        except Exception as e:
            logger.warning(f"Failed to log patient access audit: {e}")

    return {
        "id": str(rx.id),
        "prescription_number": rx.prescription_number,
        "patient_id": str(rx.patient_id),
        "doctor_id": str(rx.doctor_id) if rx.doctor_id else None,
        "hospital_id": str(rx.hospital_id),
        "status": rx.status,
        "prescribed_date": rx.prescribed_date.isoformat(),
        "notes": rx.notes,
        "items": [
            {
                "id": str(item.id),
                "medication_id": str(item.medication_id),
                "dosage": item.dosage,
                "frequency": item.frequency,
                "refills_allowed": item.refills_allowed,
                "instructions": item.instructions,
                "status": item.status,
            }
            for item in rx.items
        ],
    }


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    summary="Create Prescription",
    description="Create a new clinical prescription with line items.",
)
async def create_prescription(
    prescription_in: PrescriptionCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("prescription", "create"))],
) -> dict:
    """Create a new prescription."""
    raw_user = getattr(current_user, "_user", current_user)
    if is_patient(raw_user) or is_researcher(raw_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Only licensed clinicians can create prescriptions.",
        )
    await verify_patient_access(raw_user, prescription_in.patient_id, db)
    if is_hospital_admin(raw_user) and raw_user.hospital_id:
        prescription_in.hospital_id = raw_user.hospital_id

    user_id = current_user.id
    rx = Prescription(
        prescription_number=prescription_in.prescription_number,
        patient_id=prescription_in.patient_id,
        encounter_id=prescription_in.encounter_id,
        doctor_id=prescription_in.doctor_id or user_id,
        hospital_id=prescription_in.hospital_id,
        prescribed_date=prescription_in.prescribed_date or datetime.now(timezone.utc),
        status=prescription_in.status,
        notes=prescription_in.notes,
        created_by=user_id,
        updated_by=user_id,
    )
    db.add(rx)
    await db.flush()

    if prescription_in.items:
        for item_in in prescription_in.items:
            p_item = PrescriptionItem(
                prescription_id=rx.id,
                medication_id=item_in.medication_id,
                dosage=item_in.dosage,
                frequency=item_in.frequency,
                route=item_in.route,
                duration_days=item_in.duration_days,
                quantity=item_in.quantity,
                refills_allowed=item_in.refills_allowed,
                instructions=item_in.instructions,
                status=item_in.status,
                created_by=user_id,
                updated_by=user_id,
            )
            db.add(p_item)

    await db.commit()
    await db.refresh(rx)

    await log_audit_event(
        db,
        user_id=user_id,
        action="create",
        resource="prescription",
        resource_id=str(rx.id),
        details={"prescription_number": rx.prescription_number, "patient_id": str(rx.patient_id)},
    )

    return {"id": str(rx.id), "prescription_number": rx.prescription_number, "status": rx.status}
