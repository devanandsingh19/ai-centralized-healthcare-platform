"""
Document Processing Pipeline REST API Endpoints.

Provides endpoints for launching asynchronous document processing jobs, tracking real-time progress across 7 pipeline stages,
retrying failed jobs, cancelling queued jobs, and applying clinician-approved outputs to patient charts.
"""

from __future__ import annotations

import logging
import math
import uuid
from typing import Annotated, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.session import get_db
from app.models.security.user import User
from app.schemas.ai.document_pipeline import (
    ApplyPipelineDataRequest,
    ApplyPipelineDataResult,
    PipelineJobPaginatedResponse,
    PipelineProcessingJobRead,
    PipelineRetryJobRequest,
    StartPipelineProcessingRequest,
)
from app.security import get_current_active_user
from app.services.audit import log_patient_access_audit
from app.services.document_pipeline.service import get_document_pipeline_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/document-pipeline", tags=["Document Processing Pipeline"])


@router.post(
    "/process",
    response_model=PipelineProcessingJobRead,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Initiate asynchronous document processing pipeline",
    description="Submits a document or raw text for end-to-end processing across 7 workflow stages (Upload -> OCR -> Classification -> Entity Extraction -> Validation -> Structured Mapping -> Manual Review). Executes asynchronously without blocking.",
)
async def process_document_pipeline(
    request: StartPipelineProcessingRequest,
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> PipelineProcessingJobRead:
    """Initiate document processing pipeline asynchronously."""
    service = get_document_pipeline_service()
    try:
        job = await service.start_pipeline(
            db=db,
            document_id=request.document_id,
            raw_text=request.raw_text,
            patient_id=request.patient_id,
            user_id=current_user.id,
        )
        return PipelineProcessingJobRead.model_validate(job)
    except ValueError as e:
        logger.error(f"ValueError in process_document_pipeline: {e}", exc_info=True)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error(f"Failed to initiate pipeline: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to initiate pipeline: {str(e)}",
        )


@router.get(
    "/jobs/{job_id}",
    response_model=PipelineProcessingJobRead,
    status_code=status.HTTP_200_OK,
    summary="Get pipeline job status and stage metrics",
    description="Retrieves real-time pipeline status, progress percentage, overall confidence, quality score, and execution diagnostics for every stage.",
)
async def get_pipeline_job_status(
    job_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> PipelineProcessingJobRead:
    """Get single pipeline job by ID."""
    service = get_document_pipeline_service()
    job = await service.get_job(db, job_id)
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Pipeline processing job {job_id} not found.",
        )
    return PipelineProcessingJobRead.model_validate(job)


@router.get(
    "/jobs",
    response_model=PipelineJobPaginatedResponse,
    status_code=status.HTTP_200_OK,
    summary="List document processing pipeline jobs",
    description="Retrieves a paginated list of pipeline jobs with optional status or patient filtering.",
)
async def list_pipeline_jobs(
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    status: Optional[str] = Query(default=None, description="Filter by status (QUEUED, PROCESSING, PENDING_REVIEW, COMPLETED, FAILED, CANCELLED)"),
    patient_id: Optional[uuid.UUID] = Query(default=None, description="Filter by patient ID"),
    page: int = Query(default=1, ge=1, description="Page index"),
    size: int = Query(default=20, ge=1, le=100, description="Page size"),
) -> PipelineJobPaginatedResponse:
    """Retrieve paginated list of pipeline jobs."""
    service = get_document_pipeline_service()
    skip = (page - 1) * size
    items, total = await service.list_jobs(
        db=db,
        status=status,
        patient_id=patient_id,
        skip=skip,
        limit=size,
    )
    pages = math.ceil(total / size) if total > 0 else 0
    return PipelineJobPaginatedResponse(
        items=[PipelineProcessingJobRead.model_validate(i) for i in items],
        total=total,
        page=page,
        size=size,
        pages=pages,
    )


@router.post(
    "/jobs/{job_id}/retry",
    response_model=PipelineProcessingJobRead,
    status_code=status.HTTP_200_OK,
    summary="Retry failed pipeline job",
    description="Re-enqueues a failed or stalled pipeline processing job with exponential backoff.",
)
async def retry_pipeline_job(
    job_id: uuid.UUID,
    request: Optional[PipelineRetryJobRequest] = None,
    current_user: Annotated[User, Depends(get_current_active_user)] = None,
    db: AsyncSession = Depends(get_db),
) -> PipelineProcessingJobRead:
    """Retry a failed pipeline job."""
    service = get_document_pipeline_service()
    try:
        updated_job = await service.retry_job(db=db, job_id=job_id, user_id=current_user.id)
        return PipelineProcessingJobRead.model_validate(updated_job)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retry pipeline job: {str(e)}",
        )


@router.post(
    "/jobs/{job_id}/cancel",
    response_model=PipelineProcessingJobRead,
    status_code=status.HTTP_200_OK,
    summary="Cancel active or queued pipeline job",
    description="Cancels a queued or currently executing document processing pipeline job.",
)
async def cancel_pipeline_job(
    job_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> PipelineProcessingJobRead:
    """Cancel active or queued pipeline job."""
    service = get_document_pipeline_service()
    try:
        cancelled_job = await service.cancel_job(db=db, job_id=job_id, user_id=current_user.id)
        return PipelineProcessingJobRead.model_validate(cancelled_job)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to cancel pipeline job: {str(e)}",
        )


@router.post(
    "/jobs/{job_id}/apply",
    response_model=ApplyPipelineDataResult,
    status_code=status.HTTP_200_OK,
    summary="Manually apply human-approved pipeline output records to patient chart",
    description="Explicit clinician-triggered endpoint to synchronize human-reviewed structured pipeline output records into permanent operational patient database tables.",
)
async def apply_approved_pipeline_data(
    job_id: uuid.UUID,
    request: ApplyPipelineDataRequest,
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ApplyPipelineDataResult:
    """Sync approved pipeline outputs to patient chart."""
    service = get_document_pipeline_service()
    try:
        result = await service.apply_pipeline_results(
            db=db,
            job_id=job_id,
            user_id=current_user.id,
            target_patient_id=request.target_patient_id,
        )
        try:
            await log_patient_access_audit(
                db=db,
                user_id=current_user.id,
                patient_id=request.target_patient_id,
                action="patient.chart.pipeline_sync",
                details={"job_id": str(job_id), "applied_count": getattr(result, "applied_records_count", 0)},
            )
        except Exception as exc:
            logger.debug("Pipeline sync audit notice: %s", exc)

        return result
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to apply pipeline data: {str(e)}",
        )
