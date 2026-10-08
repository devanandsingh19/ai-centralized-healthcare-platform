"""
SOAP Notes REST API Endpoints.

Provides endpoints for:
- Creating structured SOAP clinical notes
- Listing SOAP notes by patient, encounter, or author
- Retrieving single SOAP note by ID
- Updating existing SOAP note
"""

from __future__ import annotations

import logging
import math
import uuid
from typing import Annotated, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.core.encounter import Encounter
from app.models.core.soap_note import SOAPNote
from app.models.security.user import User
from app.schemas.core.soap_note import (
    SOAPNoteCreate,
    SOAPNotePaginatedResponse,
    SOAPNoteRead,
    SOAPNoteUpdate,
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
from app.services.audit import log_audit_event

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/soap-notes", tags=["SOAP Notes"])


def _to_soap_read(soap: SOAPNote) -> SOAPNoteRead:
    """Format SOAPNote ORM object into SOAPNoteRead schema."""
    author_name = None
    if getattr(soap, "author", None):
        author_name = f"Dr. {soap.author.first_name} {soap.author.last_name}".strip()
    
    patient_name = None
    if getattr(soap, "patient", None):
        patient_name = f"{soap.patient.first_name} {soap.patient.last_name}".strip()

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
        author_name=author_name,
        patient_name=patient_name,
    )


@router.post(
    "/",
    response_model=SOAPNoteRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create SOAP Note",
    description="Record a clinical SOAP note linked to an encounter and patient.",
)
async def create_soap_note(
    soap_in: SOAPNoteCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("patient", "update"))],
) -> SOAPNoteRead:
    raw_user = getattr(current_user, "_user", current_user)
    if is_patient(raw_user) or is_researcher(raw_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Only clinical physicians and providers can create SOAP notes.",
        )

    user_id = current_user.id

    # Verify encounter exists
    encounter_res = await db.execute(
        select(Encounter).where(Encounter.id == soap_in.encounter_id, Encounter.is_deleted == False)
    )
    encounter = encounter_res.scalar_one_or_none()
    if not encounter:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Encounter {soap_in.encounter_id} not found",
        )

    target_patient_id = soap_in.patient_id or encounter.patient_id
    await verify_patient_access(raw_user, target_patient_id, db)

    author_id = soap_in.author_id or user_id

    soap = SOAPNote(
        patient_id=target_patient_id,
        encounter_id=soap_in.encounter_id,
        medical_record_id=soap_in.medical_record_id,
        clinical_note_id=soap_in.clinical_note_id,
        author_id=author_id,
        subjective=soap_in.subjective,
        objective=soap_in.objective,
        assessment=soap_in.assessment,
        plan=soap_in.plan,
        created_by=user_id,
        updated_by=user_id,
    )
    db.add(soap)
    await db.commit()

    # Re-fetch with relationships loaded
    stmt = (
        select(SOAPNote)
        .options(
            selectinload(SOAPNote.author),
            selectinload(SOAPNote.patient),
        )
        .where(SOAPNote.id == soap.id)
    )
    res = await db.execute(stmt)
    saved_soap = res.scalar_one()

    await log_audit_event(
        db,
        user_id=user_id,
        action="create",
        resource="soap_note",
        resource_id=str(saved_soap.id),
        details={
            "patient_id": str(saved_soap.patient_id),
            "encounter_id": str(saved_soap.encounter_id),
        },
    )

    return _to_soap_read(saved_soap)


@router.get(
    "/",
    response_model=SOAPNotePaginatedResponse,
    summary="List SOAP Notes",
    description="Filter SOAP notes by patient, encounter, or author with pagination.",
)
async def list_soap_notes(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("patient", "read"))],
    patient_id: Optional[uuid.UUID] = Query(None, description="Filter by Patient ID"),
    encounter_id: Optional[uuid.UUID] = Query(None, description="Filter by Encounter ID"),
    author_id: Optional[uuid.UUID] = Query(None, description="Filter by Author User ID"),
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page"),
    order: str = Query("desc", pattern="^(asc|desc)$", description="Sort order"),
) -> SOAPNotePaginatedResponse:
    """Retrieve filtered and paginated SOAP clinical notes."""
    raw_user = getattr(current_user, "_user", current_user)
    if is_researcher(raw_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Researchers cannot access clinical SOAP notes.",
        )

    stmt = (
        select(SOAPNote)
        .options(
            selectinload(SOAPNote.author),
            selectinload(SOAPNote.patient),
        )
        .where(SOAPNote.is_deleted == False)
    )

    if is_patient(raw_user):
        p_id = await get_patient_id_for_user(raw_user, db)
        if not p_id:
            return SOAPNotePaginatedResponse(items=[], total=0, page=page, page_size=page_size, total_pages=0)
        stmt = stmt.where(SOAPNote.patient_id == p_id)
    elif (is_doctor(raw_user) or is_hospital_admin(raw_user)) and raw_user.hospital_id:
        from app.models.core.patient import Patient
        stmt = stmt.join(Patient, SOAPNote.patient_id == Patient.id).where(Patient.hospital_id == raw_user.hospital_id)
    elif patient_id:
        stmt = stmt.where(SOAPNote.patient_id == patient_id)

    if encounter_id:
        stmt = stmt.where(SOAPNote.encounter_id == encounter_id)
    if author_id:
        stmt = stmt.where(SOAPNote.author_id == author_id)

    count_stmt = select(func.count()).select_from(stmt.subquery())
    total = (await db.execute(count_stmt)).scalar() or 0

    if order == "desc":
        stmt = stmt.order_by(SOAPNote.created_at.desc())
    else:
        stmt = stmt.order_by(SOAPNote.created_at.asc())

    offset = (page - 1) * page_size
    stmt = stmt.offset(offset).limit(page_size)

    result = await db.execute(stmt)
    records = list(result.scalars().all())

    items = [_to_soap_read(s) for s in records]
    total_pages = math.ceil(total / page_size) if total > 0 else 0

    return SOAPNotePaginatedResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.get(
    "/{soap_id}",
    response_model=SOAPNoteRead,
    summary="Get SOAP Note by ID",
    description="Retrieve a single SOAP note by unique identifier.",
)
async def get_soap_note(
    soap_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("patient", "read"))],
) -> SOAPNoteRead:
    """Retrieve single SOAP note by ID."""
    stmt = (
        select(SOAPNote)
        .options(
            selectinload(SOAPNote.author),
            selectinload(SOAPNote.patient),
        )
        .where(SOAPNote.id == soap_id, SOAPNote.is_deleted == False)
    )
    res = await db.execute(stmt)
    soap = res.scalar_one_or_none()
    if not soap:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"SOAP note {soap_id} not found",
        )
    await verify_patient_access(current_user, soap.patient_id, db)
    return _to_soap_read(soap)


@router.put(
    "/{soap_id}",
    response_model=SOAPNoteRead,
    summary="Update SOAP Note",
    description="Update subjective, objective, assessment, or plan in an existing SOAP note.",
)
async def update_soap_note(
    soap_id: uuid.UUID,
    soap_update: SOAPNoteUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("patient", "update"))],
) -> SOAPNoteRead:
    """Update an existing SOAP note."""
    raw_user = getattr(current_user, "_user", current_user)
    if is_patient(raw_user) or is_researcher(raw_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Only clinical staff can edit SOAP notes.",
        )

    stmt = (
        select(SOAPNote)
        .options(
            selectinload(SOAPNote.author),
            selectinload(SOAPNote.patient),
        )
        .where(SOAPNote.id == soap_id, SOAPNote.is_deleted == False)
    )
    res = await db.execute(stmt)
    soap = res.scalar_one_or_none()
    if not soap:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"SOAP note {soap_id} not found",
        )

    await verify_patient_access(raw_user, soap.patient_id, db)

    update_dict = soap_update.model_dump(exclude_unset=True)
    for field, val in update_dict.items():
        setattr(soap, field, val)

    soap.updated_by = current_user.id
    await db.commit()
    await db.refresh(soap)

    await log_audit_event(
        db,
        user_id=current_user.id,
        action="update",
        resource="soap_note",
        resource_id=str(soap.id),
        details={"updated_fields": list(update_dict.keys())},
    )

    return _to_soap_read(soap)
