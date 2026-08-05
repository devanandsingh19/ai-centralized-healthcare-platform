"""
Medical Imaging Metadata REST API Endpoints.

Provides endpoints for:
- Imaging Studies Metadata CRUD (X-Ray, CT, MRI, Ultrasound, PET, ECG)
- Imaging Series & Image Instance File References CRUD
- Radiology Diagnostic Reports CRUD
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
from app.models.core.imaging_instance import ImagingInstance
from app.models.core.imaging_report import ImagingReport
from app.models.core.imaging_series import ImagingSeries
from app.models.core.imaging_study import ImagingStudy
from app.models.security.user import User
from app.schemas.core.imaging_instance import (
    ImagingInstanceCreate,
    ImagingInstancePaginatedResponse,
    ImagingInstanceRead,
)
from app.schemas.core.imaging_report import (
    ImagingReportCreate,
    ImagingReportPaginatedResponse,
    ImagingReportRead,
    ImagingReportUpdate,
)
from app.schemas.core.imaging_series import (
    ImagingSeriesCreate,
    ImagingSeriesPaginatedResponse,
    ImagingSeriesRead,
)
from app.schemas.core.imaging_study import (
    ImagingStudyCreate,
    ImagingStudyPaginatedResponse,
    ImagingStudyRead,
    ImagingStudyUpdate,
)
from app.security import RequirePermission, get_current_active_user
from app.services.audit import log_audit_event

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/imaging", tags=["Medical Imaging Metadata"])


# ── 1. Imaging Studies CRUD ────────────────────────────────────────────────────

@router.post(
    "/studies",
    response_model=ImagingStudyRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create Imaging Study Metadata",
    description="Register an imaging exam session (X-Ray, CT, MRI, Ultrasound, PET, ECG).",
)
async def create_imaging_study(
    study_in: ImagingStudyCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("imaging_study", "create"))],
) -> ImagingStudy:
    """Create imaging study."""
    user_id = current_user.id
    study = ImagingStudy(
        study_instance_uid=study_in.study_instance_uid,
        study_number=study_in.study_number,
        patient_id=study_in.patient_id,
        encounter_id=study_in.encounter_id,
        hospital_id=study_in.hospital_id,
        study_date=study_in.study_date,
        modality=study_in.modality,
        body_part=study_in.body_part,
        ordering_doctor_id=study_in.ordering_doctor_id or user_id,
        radiologist_id=study_in.radiologist_id,
        accession_number=study_in.accession_number,
        procedure_code=study_in.procedure_code,
        procedure_name=study_in.procedure_name,
        number_of_series=study_in.number_of_series,
        number_of_instances=study_in.number_of_instances,
        status=study_in.status,
        clinical_information=study_in.clinical_information,
        created_by=user_id,
        updated_by=user_id,
    )
    db.add(study)
    await db.commit()
    await db.refresh(study)

    await log_audit_event(
        db,
        user_id=user_id,
        action="create",
        resource="imaging_study",
        resource_id=str(study.id),
        details={"study_number": study.study_number, "modality": study.modality, "body_part": study.body_part},
    )
    return study


@router.get(
    "/studies",
    response_model=ImagingStudyPaginatedResponse,
    summary="List Imaging Studies",
    description="Filter imaging studies by patient, modality, body part, or status.",
)
async def list_imaging_studies(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("imaging_study", "read"))],
    patient_id: Optional[uuid.UUID] = Query(None, description="Filter by Patient ID"),
    modality: Optional[str] = Query(None, description="Filter by Modality (X-Ray, CT, MRI, Ultrasound, PET, ECG)"),
    body_part: Optional[str] = Query(None, description="Filter by Body Part"),
    status: Optional[str] = Query(None, description="Filter by status"),
    search: Optional[str] = Query(None, description="Search by study_number or accession_number"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
) -> dict:
    """List imaging studies."""
    stmt = select(ImagingStudy).where(ImagingStudy.is_deleted == False)

    if patient_id:
        stmt = stmt.where(ImagingStudy.patient_id == patient_id)
    if modality:
        stmt = stmt.where(ImagingStudy.modality.ilike(f"%{modality.strip()}%"))
    if body_part:
        stmt = stmt.where(ImagingStudy.body_part.ilike(f"%{body_part.strip()}%"))
    if status:
        stmt = stmt.where(ImagingStudy.status == status.lower().strip())
    if search:
        s = f"%{search.strip()}%"
        stmt = stmt.where(ImagingStudy.study_number.ilike(s) | ImagingStudy.accession_number.ilike(s))

    count_stmt = select(func.count()).select_from(stmt.subquery())
    total = (await db.execute(count_stmt)).scalar_one()

    stmt = stmt.order_by(ImagingStudy.study_date.desc()).offset((page - 1) * page_size).limit(page_size)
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
    "/studies/{study_id}",
    response_model=ImagingStudyRead,
    summary="Get Imaging Study Details",
    description="Get details of an imaging study by ID.",
)
async def get_imaging_study(
    study_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("imaging_study", "read"))],
) -> ImagingStudy:
    """Get imaging study by ID."""
    stmt = select(ImagingStudy).where(ImagingStudy.id == study_id, ImagingStudy.is_deleted == False)
    study = (await db.execute(stmt)).scalar_one_or_none()
    if not study:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Imaging study not found")
    return study


@router.put(
    "/studies/{study_id}",
    response_model=ImagingStudyRead,
    summary="Update Imaging Study Metadata",
    description="Update metadata for an imaging study.",
)
async def update_imaging_study(
    study_id: uuid.UUID,
    study_in: ImagingStudyUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("imaging_study", "update"))],
) -> ImagingStudy:
    """Update imaging study."""
    user_id = current_user.id
    stmt = select(ImagingStudy).where(ImagingStudy.id == study_id, ImagingStudy.is_deleted == False)
    study = (await db.execute(stmt)).scalar_one_or_none()
    if not study:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Imaging study not found")

    update_data = study_in.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(study, field, value)
    study.updated_by = user_id
    study.updated_at = datetime.now(timezone.utc)

    await db.commit()
    await db.refresh(study)

    await log_audit_event(
        db,
        user_id=user_id,
        action="update",
        resource="imaging_study",
        resource_id=str(study.id),
        details={"status": study.status},
    )
    return study


# ── 2. Imaging Series & Instance File References ─────────────────────────────

@router.post(
    "/studies/{study_id}/series",
    response_model=ImagingSeriesRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create Imaging Series",
    description="Create a series acquired during an imaging study.",
)
async def create_imaging_series(
    study_id: uuid.UUID,
    series_in: ImagingSeriesCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("imaging_study", "create"))],
) -> ImagingSeries:
    """Create imaging series."""
    user_id = current_user.id
    series = ImagingSeries(
        study_id=study_id,
        series_instance_uid=series_in.series_instance_uid,
        series_number=series_in.series_number,
        modality=series_in.modality,
        series_description=series_in.series_description,
        body_part_examined=series_in.body_part_examined,
        protocol_name=series_in.protocol_name,
        number_of_instances=series_in.number_of_instances,
        created_by=user_id,
        updated_by=user_id,
    )
    db.add(series)
    await db.commit()
    await db.refresh(series)
    return series


@router.post(
    "/series/{series_id}/instances",
    response_model=ImagingInstanceRead,
    status_code=status.HTTP_201_CREATED,
    summary="Register Imaging Instance File Reference",
    description="Register file storage reference URI for an image slice / frame.",
)
async def create_imaging_instance(
    series_id: uuid.UUID,
    inst_in: ImagingInstanceCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("imaging_study", "create"))],
) -> ImagingInstance:
    """Register imaging instance file reference."""
    user_id = current_user.id
    instance = ImagingInstance(
        series_id=series_id,
        sop_instance_uid=inst_in.sop_instance_uid,
        instance_number=inst_in.instance_number,
        file_reference=inst_in.file_reference,
        mime_type=inst_in.mime_type,
        file_size_bytes=inst_in.file_size_bytes,
        image_position=inst_in.image_position,
        slice_thickness=inst_in.slice_thickness,
        created_by=user_id,
        updated_by=user_id,
    )
    db.add(instance)
    await db.commit()
    await db.refresh(instance)
    return instance


# ── 3. Radiology Diagnostic Reports CRUD ──────────────────────────────────────

@router.post(
    "/reports",
    response_model=ImagingReportRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create Radiology Diagnostic Report",
    description="Record a diagnostic radiology report rendered by a radiologist.",
)
async def create_imaging_report(
    report_in: ImagingReportCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("imaging_study", "create"))],
) -> ImagingReport:
    """Create radiology report."""
    user_id = current_user.id
    report = ImagingReport(
        report_number=report_in.report_number,
        study_id=report_in.study_id,
        radiologist_id=report_in.radiologist_id or user_id,
        status=report_in.status,
        findings=report_in.findings,
        impression=report_in.impression,
        comparison=report_in.comparison,
        reported_at=report_in.reported_at,
        created_by=user_id,
        updated_by=user_id,
    )
    db.add(report)
    await db.commit()
    await db.refresh(report)

    await log_audit_event(
        db,
        user_id=user_id,
        action="create",
        resource="imaging_report",
        resource_id=str(report.id),
        details={"report_number": report.report_number, "status": report.status},
    )
    return report


@router.get(
    "/reports",
    response_model=ImagingReportPaginatedResponse,
    summary="List Radiology Reports",
    description="List radiology reports with pagination.",
)
async def list_imaging_reports(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    _auth: Annotated[bool, Depends(RequirePermission("imaging_study", "read"))],
    study_id: Optional[uuid.UUID] = Query(None, description="Filter by Study ID"),
    radiologist_id: Optional[uuid.UUID] = Query(None, description="Filter by Radiologist ID"),
    status: Optional[str] = Query(None, description="Filter by status"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
) -> dict:
    """List radiology reports."""
    stmt = select(ImagingReport).where(ImagingReport.is_deleted == False)

    if study_id:
        stmt = stmt.where(ImagingReport.study_id == study_id)
    if radiologist_id:
        stmt = stmt.where(ImagingReport.radiologist_id == radiologist_id)
    if status:
        stmt = stmt.where(ImagingReport.status == status.lower().strip())

    count_stmt = select(func.count()).select_from(stmt.subquery())
    total = (await db.execute(count_stmt)).scalar_one()

    stmt = stmt.order_by(ImagingReport.reported_at.desc()).offset((page - 1) * page_size).limit(page_size)
    items = (await db.execute(stmt)).scalars().all()

    total_pages = math.ceil(total / page_size) if total > 0 else 0
    return {
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages,
    }
