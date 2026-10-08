"""
Patient Management REST API Endpoints.

Provides endpoints for:
- Patient CRUD operations (Create, Read, Update, Soft Delete)
- Search & filtering (hospital, demographic attributes, pagination, sorting)
- Patient Merge execution
- Patient Identifiers management
- Patient Emergency Contacts management
- Patient Insurance Policies management
"""

from __future__ import annotations

import logging
import math
import uuid
from datetime import date, datetime, timezone
from typing import Annotated, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database import get_db
from app.models.core.master_patient_index import MasterPatientIndex
from app.models.core.patient import Patient
from app.models.core.patient_emergency_contact import PatientEmergencyContact
from app.models.core.patient_identifier import PatientIdentifier
from app.models.core.patient_insurance import PatientInsurance
from app.schemas.core.patient import (
    PatientCreate,
    PatientPaginatedResponse,
    PatientRead,
    PatientUpdate,
)
from app.schemas.core.patient_emergency_contact import (
    PatientEmergencyContactCreate,
    PatientEmergencyContactRead,
    PatientEmergencyContactUpdate,
)
from app.schemas.core.patient_identifier import (
    PatientIdentifierCreate,
    PatientIdentifierRead,
)
from app.schemas.core.patient_insurance import (
    PatientInsuranceCreate,
    PatientInsuranceRead,
    PatientInsuranceUpdate,
)
from app.schemas.core.patient_matching import (
    PatientMergeRequest,
    PatientMergeResponse,
)
from app.schemas.core.patient_search import (
    EnterprisePatientSearchRequest,
    EnterprisePatientSearchResponse,
    SearchSortBy,
    SearchSortOrder,
)
from app.core.cache import get_cache_service
from app.schemas.response import StandardResponse, create_standard_response
from app.security.rbac import (
    RequirePermission,
    get_patient_id_for_user,
    is_doctor,
    is_hospital_admin,
    is_patient,
    is_researcher,
    is_super_admin,
    verify_patient_access,
)
from app.services.audit import log_audit_event, log_patient_access_audit
from app.services.mpi.patient_matching_service import PatientMatchingService
from app.services.patient_search_service import EnterprisePatientSearchService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/patients", tags=["Patient Management"])


def _get_patient_options():
    """Helper to eager load nested patient relations."""
    return (
        selectinload(Patient.mpi),
        selectinload(Patient.identifiers),
        selectinload(Patient.aliases),
        selectinload(Patient.addresses),
        selectinload(Patient.contacts),
        selectinload(Patient.guardians),
        selectinload(Patient.emergency_contacts),
        selectinload(Patient.insurance_policies),
        selectinload(Patient.demographic_metadata),
    )


# ── 1. Create Patient ────────────────────────────────────────────────────────
@router.post(
    "",
    response_model=PatientRead,
    status_code=status.HTTP_201_CREATED,
    include_in_schema=False,
)
@router.post(
    "/",
    response_model=PatientRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create patient profile",
    description="Creates a new patient profile. Automatically creates and links an active Master Patient Index (MPI) entry if not provided.",
)
async def create_patient(
    request: PatientCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[dict, Depends(RequirePermission("patient", "create"))],
) -> PatientRead:
    """Create a new patient record."""
    raw_user = getattr(user, "_user", user)
    if is_researcher(raw_user) or is_patient(raw_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Only clinical staff and administrators can create patient profiles.",
        )

    patient_data = request.model_dump(exclude_unset=True)

    # Scoping hospital admin to their own facility
    if is_hospital_admin(raw_user) and raw_user.hospital_id:
        patient_data["hospital_id"] = raw_user.hospital_id

    # Automatically create canonical MPI record if mpi_id is not supplied
    if not patient_data.get("mpi_id"):
        eupid_val = f"EUP-{uuid.uuid4().hex[:8].upper()}"
        new_mpi = MasterPatientIndex(
            eupid=eupid_val,
            status="active",
            confidence_score=1.0,
        )
        db.add(new_mpi)
        await db.flush()
        patient_data["mpi_id"] = new_mpi.id

    patient = Patient(**patient_data)
    db.add(patient)
    await db.commit()

    # Re-query with loaded options
    stmt = select(Patient).options(*_get_patient_options()).where(Patient.id == patient.id)
    res = await db.scalars(stmt)
    created_patient = res.first()

    acting_user_id = uuid.UUID(user["id"]) if isinstance(user.get("id"), str) else user.get("id")
    await log_audit_event(
        db=db,
        action="patient.create",
        resource_type="patient",
        resource_id=patient.id,
        user_id=acting_user_id,
        module="core",
        new_values={"first_name": patient.first_name, "last_name": patient.last_name, "hospital_id": str(patient.hospital_id)},
    )

    await get_cache_service().invalidate_pattern("patient*")

    return PatientRead.model_validate(created_patient)


# ── 2. Search / List Patients ────────────────────────────────────────────────
@router.get(
    "",
    response_model=PatientPaginatedResponse,
    status_code=status.HTTP_200_OK,
    include_in_schema=False,
)
@router.get(
    "/",
    response_model=PatientPaginatedResponse,
    status_code=status.HTTP_200_OK,
    summary="Search & list patients",
    description="Lists patient profiles with support for filtering, pagination, sorting, and soft-deleted toggle.",
)
async def list_patients(
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[dict, Depends(RequirePermission("patient", "read"))],
    hospital_id: Annotated[Optional[uuid.UUID], Query(description="Filter by hospital ID")] = None,
    first_name: Annotated[Optional[str], Query(description="Filter by first name (partial match)")] = None,
    last_name: Annotated[Optional[str], Query(description="Filter by last name (partial match)")] = None,
    gender: Annotated[Optional[str], Query(description="Filter by gender")] = None,
    national_id: Annotated[Optional[str], Query(description="Filter by SSN / National ID")] = None,
    include_deleted: Annotated[bool, Query(description="Include soft-deleted patient records")] = False,
    order_by: Annotated[str, Query(description="Column to sort by (created_at, first_name, last_name, date_of_birth)")] = "created_at",
    sort_order: Annotated[str, Query(description="Sort order direction: 'asc' or 'desc'")] = "desc",
    page: Annotated[int, Query(ge=1)] = 1,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
) -> PatientPaginatedResponse:
    """Search and paginate patient profiles."""
    raw_user = getattr(user, "_user", user)

    # 1. Researchers are strictly barred from clinical patient rosters
    if is_researcher(raw_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Researchers cannot access identifiable patient lists. Please use the de-identified research portal.",
        )

    stmt = select(Patient).options(*_get_patient_options())

    if not include_deleted:
        stmt = stmt.where(Patient.is_deleted.is_(False))

    # 2. Scoping based on role
    if is_patient(raw_user):
        # Patient can ONLY list their own self profile
        p_id = await get_patient_id_for_user(raw_user, db)
        if not p_id:
            return PatientPaginatedResponse(items=[], total=0, page=page, limit=limit, total_pages=0)
        stmt = stmt.where(Patient.id == p_id)
    elif (is_hospital_admin(raw_user) or is_doctor(raw_user)) and raw_user.hospital_id:
        # Hospital Admin and Doctor are scoped to their assigned facility
        stmt = stmt.where(Patient.hospital_id == raw_user.hospital_id)
    elif hospital_id:
        # Super admin explicitly filtering by hospital
        stmt = stmt.where(Patient.hospital_id == hospital_id)

    if first_name:
        stmt = stmt.where(Patient.first_name.ilike(f"%{first_name.strip()}%"))
    if last_name:
        stmt = stmt.where(Patient.last_name.ilike(f"%{last_name.strip()}%"))
    if gender:
        stmt = stmt.where(Patient.gender == gender.lower())
    if national_id:
        stmt = stmt.where(Patient.national_id == national_id.strip())

    # Sorting
    sort_column = getattr(Patient, order_by, Patient.created_at)
    if sort_order.lower() == "asc":
        stmt = stmt.order_by(sort_column.asc())
    else:
        stmt = stmt.order_by(sort_column.desc())

    # Count total matching rows
    count_stmt = select(func.count()).select_from(stmt.subquery())
    total_res = await db.execute(count_stmt)
    total = total_res.scalar() or 0

    # Paginate
    offset = (page - 1) * limit
    stmt = stmt.offset(offset).limit(limit)

    res = await db.scalars(stmt)
    patients = res.all()

    total_pages = math.ceil(total / limit) if total > 0 else 0

    return PatientPaginatedResponse(
        items=[PatientRead.model_validate(p) for p in patients],
        total=total,
        page=page,
        limit=limit,
        total_pages=total_pages,
    )


# ── 3. Enterprise Patient Search ─────────────────────────────────────────────
@router.post(
    "/search",
    response_model=EnterprisePatientSearchResponse,
    status_code=status.HTTP_200_OK,
    summary="Enterprise patient search (Advanced JSON filter)",
    description="Advanced search querying across Enterprise Patient ID (EUPID), Hospital MRN, Names, Phone, Email, DOB (exact & range), SSN, Hospitals, Blood Group, Gender with sorting and pagination.",
)
async def search_patients_advanced(
    request: EnterprisePatientSearchRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[dict, Depends(RequirePermission("patient", "read"))],
) -> EnterprisePatientSearchResponse:
    """Execute Enterprise Patient Search with advanced filters."""
    raw_user = getattr(user, "_user", user)
    if is_researcher(raw_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Researchers cannot access identifiable patient lists. Please use the de-identified research portal.",
        )
    if is_patient(raw_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Patients cannot execute global enterprise search queries.",
        )
    if (is_hospital_admin(raw_user) or is_doctor(raw_user)) and raw_user.hospital_id:
        request.hospital_id = raw_user.hospital_id

    search_service = EnterprisePatientSearchService(db=db)
    return await search_service.search_patients_async(request)


@router.get(
    "/search",
    response_model=EnterprisePatientSearchResponse,
    status_code=status.HTTP_200_OK,
    summary="Enterprise patient search (Query params)",
    description="Query parameter search across EUPID, Hospital MRN, Names, Phone, Email, DOB, SSN, Blood Group, and Gender.",
)
async def search_patients_query(
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[dict, Depends(RequirePermission("patient", "read"))],
    query_string: Annotated[Optional[str], Query(description="Global search string")] = None,
    eupid: Annotated[Optional[str], Query(description="EUPID filter")] = None,
    hospital_patient_id: Annotated[Optional[str], Query(description="Hospital MRN filter")] = None,
    first_name: Annotated[Optional[str], Query(description="First name filter")] = None,
    last_name: Annotated[Optional[str], Query(description="Last name filter")] = None,
    phone: Annotated[Optional[str], Query(description="Phone filter")] = None,
    email: Annotated[Optional[str], Query(description="Email filter")] = None,
    date_of_birth: Annotated[Optional[date], Query(description="Exact DOB filter")] = None,
    dob_start: Annotated[Optional[date], Query(description="DOB range start")] = None,
    dob_end: Annotated[Optional[date], Query(description="DOB range end")] = None,
    national_id: Annotated[Optional[str], Query(description="Government ID / SSN")] = None,
    blood_group: Annotated[Optional[str], Query(description="Blood group filter")] = None,
    gender: Annotated[Optional[str], Query(description="Gender filter")] = None,
    exact_match: Annotated[bool, Query(description="Exact match toggle")] = False,
    include_deleted: Annotated[bool, Query(description="Include soft-deleted records")] = False,
    sort_by: Annotated[SearchSortBy, Query(description="Sort by column")] = SearchSortBy.CREATED_AT,
    sort_order: Annotated[SearchSortOrder, Query(description="Sort direction")] = SearchSortOrder.DESC,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
) -> EnterprisePatientSearchResponse:
    """Execute Enterprise Patient Search with query parameters."""
    raw_user = getattr(user, "_user", user)
    if is_researcher(raw_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Researchers cannot access identifiable patient lists.",
        )
    if is_patient(raw_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Patients cannot execute global enterprise search queries.",
        )

    target_hospital_id = raw_user.hospital_id if ((is_hospital_admin(raw_user) or is_doctor(raw_user)) and raw_user.hospital_id) else None

    request = EnterprisePatientSearchRequest(
        query_string=query_string,
        eupid=eupid,
        hospital_patient_id=hospital_patient_id,
        first_name=first_name,
        last_name=last_name,
        phone=phone,
        email=email,
        date_of_birth=date_of_birth,
        dob_start=dob_start,
        dob_end=dob_end,
        national_id=national_id,
        blood_group=blood_group,
        gender=gender,
        hospital_id=target_hospital_id,
        exact_match=exact_match,
        include_deleted=include_deleted,
        sort_by=sort_by,
        sort_order=sort_order,
        page=page,
        page_size=page_size,
    )
    search_service = EnterprisePatientSearchService(db=db)
    return await search_service.search_patients_async(request)


# ── 4. Merge Patients ────────────────────────────────────────────────────────
@router.post(
    "/merge",
    response_model=PatientMergeResponse,
    status_code=status.HTTP_200_OK,
    summary="Merge duplicate patients",
    description="Merges a duplicate source patient record into a canonical target patient profile without deleting records.",
)
async def merge_patients(
    request: PatientMergeRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[dict, Depends(RequirePermission("patient", "update"))],
) -> PatientMergeResponse:
    """Execute human-approved patient record merge."""
    raw_user = getattr(user, "_user", user)
    if not (is_super_admin(raw_user) or is_hospital_admin(raw_user)):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Only system or hospital administrators may execute patient record merges.",
        )
    matching_service = PatientMatchingService(db=db)
    try:
        merge_history = await matching_service.execute_patient_merge_async(merge_req=request)
        cache = get_cache_service()
        await cache.delete(f"patient:{request.primary_patient_id}")
        await cache.delete(f"patient:{request.duplicate_patient_id}")
        await cache.invalidate_pattern("patients:*")
        return PatientMergeResponse.model_validate(merge_history)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        )


# ── 4. Get Patient by ID ─────────────────────────────────────────────────────
@router.get(
    "/{patient_id}",
    response_model=PatientRead,
    status_code=status.HTTP_200_OK,
    summary="Get patient profile details",
    description="Retrieves a patient profile by UUID with nested identifiers, addresses, contact info, emergency contacts, and insurance policies.",
)
async def get_patient(
    patient_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[dict, Depends(RequirePermission("patient", "read"))],
    request: Request = None,
) -> PatientRead:
    """Retrieve single patient record by UUID with caching and HIPAA access logging."""
    await verify_patient_access(user, patient_id, db)

    cache = get_cache_service()
    cache_key = f"patient:{patient_id}"

    acting_user_id = user.get("id") if isinstance(user, dict) else getattr(user, "id", None)
    try:
        await log_patient_access_audit(
            db=db,
            user_id=acting_user_id,
            patient_id=patient_id,
            action="patient.read",
            request=request,
        )
    except Exception as exc:
        logger.debug("Patient access audit log auxiliary notice: %s", exc)

    cached_val = await cache.get(cache_key)
    if cached_val:
        return PatientRead.model_validate(cached_val)

    stmt = select(Patient).options(*_get_patient_options()).where(Patient.id == patient_id)
    res = await db.scalars(stmt)
    patient = res.first()
    if not patient or patient.is_deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Patient {patient_id} not found.",
        )
    patient_read = PatientRead.model_validate(patient)
    await cache.set(cache_key, patient_read.model_dump(), ttl_seconds=300)
    return patient_read


@router.get(
    "/{patient_id}/profile",
    response_model=StandardResponse[PatientRead],
    status_code=status.HTTP_200_OK,
    summary="Get patient comprehensive profile (StandardResponse envelope)",
    description="Optimized single-query patient profile retrieval wrapped in standard API response envelope with caching.",
)
async def get_patient_profile(
    patient_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[dict, Depends(RequirePermission("patient", "read"))],
    request: Request = None,
) -> StandardResponse[PatientRead]:
    """Retrieve comprehensive patient profile wrapped in standardized envelope with HIPAA access logging."""
    await verify_patient_access(user, patient_id, db)

    cache = get_cache_service()
    cache_key = f"patient:{patient_id}"

    acting_user_id = user.get("id") if isinstance(user, dict) else getattr(user, "id", None)
    try:
        await log_patient_access_audit(
            db=db,
            user_id=acting_user_id,
            patient_id=patient_id,
            action="patient.view_profile",
            request=request,
        )
    except Exception as exc:
        logger.debug("Patient access audit log auxiliary notice: %s", exc)

    cached_val = await cache.get(cache_key)
    if cached_val:
        return create_standard_response(
            data=PatientRead.model_validate(cached_val),
            message="Patient profile retrieved from cache",
        )

    stmt = select(Patient).options(*_get_patient_options()).where(Patient.id == patient_id)
    res = await db.scalars(stmt)
    patient = res.first()
    if not patient or patient.is_deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Patient {patient_id} not found.",
        )
    patient_read = PatientRead.model_validate(patient)
    await cache.set(cache_key, patient_read.model_dump(), ttl_seconds=300)
    return create_standard_response(
        data=patient_read,
        message="Patient profile retrieved successfully",
    )


# ── 5. Update Patient ────────────────────────────────────────────────────────
@router.put(
    "/{patient_id}",
    response_model=PatientRead,
    status_code=status.HTTP_200_OK,
    summary="Update patient profile",
    description="Updates patient demographic, contact, and address attributes.",
)
async def update_patient(
    patient_id: uuid.UUID,
    request: PatientUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[dict, Depends(RequirePermission("patient", "update"))],
) -> PatientRead:
    """Update patient demographic profile."""
    await verify_patient_access(user, patient_id, db)
    raw_user = getattr(user, "_user", user)
    if is_researcher(raw_user):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied: Researchers cannot edit patient profiles.")

    stmt = select(Patient).options(*_get_patient_options()).where(Patient.id == patient_id)
    res = await db.scalars(stmt)
    patient = res.first()
    if not patient or patient.is_deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Patient {patient_id} not found.",
        )

    update_data = request.model_dump(exclude_unset=True)
    # Prevent patients from changing their hospital assignment
    if is_patient(raw_user):
        update_data.pop("hospital_id", None)
        update_data.pop("mpi_id", None)

    for field, val in update_data.items():
        setattr(patient, field, val)

    patient.updated_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(patient)

    # Invalidate cache
    cache = get_cache_service()
    await cache.delete(f"patient:{patient_id}")
    await cache.invalidate_pattern("patients:*")

    acting_user_id = uuid.UUID(user["id"]) if isinstance(user.get("id"), str) else user.get("id")
    await log_audit_event(
        db=db,
        action="patient.update",
        resource_type="patient",
        resource_id=patient.id,
        user_id=acting_user_id,
        module="core",
        new_values=update_data,
    )

    return PatientRead.model_validate(patient)


# ── 6. Delete Patient (Soft Delete) ──────────────────────────────────────────
@router.delete(
    "/{patient_id}",
    status_code=status.HTTP_200_OK,
    summary="Soft delete patient profile",
    description="Marks a patient profile as soft-deleted (`is_deleted=True`) without deleting database records.",
)
async def delete_patient(
    patient_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[dict, Depends(RequirePermission("patient", "delete"))],
) -> dict[str, str]:
    """Soft delete a patient profile."""
    raw_user = getattr(user, "_user", user)
    if not (is_super_admin(raw_user) or is_hospital_admin(raw_user)):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Only system or hospital administrators may delete patient profiles.",
        )
    await verify_patient_access(user, patient_id, db)

    stmt = select(Patient).where(Patient.id == patient_id)
    res = await db.scalars(stmt)
    patient = res.first()
    if not patient or patient.is_deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Patient {patient_id} not found.",
        )

    patient.is_deleted = True
    patient.deleted_at = datetime.now(timezone.utc)
    await db.commit()

    # Invalidate cache
    cache = get_cache_service()
    await cache.delete(f"patient:{patient_id}")
    await cache.invalidate_pattern("patients:*")

    acting_user_id = uuid.UUID(user["id"]) if isinstance(user.get("id"), str) else user.get("id")
    await log_audit_event(
        db=db,
        action="patient.delete",
        resource_type="patient",
        resource_id=patient.id,
        user_id=acting_user_id,
        module="core",
        new_values={"is_deleted": True, "deleted_at": str(patient.deleted_at)},
    )

    return {"message": f"Patient {patient_id} successfully deleted."}


# ── 7. Patient Identifiers Endpoints ─────────────────────────────────────────
@router.post(
    "/{patient_id}/identifiers",
    response_model=PatientIdentifierRead,
    status_code=status.HTTP_201_CREATED,
    summary="Add patient identifier",
    description="Adds a new identifier (e.g. MRN, SSN, Passport) to a patient profile.",
)
async def add_patient_identifier(
    patient_id: uuid.UUID,
    request: PatientIdentifierCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[dict, Depends(RequirePermission("patient", "update"))],
) -> PatientIdentifierRead:
    """Add a new identifier to a patient profile."""
    await verify_patient_access(user, patient_id, db)
    stmt = select(Patient).where(Patient.id == patient_id)
    res = await db.scalars(stmt)
    patient = res.first()
    if not patient or patient.is_deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Patient {patient_id} not found.")

    data = request.model_dump(exclude_unset=True)
    data["patient_id"] = patient_id
    if not data.get("mpi_id") and patient.mpi_id:
        data["mpi_id"] = patient.mpi_id
    if not data.get("hospital_id") and patient.hospital_id:
        data["hospital_id"] = patient.hospital_id

    identifier = PatientIdentifier(**data)
    db.add(identifier)
    await db.commit()
    await db.refresh(identifier)

    await get_cache_service().delete(f"patient:{patient_id}")

    return PatientIdentifierRead.model_validate(identifier)


@router.get(
    "/{patient_id}/identifiers",
    response_model=list[PatientIdentifierRead],
    status_code=status.HTTP_200_OK,
    summary="List patient identifiers",
    description="Retrieves all active identifiers associated with a patient profile.",
)
async def list_patient_identifiers(
    patient_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[dict, Depends(RequirePermission("patient", "read"))],
) -> list[PatientIdentifierRead]:
    """Fetch patient identifiers."""
    await verify_patient_access(user, patient_id, db)
    stmt = select(PatientIdentifier).where(
        PatientIdentifier.patient_id == patient_id,
        PatientIdentifier.is_deleted.is_(False),
    )
    res = await db.scalars(stmt)
    identifiers = res.all()
    return [PatientIdentifierRead.model_validate(i) for i in identifiers]


@router.delete(
    "/{patient_id}/identifiers/{identifier_id}",
    status_code=status.HTTP_200_OK,
    summary="Remove patient identifier",
    description="Soft deletes a patient identifier by UUID.",
)
async def delete_patient_identifier(
    patient_id: uuid.UUID,
    identifier_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[dict, Depends(RequirePermission("patient", "update"))],
) -> dict[str, str]:
    """Soft delete patient identifier."""
    await verify_patient_access(user, patient_id, db)
    stmt = select(PatientIdentifier).where(
        PatientIdentifier.id == identifier_id,
        PatientIdentifier.patient_id == patient_id,
    )
    res = await db.scalars(stmt)
    identifier = res.first()
    if not identifier or identifier.is_deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Identifier {identifier_id} not found.")

    identifier.is_deleted = True
    identifier.deleted_at = datetime.now(timezone.utc)
    await db.commit()

    await get_cache_service().delete(f"patient:{patient_id}")

    return {"message": f"Identifier {identifier_id} successfully deleted."}


# ── 8. Emergency Contacts Endpoints ──────────────────────────────────────────
@router.post(
    "/{patient_id}/emergency-contacts",
    response_model=PatientEmergencyContactRead,
    status_code=status.HTTP_201_CREATED,
    summary="Add emergency contact",
    description="Adds a new emergency contact record to a patient profile.",
)
async def add_emergency_contact(
    patient_id: uuid.UUID,
    request: PatientEmergencyContactCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[dict, Depends(RequirePermission("patient", "update"))],
) -> PatientEmergencyContactRead:
    """Create a new emergency contact for a patient."""
    await verify_patient_access(user, patient_id, db)
    stmt = select(Patient).where(Patient.id == patient_id)
    res = await db.scalars(stmt)
    patient = res.first()
    if not patient or patient.is_deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Patient {patient_id} not found.")

    data = request.model_dump(exclude_unset=True)
    data["patient_id"] = patient_id
    contact = PatientEmergencyContact(**data)
    db.add(contact)
    await db.commit()
    await db.refresh(contact)

    await get_cache_service().delete(f"patient:{patient_id}")

    return PatientEmergencyContactRead.model_validate(contact)


@router.get(
    "/{patient_id}/emergency-contacts",
    response_model=list[PatientEmergencyContactRead],
    status_code=status.HTTP_200_OK,
    summary="List emergency contacts",
    description="Retrieves all active emergency contacts for a patient profile.",
)
async def list_emergency_contacts(
    patient_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[dict, Depends(RequirePermission("patient", "read"))],
) -> list[PatientEmergencyContactRead]:
    """Fetch emergency contacts."""
    await verify_patient_access(user, patient_id, db)
    stmt = select(PatientEmergencyContact).where(
        PatientEmergencyContact.patient_id == patient_id,
        PatientEmergencyContact.is_deleted.is_(False),
    )
    res = await db.scalars(stmt)
    contacts = res.all()
    return [PatientEmergencyContactRead.model_validate(c) for c in contacts]


@router.put(
    "/{patient_id}/emergency-contacts/{contact_id}",
    response_model=PatientEmergencyContactRead,
    status_code=status.HTTP_200_OK,
    summary="Update emergency contact",
    description="Updates emergency contact details.",
)
async def update_emergency_contact(
    patient_id: uuid.UUID,
    contact_id: uuid.UUID,
    request: PatientEmergencyContactUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[dict, Depends(RequirePermission("patient", "update"))],
) -> PatientEmergencyContactRead:
    """Update an existing emergency contact."""
    await verify_patient_access(user, patient_id, db)
    stmt = select(PatientEmergencyContact).where(
        PatientEmergencyContact.id == contact_id,
        PatientEmergencyContact.patient_id == patient_id,
    )
    res = await db.scalars(stmt)
    contact = res.first()
    if not contact or contact.is_deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Emergency contact {contact_id} not found.")

    update_data = request.model_dump(exclude_unset=True)
    for field, val in update_data.items():
        setattr(contact, field, val)

    contact.updated_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(contact)

    await get_cache_service().delete(f"patient:{patient_id}")

    return PatientEmergencyContactRead.model_validate(contact)


@router.delete(
    "/{patient_id}/emergency-contacts/{contact_id}",
    status_code=status.HTTP_200_OK,
    summary="Remove emergency contact",
    description="Soft deletes an emergency contact record.",
)
async def delete_emergency_contact(
    patient_id: uuid.UUID,
    contact_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[dict, Depends(RequirePermission("patient", "update"))],
) -> dict[str, str]:
    """Soft delete emergency contact."""
    await verify_patient_access(user, patient_id, db)
    stmt = select(PatientEmergencyContact).where(
        PatientEmergencyContact.id == contact_id,
        PatientEmergencyContact.patient_id == patient_id,
    )
    res = await db.scalars(stmt)
    contact = res.first()
    if not contact or contact.is_deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Emergency contact {contact_id} not found.")

    contact.is_deleted = True
    contact.deleted_at = datetime.now(timezone.utc)
    await db.commit()

    await get_cache_service().delete(f"patient:{patient_id}")

    return {"message": f"Emergency contact {contact_id} successfully deleted."}


# ── 9. Patient Insurance Endpoints ───────────────────────────────────────────
@router.post(
    "/{patient_id}/insurance",
    response_model=PatientInsuranceRead,
    status_code=status.HTTP_201_CREATED,
    summary="Add insurance policy",
    description="Adds a new health insurance policy record to a patient profile.",
)
async def add_patient_insurance(
    patient_id: uuid.UUID,
    request: PatientInsuranceCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[dict, Depends(RequirePermission("patient", "update"))],
) -> PatientInsuranceRead:
    """Create a new insurance policy for a patient."""
    await verify_patient_access(user, patient_id, db)
    stmt = select(Patient).where(Patient.id == patient_id)
    res = await db.scalars(stmt)
    patient = res.first()
    if not patient or patient.is_deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Patient {patient_id} not found.")

    data = request.model_dump(exclude_unset=True)
    data["patient_id"] = patient_id
    policy = PatientInsurance(**data)
    db.add(policy)
    await db.commit()
    await db.refresh(policy)

    await get_cache_service().delete(f"patient:{patient_id}")

    return PatientInsuranceRead.model_validate(policy)


@router.get(
    "/{patient_id}/insurance",
    response_model=list[PatientInsuranceRead],
    status_code=status.HTTP_200_OK,
    summary="List patient insurance policies",
    description="Retrieves all active insurance policies associated with a patient profile.",
)
async def list_patient_insurance(
    patient_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[dict, Depends(RequirePermission("patient", "read"))],
) -> list[PatientInsuranceRead]:
    """Fetch patient insurance policies."""
    await verify_patient_access(user, patient_id, db)
    stmt = select(PatientInsurance).where(
        PatientInsurance.patient_id == patient_id,
        PatientInsurance.is_deleted.is_(False),
    )
    res = await db.scalars(stmt)
    policies = res.all()
    return [PatientInsuranceRead.model_validate(p) for p in policies]


@router.put(
    "/{patient_id}/insurance/{policy_id}",
    response_model=PatientInsuranceRead,
    status_code=status.HTTP_200_OK,
    summary="Update insurance policy",
    description="Updates an existing patient insurance policy record.",
)
async def update_patient_insurance(
    patient_id: uuid.UUID,
    policy_id: uuid.UUID,
    request: PatientInsuranceUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[dict, Depends(RequirePermission("patient", "update"))],
) -> PatientInsuranceRead:
    """Update patient insurance policy."""
    await verify_patient_access(user, patient_id, db)
    stmt = select(PatientInsurance).where(
        PatientInsurance.id == policy_id,
        PatientInsurance.patient_id == patient_id,
    )
    res = await db.scalars(stmt)
    policy = res.first()
    if not policy or policy.is_deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Insurance policy {policy_id} not found.")

    update_data = request.model_dump(exclude_unset=True)
    for field, val in update_data.items():
        setattr(policy, field, val)

    policy.updated_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(policy)

    await get_cache_service().delete(f"patient:{patient_id}")

    return PatientInsuranceRead.model_validate(policy)


@router.delete(
    "/{patient_id}/insurance/{policy_id}",
    status_code=status.HTTP_200_OK,
    summary="Remove insurance policy",
    description="Soft deletes a patient insurance policy record.",
)
async def delete_patient_insurance(
    patient_id: uuid.UUID,
    policy_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[dict, Depends(RequirePermission("patient", "update"))],
) -> dict[str, str]:
    """Soft delete patient insurance policy."""
    await verify_patient_access(user, patient_id, db)
    stmt = select(PatientInsurance).where(
        PatientInsurance.id == policy_id,
        PatientInsurance.patient_id == patient_id,
    )
    res = await db.scalars(stmt)
    policy = res.first()
    if not policy or policy.is_deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Insurance policy {policy_id} not found.")

    policy.is_deleted = True
    policy.deleted_at = datetime.now(timezone.utc)
    await db.commit()

    await get_cache_service().delete(f"patient:{patient_id}")

    return {"message": f"Insurance policy {policy_id} successfully deleted."}
