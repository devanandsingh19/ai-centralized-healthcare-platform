"""
Structured Medical Data Extraction REST API Endpoints.

Provides endpoints for converting OCR output text into structured healthcare records
(Patient, Encounter, Diagnosis, Medication, Lab Result, Observation, Document),
missing field detection, staging for human review, review decisions, and manual application to patient charts.
"""

from __future__ import annotations

import math
import uuid
from typing import Annotated, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.session import get_db
from app.models.ai.structured_extraction import TargetEntityTypeEnum
from app.models.security.user import User
from app.schemas.ai.structured_extraction import (
    ApplyStructuredDataRequest,
    ApplyStructuredDataResult,
    ExtractStructuredDataRequest,
    StructuredExtractionJobRead,
    StructuredExtractionPaginatedResponse,
    StructuredExtractionReviewRequest,
)
from app.security import get_current_active_user
from app.services.structured_extraction.service import get_structured_extraction_service

router = APIRouter(prefix="/structured-extraction", tags=["Structured Medical Data Extraction"])


@router.post(
    "/extract",
    response_model=StructuredExtractionJobRead,
    status_code=status.HTTP_201_CREATED,
    summary="Extract and map OCR text to structured healthcare records",
    description="Converts OCR text or raw document text into 7 target domain schemas (Patient, Encounter, Diagnosis, Medication, Lab Result, Observation, Document). Performs missing field detection and stages results in PENDING_REVIEW status without updating database records automatically.",
)
async def extract_structured_data(
    request: ExtractStructuredDataRequest,
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> StructuredExtractionJobRead:
    """Extract and map OCR text to structured domain records."""
    if not request.ocr_text and not request.document_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Either 'ocr_text' payload or 'document_id' must be provided for structured data extraction.",
        )

    service = get_structured_extraction_service()
    try:
        job = await service.extract_structured_records(
            db=db,
            ocr_text=request.ocr_text,
            document_id=request.document_id,
            patient_id=request.patient_id,
            ocr_job_id=request.ocr_job_id,
            user_id=current_user.id,
        )
        return StructuredExtractionJobRead.model_validate(job)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Structured data extraction failed: {str(e)}",
        )


@router.get(
    "/target-entities",
    response_model=list[dict[str, str]],
    status_code=status.HTTP_200_OK,
    summary="List supported target healthcare entity schemas",
    description="Returns the 7 supported target healthcare domain record schemas.",
)
async def list_target_entity_schemas(
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> list[dict[str, str]]:
    """List supported target entity schemas."""
    return [
        {"code": item.value, "label": item.value.replace("_", " ").title()}
        for item in TargetEntityTypeEnum
    ]


@router.get(
    "",
    response_model=StructuredExtractionPaginatedResponse,
    status_code=status.HTTP_200_OK,
    summary="List staged structured extraction jobs",
    description="Retrieves a paginated list of structured extraction jobs with optional filtering by status or patient_id.",
)
async def list_structured_extraction_jobs(
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    status: Optional[str] = Query(default=None, description="Filter by status (PENDING_REVIEW, APPROVED, REJECTED, PARTIALLY_APPROVED, PROCESSED)"),
    patient_id: Optional[uuid.UUID] = Query(default=None, description="Filter by patient ID"),
    page: int = Query(default=1, ge=1, description="Page index"),
    size: int = Query(default=20, ge=1, le=100, description="Page size"),
) -> StructuredExtractionPaginatedResponse:
    """Retrieve paginated structured extraction jobs."""
    service = get_structured_extraction_service()
    skip = (page - 1) * size
    items, total = await service.list_jobs(
        db=db,
        status=status,
        patient_id=patient_id,
        skip=skip,
        limit=size,
    )
    pages = math.ceil(total / size) if total > 0 else 0
    return StructuredExtractionPaginatedResponse(
        items=[StructuredExtractionJobRead.model_validate(i) for i in items],
        total=total,
        page=page,
        size=size,
        pages=pages,
    )


@router.get(
    "/{job_id}",
    response_model=StructuredExtractionJobRead,
    status_code=status.HTTP_200_OK,
    summary="Get structured extraction job details",
    description="Retrieves a structured extraction job record with all mapped domain records, missing field reports, and review states.",
)
async def get_structured_extraction_job(
    job_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> StructuredExtractionJobRead:
    """Get single structured extraction job by ID."""
    service = get_structured_extraction_service()
    job = await service.get_job(db, job_id)
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Structured extraction job {job_id} not found.",
        )
    return StructuredExtractionJobRead.model_validate(job)


@router.patch(
    "/{job_id}/review",
    response_model=StructuredExtractionJobRead,
    status_code=status.HTTP_200_OK,
    summary="Submit clinician review for structured extractions",
    description="Allows clinicians or medical staff to review, approve, reject, or edit individual mapped healthcare records.",
)
async def review_structured_extraction_job(
    job_id: uuid.UUID,
    request: StructuredExtractionReviewRequest,
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> StructuredExtractionJobRead:
    """Process clinician review decisions."""
    service = get_structured_extraction_service()
    try:
        updated_job = await service.review_job(
            db=db,
            job_id=job_id,
            review_notes=request.review_notes,
            record_reviews=request.record_reviews,
            reviewer_id=current_user.id,
        )
        return StructuredExtractionJobRead.model_validate(updated_job)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process structured review: {str(e)}",
        )


@router.post(
    "/{job_id}/apply",
    response_model=ApplyStructuredDataResult,
    status_code=status.HTTP_200_OK,
    summary="Manually apply approved structured records to patient database",
    description="Explicitly user-triggered endpoint to write clinician-approved structured records to operational patient database tables.",
)
async def apply_approved_structured_records(
    job_id: uuid.UUID,
    request: ApplyStructuredDataRequest,
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ApplyStructuredDataResult:
    """Sync approved structured records into operational patient database."""
    service = get_structured_extraction_service()
    try:
        result = await service.apply_approved_records(
            db=db,
            job_id=job_id,
            user_id=current_user.id,
            target_patient_id=request.target_patient_id,
        )
        return result
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to apply approved records: {str(e)}",
        )
