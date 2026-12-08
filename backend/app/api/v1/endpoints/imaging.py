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

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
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
    raw_user = getattr(current_user, "_user", current_user)
    if is_researcher(raw_user) or is_patient(raw_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Only clinical providers and administrators can register imaging studies.",
        )
    await verify_patient_access(current_user, study_in.patient_id, db)

    user_id = current_user.id
    study = ImagingStudy(
        study_instance_uid=study_in.study_instance_uid,
        study_number=study_in.study_number,
        patient_id=study_in.patient_id,
        encounter_id=study_in.encounter_id,
        hospital_id=study_in.hospital_id or getattr(raw_user, "hospital_id", None),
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
        details={"study_number": study.study_number, "modality": study.modality, "body_part": study.body_part, "patient_id": str(study.patient_id)},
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
    raw_user = getattr(current_user, "_user", current_user)
    if is_researcher(raw_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Researchers cannot access clinical imaging studies.",
        )

    stmt = select(ImagingStudy).where(ImagingStudy.is_deleted == False)

    if is_patient(raw_user):
        p_id = await get_patient_id_for_user(raw_user, db)
        if not p_id:
            return {"items": [], "total": 0, "page": page, "page_size": page_size, "total_pages": 0}
        stmt = stmt.where(ImagingStudy.patient_id == p_id)
    elif (is_doctor(raw_user) or is_hospital_admin(raw_user)) and getattr(raw_user, "hospital_id", None):
        stmt = stmt.where(ImagingStudy.hospital_id == raw_user.hospital_id)
        if patient_id:
            stmt = stmt.where(ImagingStudy.patient_id == patient_id)
    elif patient_id:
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
    total = (await db.execute(count_stmt)).scalar() or 0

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
    raw_user = getattr(current_user, "_user", current_user)
    if is_researcher(raw_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Researchers cannot access clinical imaging studies.",
        )

    stmt = select(ImagingStudy).where(ImagingStudy.id == study_id, ImagingStudy.is_deleted == False)
    study = (await db.execute(stmt)).scalar_one_or_none()
    if not study:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Imaging study not found")

    if study.patient_id:
        await verify_patient_access(current_user, study.patient_id, db)
        try:
            await log_patient_access_audit(
                db=db,
                user_id=current_user.id,
                patient_id=study.patient_id,
                action="imaging_study.read",
                details={"study_id": str(study.id), "study_number": study.study_number},
            )
        except Exception as exc:
            logger.debug("Imaging access audit notice: %s", exc)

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
    raw_user = getattr(current_user, "_user", current_user)
    if is_researcher(raw_user) or is_patient(raw_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Only clinical providers and administrators can update imaging studies.",
        )

    stmt = select(ImagingStudy).where(ImagingStudy.id == study_id, ImagingStudy.is_deleted == False)
    study = (await db.execute(stmt)).scalar_one_or_none()
    if not study:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Imaging study not found")

    if study.patient_id:
        await verify_patient_access(current_user, study.patient_id, db)

    user_id = current_user.id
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
    raw_user = getattr(current_user, "_user", current_user)
    if is_researcher(raw_user) or is_patient(raw_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Only clinical providers and administrators can create imaging series.",
        )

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
    raw_user = getattr(current_user, "_user", current_user)
    if is_researcher(raw_user) or is_patient(raw_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Only clinical providers and administrators can register image instances.",
        )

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
    raw_user = getattr(current_user, "_user", current_user)
    if is_researcher(raw_user) or is_patient(raw_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Only clinical providers and radiologists can record imaging reports.",
        )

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
    raw_user = getattr(current_user, "_user", current_user)
    if is_researcher(raw_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Researchers cannot access clinical radiology reports.",
        )

    stmt = select(ImagingReport).where(ImagingReport.is_deleted == False)

    if is_patient(raw_user):
        p_id = await get_patient_id_for_user(raw_user, db)
        if not p_id:
            return {"items": [], "total": 0, "page": page, "page_size": page_size, "total_pages": 0}
        stmt = stmt.join(ImagingStudy, ImagingReport.study_id == ImagingStudy.id).where(ImagingStudy.patient_id == p_id)
    elif (is_doctor(raw_user) or is_hospital_admin(raw_user)) and getattr(raw_user, "hospital_id", None):
        stmt = stmt.join(ImagingStudy, ImagingReport.study_id == ImagingStudy.id).where(ImagingStudy.hospital_id == raw_user.hospital_id)

    if study_id:
        stmt = stmt.where(ImagingReport.study_id == study_id)
    if radiologist_id:
        stmt = stmt.where(ImagingReport.radiologist_id == radiologist_id)
    if status:
        stmt = stmt.where(ImagingReport.status == status.lower().strip())

    count_stmt = select(func.count()).select_from(stmt.subquery())
    total = (await db.execute(count_stmt)).scalar() or 0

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


# ── 4. RSNA Chest X-Ray Pneumonia Deep Learning Inference ──────────────────────
@router.post(
    "/pneumonia/predict",
    summary="RSNA Chest X-Ray Pneumonia Deep Learning Inference",
    description="Executes trained PyTorch CNN on uploaded Chest X-ray to screen for pneumonia with Grad-CAM explainability.",
)
async def predict_chest_xray_pneumonia(
    file: Annotated[UploadFile, File(description="Chest X-Ray image file (PNG, JPEG, etc.)")],
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    patient_id: Annotated[Optional[uuid.UUID], Query(description="Optional target patient ID")] = None,
):
    """Run pneumonia detection on chest radiograph using authentic RSNA model."""
    raw_user = getattr(current_user, "_user", current_user)
    if is_researcher(raw_user) or is_patient(raw_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Clinical imaging AI tools are restricted to licensed physicians and clinical staff.",
        )
    if patient_id:
        await verify_patient_access(current_user, patient_id, db)

    if not file or not file.filename:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Valid radiograph image file must be uploaded.")

    content = await file.read()
    if not content:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded file is empty.")

    from app.services.prediction.service import get_disease_prediction_service
    service = get_disease_prediction_service()
    try:
        result = service.predict_image(image_bytes=content, filename=file.filename)
        await log_audit_event(
            db,
            user_id=current_user.id,
            action="predict.pneumonia_rsna",
            resource="imaging_ai",
            resource_id=file.filename,
            details={"patient_id": str(patient_id) if patient_id else None, "prediction": result.prediction},
        )
        return result
    except HTTPException:
        raise
    except RuntimeError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    except Exception as exc:
        logger.exception("Inference error for RSNA pneumonia prediction: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Inference failed: {exc}",
        ) from exc

