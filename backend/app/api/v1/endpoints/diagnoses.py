"""
Diagnosis and Problem List Management REST API Endpoints.

Provides endpoints for:
- Diagnosis CRUD (Create, List, Read, Update, Soft Delete)
- Problem List CRUD (Create, List, Read, Update, Soft Delete)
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
from app.models.core.diagnosis import Diagnosis
from app.models.core.problem_list import ProblemList
from app.models.security.user import User
from app.schemas.core.diagnosis import (
    DiagnosisCreate,
    DiagnosisPaginatedResponse,
    DiagnosisRead,
    DiagnosisUpdate,
)
from app.schemas.core.problem_list import (
    ProblemListCreate,
    ProblemListPaginatedResponse,
    ProblemListRead,
    ProblemListUpdate,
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

router = APIRouter(tags=["Diagnosis & Problem List Management"])


# ── Diagnoses Endpoints ───────────────────────────────────────────────────────

@router.post(
    "/diagnoses",
    response_model=DiagnosisRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create Diagnosis",
    description="Create a new diagnosis record for an encounter.",
)
async def create_diagnosis(
    diagnosis_in: DiagnosisCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("diagnosis", "create"))],
) -> Diagnosis:
    """Create a new diagnosis."""
    raw_user = getattr(current_user, "_user", current_user)
    if is_researcher(raw_user) or is_patient(raw_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Only clinical providers and administrators can create diagnoses.",
        )
    await verify_patient_access(current_user, diagnosis_in.patient_id, db)

    user_id = current_user.id
    diagnosis = Diagnosis(
        encounter_id=diagnosis_in.encounter_id,
        patient_id=diagnosis_in.patient_id,
        doctor_id=diagnosis_in.doctor_id or user_id,
        category_id=diagnosis_in.category_id,
        icd10_code=diagnosis_in.icd10_code,
        icd10_description=diagnosis_in.icd10_description,
        snomed_code=diagnosis_in.snomed_code,
        diagnosis_type=diagnosis_in.diagnosis_type,
        severity=diagnosis_in.severity,
        clinical_status=diagnosis_in.clinical_status,
        is_chronic=diagnosis_in.is_chronic,
        diagnosis_date=diagnosis_in.diagnosis_date,
        onset_date=diagnosis_in.onset_date,
        resolution_date=diagnosis_in.resolution_date,
        notes=diagnosis_in.notes,
        created_by=user_id,
        updated_by=user_id,
    )
    db.add(diagnosis)
    await db.commit()
    await db.refresh(diagnosis)

    await log_audit_event(
        db,
        user_id=user_id,
        action="create",
        resource="diagnosis",
        resource_id=str(diagnosis.id),
        details={"icd10_code": diagnosis.icd10_code, "patient_id": str(diagnosis.patient_id)},
    )
    return diagnosis


@router.get(
    "/diagnoses",
    response_model=DiagnosisPaginatedResponse,
    summary="List Diagnoses",
    description="Search and filter diagnoses with pagination and sorting.",
)
async def list_diagnoses(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("diagnosis", "read"))],
    patient_id: Optional[uuid.UUID] = Query(None, description="Filter by Patient ID"),
    encounter_id: Optional[uuid.UUID] = Query(None, description="Filter by Encounter ID"),
    doctor_id: Optional[uuid.UUID] = Query(None, description="Filter by Doctor User ID"),
    clinical_status: Optional[str] = Query(None, description="Filter by clinical status"),
    diagnosis_type: Optional[str] = Query(None, description="Filter by diagnosis type"),
    is_chronic: Optional[bool] = Query(None, description="Filter by chronic flag"),
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page"),
    sort_by: str = Query("created_at", description="Field to sort by"),
    order: str = Query("desc", pattern="^(asc|desc)$", description="Sort order (asc or desc)"),
) -> DiagnosisPaginatedResponse:
    """Retrieve filtered and paginated diagnoses."""
    raw_user = getattr(current_user, "_user", current_user)
    if is_researcher(raw_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Researchers cannot access clinical diagnoses.",
        )

    stmt = select(Diagnosis).where(Diagnosis.is_deleted == False)

    if is_patient(raw_user):
        p_id = await get_patient_id_for_user(raw_user, db)
        if not p_id:
            return DiagnosisPaginatedResponse(items=[], total=0, page=page, page_size=page_size, total_pages=0)
        stmt = stmt.where(Diagnosis.patient_id == p_id)
    elif (is_doctor(raw_user) or is_hospital_admin(raw_user)) and getattr(raw_user, "hospital_id", None):
        from app.models.core.patient import Patient
        stmt = stmt.join(Patient, Diagnosis.patient_id == Patient.id).where(Patient.hospital_id == raw_user.hospital_id)
        if patient_id:
            stmt = stmt.where(Diagnosis.patient_id == patient_id)
    elif patient_id:
        stmt = stmt.where(Diagnosis.patient_id == patient_id)

    if encounter_id:
        stmt = stmt.where(Diagnosis.encounter_id == encounter_id)
    if doctor_id:
        stmt = stmt.where(Diagnosis.doctor_id == doctor_id)
    if clinical_status:
        stmt = stmt.where(Diagnosis.clinical_status == clinical_status)
    if diagnosis_type:
        stmt = stmt.where(Diagnosis.diagnosis_type == diagnosis_type)
    if is_chronic is not None:
        stmt = stmt.where(Diagnosis.is_chronic == is_chronic)

    count_stmt = select(func.count()).select_from(stmt.subquery())
    total = (await db.execute(count_stmt)).scalar() or 0

    sort_col = getattr(Diagnosis, sort_by, Diagnosis.created_at)
    if order == "desc":
        stmt = stmt.order_by(sort_col.desc())
    else:
        stmt = stmt.order_by(sort_col.asc())

    offset = (page - 1) * page_size
    stmt = stmt.offset(offset).limit(page_size)

    result = await db.execute(stmt)
    diagnoses = list(result.scalars().all())

    total_pages = math.ceil(total / page_size) if total > 0 else 0

    return DiagnosisPaginatedResponse(
        items=diagnoses,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.get(
    "/diagnoses/{diagnosis_id}",
    response_model=DiagnosisRead,
    summary="Get Diagnosis Details",
    description="Retrieve a single diagnosis by its UUID.",
)
async def get_diagnosis(
    diagnosis_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("diagnosis", "read"))],
) -> Diagnosis:
    """Get diagnosis by ID with HIPAA access audit logging."""
    raw_user = getattr(current_user, "_user", current_user)
    if is_researcher(raw_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Researchers cannot access clinical diagnoses.",
        )

    stmt = select(Diagnosis).where(Diagnosis.id == diagnosis_id, Diagnosis.is_deleted == False)
    diagnosis = (await db.execute(stmt)).scalar_one_or_none()
    if not diagnosis:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Diagnosis '{diagnosis_id}' not found",
        )

    if diagnosis.patient_id:
        await verify_patient_access(current_user, diagnosis.patient_id, db)
        try:
            await log_patient_access_audit(
                db=db,
                user_id=current_user.id,
                patient_id=diagnosis.patient_id,
                action="diagnosis.read",
                details={"diagnosis_id": str(diagnosis.id), "code": diagnosis.icd10_code},
            )
        except Exception as exc:
            logger.debug("Diagnosis access audit notice: %s", exc)

    return diagnosis


@router.put(
    "/diagnoses/{diagnosis_id}",
    response_model=DiagnosisRead,
    summary="Update Diagnosis",
    description="Update diagnosis details.",
)
async def update_diagnosis(
    diagnosis_id: uuid.UUID,
    diagnosis_in: DiagnosisUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("diagnosis", "create"))],
) -> Diagnosis:
    """Update existing diagnosis."""
    raw_user = getattr(current_user, "_user", current_user)
    if is_researcher(raw_user) or is_patient(raw_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Only clinical providers and administrators can update diagnoses.",
        )

    stmt = select(Diagnosis).where(Diagnosis.id == diagnosis_id, Diagnosis.is_deleted == False)
    diagnosis = (await db.execute(stmt)).scalar_one_or_none()
    if not diagnosis:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Diagnosis '{diagnosis_id}' not found",
        )

    if diagnosis.patient_id:
        await verify_patient_access(current_user, diagnosis.patient_id, db)

    user_id = current_user.id
    update_data = diagnosis_in.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(diagnosis, field, value)

    diagnosis.updated_by = user_id
    diagnosis.updated_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(diagnosis)

    await log_audit_event(
        db,
        user_id=user_id,
        action="update",
        resource="diagnosis",
        resource_id=str(diagnosis.id),
        details=update_data,
    )
    return diagnosis


@router.delete(
    "/diagnoses/{diagnosis_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete Diagnosis",
    description="Soft delete a diagnosis record.",
)
async def delete_diagnosis(
    diagnosis_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("diagnosis", "create"))],
) -> None:
    """Soft delete diagnosis."""
    raw_user = getattr(current_user, "_user", current_user)
    if is_researcher(raw_user) or is_patient(raw_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Only clinical providers and administrators can delete diagnoses.",
        )

    stmt = select(Diagnosis).where(Diagnosis.id == diagnosis_id, Diagnosis.is_deleted == False)
    diagnosis = (await db.execute(stmt)).scalar_one_or_none()
    if not diagnosis:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Diagnosis '{diagnosis_id}' not found",
        )

    if diagnosis.patient_id:
        await verify_patient_access(current_user, diagnosis.patient_id, db)

    user_id = current_user.id
    now = datetime.now(timezone.utc)
    diagnosis.is_deleted = True
    diagnosis.deleted_at = now
    diagnosis.updated_by = user_id
    await db.commit()

    await log_audit_event(
        db,
        user_id=user_id,
        action="delete",
        resource="diagnosis",
        resource_id=str(diagnosis.id),
        details={"deleted_at": str(now)},
    )


# ── Problem List Endpoints ────────────────────────────────────────────────────

@router.post(
    "/problem-lists",
    response_model=ProblemListRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create Problem List Item",
    description="Create a problem list item for a patient.",
)
async def create_problem_list_item(
    problem_in: ProblemListCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("diagnosis", "create"))],
) -> ProblemList:
    """Create a new problem list entry."""
    raw_user = getattr(current_user, "_user", current_user)
    if is_researcher(raw_user) or is_patient(raw_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Only clinical providers and administrators can create problem list entries.",
        )
    await verify_patient_access(current_user, problem_in.patient_id, db)

    user_id = current_user.id
    problem = ProblemList(
        patient_id=problem_in.patient_id,
        diagnosis_id=problem_in.diagnosis_id,
        problem_name=problem_in.problem_name,
        icd10_code=problem_in.icd10_code,
        snomed_code=problem_in.snomed_code,
        status=problem_in.status,
        is_chronic=problem_in.is_chronic,
        onset_date=problem_in.onset_date,
        resolved_date=problem_in.resolved_date,
        notes=problem_in.notes,
        created_by=user_id,
        updated_by=user_id,
    )
    db.add(problem)
    await db.commit()
    await db.refresh(problem)

    await log_audit_event(
        db,
        user_id=user_id,
        action="create",
        resource="problem_list",
        resource_id=str(problem.id),
        details={"problem_name": problem.problem_name, "patient_id": str(problem.patient_id)},
    )
    return problem


@router.get(
    "/problem-lists",
    response_model=ProblemListPaginatedResponse,
    summary="List Problem List Items",
    description="Search and filter problem list items with pagination and sorting.",
)
async def list_problem_list_items(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("diagnosis", "read"))],
    patient_id: Optional[uuid.UUID] = Query(None, description="Filter by Patient ID"),
    status_filter: Optional[str] = Query(None, alias="status", description="Filter by status"),
    is_chronic: Optional[bool] = Query(None, description="Filter by chronic flag"),
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page"),
    sort_by: str = Query("created_at", description="Field to sort by"),
    order: str = Query("desc", pattern="^(asc|desc)$", description="Sort order (asc or desc)"),
) -> ProblemListPaginatedResponse:
    """Retrieve filtered and paginated problem list entries."""
    raw_user = getattr(current_user, "_user", current_user)
    if is_researcher(raw_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Researchers cannot access clinical problem lists.",
        )

    stmt = select(ProblemList).where(ProblemList.is_deleted == False)

    if is_patient(raw_user):
        p_id = await get_patient_id_for_user(raw_user, db)
        if not p_id:
            return ProblemListPaginatedResponse(items=[], total=0, page=page, page_size=page_size, total_pages=0)
        stmt = stmt.where(ProblemList.patient_id == p_id)
    elif (is_doctor(raw_user) or is_hospital_admin(raw_user)) and getattr(raw_user, "hospital_id", None):
        from app.models.core.patient import Patient
        stmt = stmt.join(Patient, ProblemList.patient_id == Patient.id).where(Patient.hospital_id == raw_user.hospital_id)
        if patient_id:
            stmt = stmt.where(ProblemList.patient_id == patient_id)
    elif patient_id:
        stmt = stmt.where(ProblemList.patient_id == patient_id)

    if status_filter:
        stmt = stmt.where(ProblemList.status == status_filter)
    if is_chronic is not None:
        stmt = stmt.where(ProblemList.is_chronic == is_chronic)

    count_stmt = select(func.count()).select_from(stmt.subquery())
    total = (await db.execute(count_stmt)).scalar() or 0

    sort_col = getattr(ProblemList, sort_by, ProblemList.created_at)
    if order == "desc":
        stmt = stmt.order_by(sort_col.desc())
    else:
        stmt = stmt.order_by(sort_col.asc())

    offset = (page - 1) * page_size
    stmt = stmt.offset(offset).limit(page_size)

    result = await db.execute(stmt)
    problems = list(result.scalars().all())

    total_pages = math.ceil(total / page_size) if total > 0 else 0

    return ProblemListPaginatedResponse(
        items=problems,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.get(
    "/problem-lists/{problem_id}",
    response_model=ProblemListRead,
    summary="Get Problem List Item Details",
    description="Retrieve a single problem list item by its UUID.",
)
async def get_problem_list_item(
    problem_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("diagnosis", "read"))],
) -> ProblemList:
    """Get problem list item by ID."""
    raw_user = getattr(current_user, "_user", current_user)
    if is_researcher(raw_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Researchers cannot access clinical problem lists.",
        )

    stmt = select(ProblemList).where(ProblemList.id == problem_id, ProblemList.is_deleted == False)
    problem = (await db.execute(stmt)).scalar_one_or_none()
    if not problem:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Problem list item '{problem_id}' not found",
        )

    if problem.patient_id:
        await verify_patient_access(current_user, problem.patient_id, db)

    return problem


@router.put(
    "/problem-lists/{problem_id}",
    response_model=ProblemListRead,
    summary="Update Problem List Item",
    description="Update problem list item details.",
)
async def update_problem_list_item(
    problem_id: uuid.UUID,
    problem_in: ProblemListUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("diagnosis", "create"))],
) -> ProblemList:
    """Update existing problem list entry."""
    raw_user = getattr(current_user, "_user", current_user)
    if is_researcher(raw_user) or is_patient(raw_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Only clinical providers and administrators can modify problem lists.",
        )

    stmt = select(ProblemList).where(ProblemList.id == problem_id, ProblemList.is_deleted == False)
    problem = (await db.execute(stmt)).scalar_one_or_none()
    if not problem:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Problem list item '{problem_id}' not found",
        )

    if problem.patient_id:
        await verify_patient_access(current_user, problem.patient_id, db)

    update_data = problem_in.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(problem, field, value)

    user_id = current_user.id
    problem.updated_by = user_id
    problem.updated_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(problem)

    await log_audit_event(
        db,
        user_id=user_id,
        action="update",
        resource="problem_list",
        resource_id=str(problem.id),
        details=update_data,
    )
    return problem


@router.delete(
    "/problem-lists/{problem_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete Problem List Item",
    description="Soft delete a problem list item.",
)
async def delete_problem_list_item(
    problem_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("diagnosis", "create"))],
) -> None:
    """Soft delete problem list item."""
    raw_user = getattr(current_user, "_user", current_user)
    if is_researcher(raw_user) or is_patient(raw_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Only clinical providers and administrators can modify problem lists.",
        )

    stmt = select(ProblemList).where(ProblemList.id == problem_id, ProblemList.is_deleted == False)
    problem = (await db.execute(stmt)).scalar_one_or_none()
    if not problem:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Problem list item '{problem_id}' not found",
        )

    if problem.patient_id:
        await verify_patient_access(current_user, problem.patient_id, db)

    user_id = current_user.id
    now = datetime.now(timezone.utc)
    problem.is_deleted = True
    problem.deleted_at = now
    problem.updated_by = user_id
    await db.commit()

    await log_audit_event(
        db,
        user_id=user_id,
        action="delete",
        resource="problem_list",
        resource_id=str(problem.id),
        details={"deleted_at": str(now)},
    )

