"""
Medical Entity Extraction REST API Endpoints.

Provides endpoints for extracting 11 medical entity types from text/documents,
staging results for human review, processing review decisions, normalizing entities,
and manually applying approved entities to patient charts.
"""

from __future__ import annotations

import math
import uuid
from typing import Annotated, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.session import get_db
from app.models.ai.entity_extraction import EntityTypeEnum, ExtractorTypeEnum
from app.models.security.user import User
from app.schemas.ai.entity_extraction import (
    ApplyApprovedEntitiesRequest,
    ApplyApprovedEntitiesResult,
    ExtractEntitiesRequest,
    ExtractionJobPaginatedResponse,
    ExtractionJobRead,
    ExtractionJobReviewRequest,
    NormalizeEntityRequest,
    NormalizeEntityResponse,
)
from app.security import get_current_active_user
from app.services.entity_extraction.service import get_entity_extraction_service

router = APIRouter(prefix="/entity-extraction", tags=["Medical Entity Extraction"])


@router.post(
    "/extract",
    response_model=ExtractionJobRead,
    status_code=status.HTTP_201_CREATED,
    summary="Extract medical entities from text or document",
    description="Extracts 11 medical entity types (Patient Name, Hospital Name, Doctor Name, Age, Gender, Diagnosis, Medications, Laboratory Values, Vital Signs, Dates, MRN). Staged in PENDING_REVIEW status for human review without automatically modifying patient records.",
)
async def extract_entities(
    request: ExtractEntitiesRequest,
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ExtractionJobRead:
    """Extract, validate, normalize, and stage medical entities."""
    if not request.text and not request.document_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Either 'text' payload or 'document_id' must be provided for entity extraction.",
        )

    service = get_entity_extraction_service()
    try:
        job = await service.extract_and_stage_entities(
            db=db,
            text=request.text,
            document_id=request.document_id,
            patient_id=request.patient_id,
            extractor_type=request.extractor_type,
            user_id=current_user.id,
        )
        return ExtractionJobRead.model_validate(job)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Medical entity extraction failed: {str(e)}",
        )


@router.get(
    "/entity-types",
    response_model=list[dict[str, str]],
    status_code=status.HTTP_200_OK,
    summary="List supported medical entity types",
    description="Returns the 11 supported medical entity extraction categories.",
)
async def list_entity_types(
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> list[dict[str, str]]:
    """List 11 required entity categories."""
    return [
        {"code": item.value, "label": item.value.replace("_", " ").title()}
        for item in EntityTypeEnum
    ]


@router.get(
    "/extractors",
    response_model=list[dict[str, str]],
    status_code=status.HTTP_200_OK,
    summary="List available extraction engines",
    description="Returns supported extraction strategy backend engines.",
)
async def list_extractor_engines(
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> list[dict[str, str]]:
    """List available extractor engine strategies."""
    return [
        {"code": e.value, "label": e.value.replace("_", " ").title()}
        for e in ExtractorTypeEnum
    ]


@router.get(
    "",
    response_model=ExtractionJobPaginatedResponse,
    status_code=status.HTTP_200_OK,
    summary="List staged entity extraction jobs",
    description="Retrieves a paginated list of extraction jobs with optional filtering by status, document_id, or patient_id.",
)
async def list_extraction_jobs(
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    status: Optional[str] = Query(default=None, description="Filter by status (PENDING_REVIEW, APPROVED, REJECTED, PARTIALLY_APPROVED, PROCESSED)"),
    document_id: Optional[uuid.UUID] = Query(default=None, description="Filter by document ID"),
    patient_id: Optional[uuid.UUID] = Query(default=None, description="Filter by patient ID"),
    page: int = Query(default=1, ge=1, description="Page index"),
    size: int = Query(default=20, ge=1, le=100, description="Page size"),
) -> ExtractionJobPaginatedResponse:
    """Retrieve paginated extraction jobs."""
    service = get_entity_extraction_service()
    skip = (page - 1) * size
    items, total = await service.list_jobs(
        db=db,
        status=status,
        document_id=document_id,
        patient_id=patient_id,
        skip=skip,
        limit=size,
    )
    pages = math.ceil(total / size) if total > 0 else 0
    return ExtractionJobPaginatedResponse(
        items=[ExtractionJobRead.model_validate(i) for i in items],
        total=total,
        page=page,
        size=size,
        pages=pages,
    )


@router.get(
    "/{job_id}",
    response_model=ExtractionJobRead,
    status_code=status.HTTP_200_OK,
    summary="Get extraction job details",
    description="Retrieves an entity extraction job record with all extracted, validated, and normalized entities.",
)
async def get_extraction_job(
    job_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ExtractionJobRead:
    """Get single extraction job by ID."""
    service = get_entity_extraction_service()
    job = await service.get_job(db, job_id)
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Extraction job {job_id} not found.",
        )
    return ExtractionJobRead.model_validate(job)


@router.patch(
    "/{job_id}/review",
    response_model=ExtractionJobRead,
    status_code=status.HTTP_200_OK,
    summary="Submit human review for extracted entities",
    description="Allows clinicians or staff to review, approve, reject, or modify individual extracted entities.",
)
async def review_extraction_job(
    job_id: uuid.UUID,
    request: ExtractionJobReviewRequest,
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ExtractionJobRead:
    """Process human review decisions."""
    service = get_entity_extraction_service()
    try:
        updated_job = await service.review_job(
            db=db,
            job_id=job_id,
            review_notes=request.review_notes,
            entity_reviews=request.entity_reviews,
            reviewer_id=current_user.id,
        )
        return ExtractionJobRead.model_validate(updated_job)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process review: {str(e)}",
        )


@router.post(
    "/{job_id}/apply",
    response_model=ApplyApprovedEntitiesResult,
    status_code=status.HTTP_200_OK,
    summary="Manually apply human-approved entities to patient record",
    description="Explicitly user-triggered endpoint to save human-approved diagnoses, vitals, prescriptions, or lab results into permanent patient charts.",
)
async def apply_approved_entities(
    job_id: uuid.UUID,
    request: ApplyApprovedEntitiesRequest,
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ApplyApprovedEntitiesResult:
    """Sync human-approved entities into operational patient records."""
    service = get_entity_extraction_service()
    try:
        result = await service.apply_approved_entities(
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
            detail=f"Failed to apply approved entities to patient chart: {str(e)}",
        )


@router.post(
    "/normalize",
    response_model=NormalizeEntityResponse,
    status_code=status.HTTP_200_OK,
    summary="Validate and normalize raw entity text",
    description="Direct utility endpoint to normalize raw clinical strings into canonical JSON structures and perform validation checks.",
)
async def normalize_entity(
    request: NormalizeEntityRequest,
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> NormalizeEntityResponse:
    """Normalize and validate a raw entity string on-the-fly."""
    service = get_entity_extraction_service()
    return service.normalize_and_validate_entity(
        entity_type=request.entity_type,
        raw_value=request.raw_value,
    )
