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
from app.models.core.soap_note import SOAPNote
from app.models.security.user import User
from app.schemas.core.encounter import (
    EncounterCreate,
    EncounterPaginatedResponse,
    EncounterRead,
    EncounterUpdate,
)
from app.schemas.core.soap_note import SOAPNoteCreate, SOAPNoteRead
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

router = APIRouter(prefix="/encounters", tags=["Encounter Management"])


def _to_encounter_read(encounter: Encounter) -> EncounterRead:
    patient_name = None
    if getattr(encounter, "patient", None):
        patient_name = f"{encounter.patient.first_name} {encounter.patient.last_name}".strip()
    doctor_name = None
    if getattr(encounter, "doctor", None):
        doctor_name = f"Dr. {encounter.doctor.first_name} {encounter.doctor.last_name}".strip()
    hospital_name = None
    if getattr(encounter, "hospital", None):
        hospital_name = encounter.hospital.name

    soap_list = []
    if getattr(encounter, "soap_notes", None):
        for s in encounter.soap_notes:
            soap_list.append(
                SOAPNoteRead(
                    id=s.id,
                    created_at=s.created_at,
                    updated_at=s.updated_at,
                    created_by=s.created_by,
                    updated_by=s.updated_by,
                    is_deleted=s.is_deleted,
                    medical_record_id=s.medical_record_id,
                    clinical_note_id=s.clinical_note_id,
                    encounter_id=s.encounter_id,
                    patient_id=s.patient_id,
                    author_id=s.author_id,
                    subjective=s.subjective,
                    objective=s.objective,
                    assessment=s.assessment,
                    plan=s.plan,
                    author_name=doctor_name,
                    patient_name=patient_name,
                )
            )

    return EncounterRead(
        id=encounter.id,
        created_at=encounter.created_at,
        updated_at=encounter.updated_at,
        created_by=encounter.created_by,
        updated_by=encounter.updated_by,
        is_deleted=encounter.is_deleted,
        patient_id=encounter.patient_id,
        hospital_id=encounter.hospital_id,
        doctor_id=encounter.doctor_id,
        department_id=encounter.department_id,
        visit_id=encounter.visit_id,
        visit_type_id=encounter.visit_type_id,
        status_id=encounter.status_id,
        encounter_type=encounter.encounter_type,
        status=encounter.status,
        priority=encounter.priority,
        admission_date=encounter.admission_date,
        discharge_date=encounter.discharge_date,
        chief_complaint=encounter.chief_complaint,
        discharge_summary=encounter.discharge_summary,
        discharge_disposition=encounter.discharge_disposition,
        length_of_stay_days=encounter.length_of_stay_days,
        source_system_id=encounter.source_system_id,
        source_hospital_id=encounter.source_hospital_id,
        patient_name=patient_name,
        doctor_name=doctor_name,
        hospital_name=hospital_name,
        visit_type_ref=getattr(encounter, "visit_type_ref", None),
        status_ref=getattr(encounter, "status_ref", None),
        participants=getattr(encounter, "participants", []) or [],
        soap_notes=soap_list,
    )



@router.post(
    "",
    response_model=EncounterRead,
    status_code=status.HTTP_201_CREATED,
    include_in_schema=False,
)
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
    raw_user = getattr(current_user, "_user", current_user)
    if is_patient(raw_user) or is_researcher(raw_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Clinical staff or administrator role required to initiate encounters.",
        )
    await verify_patient_access(raw_user, encounter_in.patient_id, db)
    if is_hospital_admin(raw_user) and raw_user.hospital_id:
        encounter_in.hospital_id = raw_user.hospital_id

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
    "",
    response_model=EncounterPaginatedResponse,
    include_in_schema=False,
)
@router.get(
    "/",
    response_model=EncounterPaginatedResponse,
    summary="List Encounters",
    description="Search and filter encounters with pagination and sorting.",
)
async def list_encounters(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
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
    raw_user = getattr(current_user, "_user", current_user)
    if is_researcher(raw_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Researchers cannot access clinical encounters. Please use the de-identified research portal.",
        )

    stmt = (
        select(Encounter)
        .options(
            selectinload(Encounter.participants),
            selectinload(Encounter.visit_type_ref),
            selectinload(Encounter.status_ref),
            selectinload(Encounter.patient),
            selectinload(Encounter.doctor),
            selectinload(Encounter.hospital),
            selectinload(Encounter.soap_notes),
        )
        .where(Encounter.is_deleted == False)
    )

    if is_patient(raw_user):
        p_id = await get_patient_id_for_user(raw_user, db)
        if not p_id:
            return EncounterPaginatedResponse(items=[], total=0, page=page, page_size=page_size, total_pages=0)
        stmt = stmt.where(Encounter.patient_id == p_id)
    elif (is_doctor(raw_user) or is_hospital_admin(raw_user)) and raw_user.hospital_id:
        stmt = stmt.where(Encounter.hospital_id == raw_user.hospital_id)
    else:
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
        items=[_to_encounter_read(e) for e in encounters],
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
) -> EncounterRead:
    """Get encounter by ID with role authorization and HIPAA access audit logging."""
    stmt = (
        select(Encounter)
        .options(
            selectinload(Encounter.participants),
            selectinload(Encounter.visit_type_ref),
            selectinload(Encounter.status_ref),
            selectinload(Encounter.patient),
            selectinload(Encounter.doctor),
            selectinload(Encounter.hospital),
            selectinload(Encounter.soap_notes),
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
        await verify_patient_access(current_user, encounter.patient_id, db)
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

    return _to_encounter_read(encounter)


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
    raw_user = getattr(current_user, "_user", current_user)
    if is_patient(raw_user) or is_researcher(raw_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Only clinical staff and administrators can update encounter records.",
        )

    user_id = current_user.id
    stmt = select(Encounter).where(Encounter.id == encounter_id, Encounter.is_deleted == False)
    encounter = (await db.execute(stmt)).scalar_one_or_none()
    if not encounter:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Encounter '{encounter_id}' not found",
        )

    if encounter.patient_id:
        await verify_patient_access(current_user, encounter.patient_id, db)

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
    raw_user = getattr(current_user, "_user", current_user)
    if is_patient(raw_user) or is_researcher(raw_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Only clinical staff and administrators can close encounters.",
        )

    user_id = current_user.id
    stmt = select(Encounter).where(Encounter.id == encounter_id, Encounter.is_deleted == False)
    encounter = (await db.execute(stmt)).scalar_one_or_none()
    if not encounter:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Encounter '{encounter_id}' not found",
        )

    if encounter.patient_id:
        await verify_patient_access(current_user, encounter.patient_id, db)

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


@router.post(
    "/{encounter_id}/soap",
    response_model=SOAPNoteRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create SOAP Note for Encounter",
    description="Record a clinical SOAP note directly tied to this encounter.",
)
async def create_encounter_soap_note(
    encounter_id: uuid.UUID,
    soap_in: SOAPNoteCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("patient", "update"))],
) -> SOAPNoteRead:
    """Create a new SOAP note under specified encounter."""
    raw_user = getattr(current_user, "_user", current_user)
    if is_patient(raw_user) or is_researcher(raw_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Only attending physicians and clinical staff can author SOAP notes.",
        )

    user_id = current_user.id
    stmt = (
        select(Encounter)
        .options(
            selectinload(Encounter.patient),
            selectinload(Encounter.doctor),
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
        await verify_patient_access(current_user, encounter.patient_id, db)

    soap = SOAPNote(
        patient_id=encounter.patient_id,
        encounter_id=encounter.id,
        medical_record_id=soap_in.medical_record_id,
        clinical_note_id=soap_in.clinical_note_id,
        author_id=soap_in.author_id or user_id,
        subjective=soap_in.subjective,
        objective=soap_in.objective,
        assessment=soap_in.assessment,
        plan=soap_in.plan,
        created_by=user_id,
        updated_by=user_id,
    )
    db.add(soap)
    await db.commit()
    await db.refresh(soap)

    doctor_name = f"Dr. {current_user.first_name} {current_user.last_name}".strip()
    patient_name = f"{encounter.patient.first_name} {encounter.patient.last_name}".strip() if encounter.patient else None

    await log_audit_event(
        db,
        user_id=user_id,
        action="create",
        resource="soap_note",
        resource_id=str(soap.id),
        details={"encounter_id": str(encounter.id), "patient_id": str(soap.patient_id)},
    )

    return SOAPNoteRead(
        id=soap.id,
        created_at=soap.created_at,
        updated_at=soap.updated_at,
        created_by=soap.created_by,
        updated_by=soap.updated_by,
        is_deleted=soap.is_deleted,
        medical_record_id=soap.medical_record_id,
        clinical_note_id=soap.clinical_note_id,
        encounter_id=soap.encounter_id,
        patient_id=soap.patient_id,
        author_id=soap.author_id,
        subjective=soap.subjective,
        objective=soap.objective,
        assessment=soap.assessment,
        plan=soap.plan,
        author_name=doctor_name,
        patient_name=patient_name,
    )


@router.get(
    "/{encounter_id}/soap",
    response_model=list[SOAPNoteRead],
    summary="List Encounter SOAP Notes",
    description="Retrieve all SOAP notes recorded for this encounter.",
)
async def get_encounter_soap_notes(
    encounter_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("patient", "read"))],
) -> list[SOAPNoteRead]:
    """Get all SOAP notes for encounter with role verification."""
    stmt_enc = select(Encounter.patient_id).where(Encounter.id == encounter_id, Encounter.is_deleted == False)
    enc_row = (await db.execute(stmt_enc)).first()
    if not enc_row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Encounter '{encounter_id}' not found")

    await verify_patient_access(current_user, enc_row[0], db)

    stmt = (
        select(SOAPNote)
        .options(
            selectinload(SOAPNote.author),
            selectinload(SOAPNote.patient),
        )
        .where(SOAPNote.encounter_id == encounter_id, SOAPNote.is_deleted == False)
        .order_by(SOAPNote.created_at.desc())
    )
    res = await db.execute(stmt)
    records = list(res.scalars().all())

    items: list[SOAPNoteRead] = []
    for s in records:
        author_name = f"Dr. {s.author.first_name} {s.author.last_name}".strip() if getattr(s, "author", None) else None
        patient_name = f"{s.patient.first_name} {s.patient.last_name}".strip() if getattr(s, "patient", None) else None
        items.append(
            SOAPNoteRead(
                id=s.id,
                created_at=s.created_at,
                updated_at=s.updated_at,
                created_by=s.created_by,
                updated_by=s.updated_by,
                is_deleted=s.is_deleted,
                medical_record_id=s.medical_record_id,
                clinical_note_id=s.clinical_note_id,
                encounter_id=s.encounter_id,
                patient_id=s.patient_id,
                author_id=s.author_id,
                subjective=s.subjective,
                objective=s.objective,
                assessment=s.assessment,
                plan=s.plan,
                author_name=author_name,
                patient_name=patient_name,
            )
        )
    return items

