"""
AI-Assisted Clinical Validation REST API Endpoints.

Provides endpoints for validating medical data payloads against 5 anomaly categories
(Impossible Values, Missing Values, Invalid Dates, Duplicate Fields, Conflicting Values),
generating audit reports, confidence scores, flagging items for manual review, and clinician issue resolutions.
"""

from __future__ import annotations

import math
import uuid
from typing import Annotated, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.session import get_db
from app.models.ai.clinical_validation import AnomalyTypeEnum
from app.models.security.user import User
from app.schemas.ai.clinical_validation import (
    ClinicalValidationReportRead,
    ResolveValidationReportRequest,
    ValidateDataPayloadRequest,
    ValidationReportPaginatedResponse,
)
from app.security import get_current_active_user
from app.services.clinical_validation.service import get_clinical_validation_service

router = APIRouter(prefix="/clinical-validation", tags=["AI-Assisted Clinical Validation"])


@router.post(
    "/validate",
    response_model=ClinicalValidationReportRead,
    status_code=status.HTTP_201_CREATED,
    summary="Validate medical data payload using AI-assisted rules",
    description="Audits clinical data across 5 anomaly categories (Impossible Values, Missing Values, Invalid Dates, Duplicate Fields, Conflicting Values). Generates quality score, confidence score, and flags uncertain values for manual review without modifying operational database records.",
)
async def validate_clinical_data(
    request: ValidateDataPayloadRequest,
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ClinicalValidationReportRead:
    """Run AI-assisted validation on payload and generate audit report."""
    if not request.data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Payload 'data' dictionary must be provided for validation.",
        )

    service = get_clinical_validation_service()
    try:
        report = await service.validate_payload(
            db=db,
            payload=request.data,
            target_type=request.target_type,
            target_id=request.target_id,
            user_id=current_user.id,
        )
        return ClinicalValidationReportRead.model_validate(report)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Clinical validation failed: {str(e)}",
        )


@router.get(
    "/anomaly-types",
    response_model=list[dict[str, str]],
    status_code=status.HTTP_200_OK,
    summary="List supported anomaly detection categories",
    description="Returns the 5 supported anomaly detection categories.",
)
async def list_anomaly_categories(
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> list[dict[str, str]]:
    """List 5 anomaly detection categories."""
    return [
        {"code": item.value, "label": item.value.replace("_", " ").title()}
        for item in AnomalyTypeEnum
    ]


@router.get(
    "",
    response_model=ValidationReportPaginatedResponse,
    status_code=status.HTTP_200_OK,
    summary="List clinical validation audit reports",
    description="Retrieves a paginated list of validation reports with optional filtering by status or review_required flag.",
)
async def list_validation_reports(
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    status: Optional[str] = Query(default=None, description="Filter by status (PASSED, FAILED, NEEDS_MANUAL_REVIEW, WARNING)"),
    review_required: Optional[bool] = Query(default=None, description="Filter by review_required flag"),
    page: int = Query(default=1, ge=1, description="Page index"),
    size: int = Query(default=20, ge=1, le=100, description="Page size"),
) -> ValidationReportPaginatedResponse:
    """Retrieve paginated validation reports."""
    service = get_clinical_validation_service()
    skip = (page - 1) * size
    items, total = await service.list_reports(
        db=db,
        status=status,
        review_required=review_required,
        skip=skip,
        limit=size,
    )
    pages = math.ceil(total / size) if total > 0 else 0
    return ValidationReportPaginatedResponse(
        items=[ClinicalValidationReportRead.model_validate(i) for i in items],
        total=total,
        page=page,
        size=size,
        pages=pages,
    )


@router.get(
    "/{report_id}",
    response_model=ClinicalValidationReportRead,
    status_code=status.HTTP_200_OK,
    summary="Get clinical validation report details",
    description="Retrieves a validation audit report with all detected issue items, scores, and review flags.",
)
async def get_validation_report(
    report_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ClinicalValidationReportRead:
    """Get single validation report by ID."""
    service = get_clinical_validation_service()
    report = await service.get_report(db, report_id)
    if not report:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Clinical validation report {report_id} not found.",
        )
    return ClinicalValidationReportRead.model_validate(report)


@router.patch(
    "/{report_id}/resolve",
    response_model=ClinicalValidationReportRead,
    status_code=status.HTTP_200_OK,
    summary="Submit clinician resolutions for flagged validation issues",
    description="Allows clinicians or medical staff to review, approve, correct, or dismiss flagged validation issues.",
)
async def resolve_validation_report(
    report_id: uuid.UUID,
    request: ResolveValidationReportRequest,
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ClinicalValidationReportRead:
    """Process clinician issue resolutions."""
    service = get_clinical_validation_service()
    try:
        updated_report = await service.resolve_report(
            db=db,
            report_id=report_id,
            review_notes=request.review_notes,
            issue_resolutions=request.issue_resolutions,
            reviewer_id=current_user.id,
        )
        return ClinicalValidationReportRead.model_validate(updated_report)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process resolution: {str(e)}",
        )
