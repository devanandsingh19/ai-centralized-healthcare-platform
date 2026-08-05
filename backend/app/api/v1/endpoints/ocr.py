"""
OCR Infrastructure REST API Endpoints.

Provides REST APIs for submitting document and image files (PDF, JPEG, PNG, TIFF, BMP)
for synchronous or asynchronous OCR text recognition, querying job statuses, and inspecting engine backends.
"""

from __future__ import annotations

import logging
import uuid
from typing import Annotated, Optional

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    Query,
    UploadFile,
    status,
)
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.session import get_db
from app.models.security.user import User
from app.schemas.document.ocr import (
    OCRConfig,
    OCREngineInfo,
    OCREngineType,
    OCRJobStatus,
    OCRResult,
)
from app.security import RequirePermission, get_current_active_user
from app.services.ocr.ocr_service import get_ocr_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/ocr", tags=["OCR Infrastructure"])


@router.post(
    "/process",
    response_model=dict,
    status_code=status.HTTP_200_OK,
    summary="Submit document or image for OCR processing",
    description="Processes uploaded PDF, JPEG, PNG, TIFF, or BMP document for OCR character recognition.",
)
async def process_ocr(
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    file: Annotated[UploadFile, File(description="Target document or image file (PDF, JPEG, PNG, TIFF, BMP)")],
    document_id: Annotated[Optional[uuid.UUID], Form(description="Linked medical document ID")] = None,
    engine: Annotated[OCREngineType, Form(description="Engine selection (tesseract, easyocr, auto, mock)")] = OCREngineType.AUTO,
    async_processing: Annotated[bool, Form(description="Whether to run in background job queue")] = False,
    dpi: Annotated[int, Form(ge=72, le=600)] = 300,
    languages: Annotated[Optional[str], Form(description="Comma-separated language codes e.g. 'en,es'")] = "en",
) -> dict:
    """Submit document file for OCR text extraction."""
    if not file.filename:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded file must have a valid filename")

    content = await file.read()
    if not content:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded file is empty")

    lang_list = [l.strip() for l in languages.split(",")] if languages else ["en"]
    config = OCRConfig(engine=engine, dpi=dpi, languages=lang_list)

    ocr_service = get_ocr_service()

    if async_processing:
        job_status = await ocr_service.submit_async_job(
            file_bytes=content,
            file_name=file.filename,
            document_id=document_id,
            config=config,
            db=db,
        )
        return {
            "message": "OCR job submitted successfully for async background processing",
            "job": job_status.model_dump(),
        }
    else:
        result = await ocr_service.process_document_sync(
            file_bytes=content,
            file_name=file.filename,
            document_id=document_id,
            config=config,
            db=db,
        )
        return {
            "message": "OCR processing completed successfully",
            "result": result.model_dump(),
        }


@router.get(
    "/jobs/{job_id}",
    response_model=OCRJobStatus,
    status_code=status.HTTP_200_OK,
    summary="Get OCR job status and result",
    description="Retrieves the status, progress, and extracted OCR result for a job ID.",
)
async def get_ocr_job(
    job_id: str,
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> OCRJobStatus:
    """Query job status by job ID."""
    ocr_service = get_ocr_service()
    job_status = ocr_service.job_queue.get_job_status(job_id)

    if job_status is not None:
        return job_status

    # Query DB storage fallback
    db_result = await ocr_service.storage.get_job_result(db, job_id)
    if db_result is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"OCR job '{job_id}' not found")

    return OCRJobStatus(
        job_id=db_result.job_id,
        status=db_result.status,
        progress_percent=100 if db_result.status.value == "completed" else 0,
        message=f"Status: {db_result.status.value}",
        created_at=db_result.created_at,
        completed_at=db_result.created_at if db_result.status.value == "completed" else None,
        result=db_result,
    )


@router.get(
    "/jobs",
    response_model=list[OCRJobStatus],
    status_code=status.HTTP_200_OK,
    summary="List active and recent OCR jobs",
    description="Returns a list of all active, pending, or completed background OCR jobs.",
)
async def list_ocr_jobs(
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> list[OCRJobStatus]:
    """List recent OCR jobs."""
    ocr_service = get_ocr_service()
    return ocr_service.job_queue.list_jobs()


@router.get(
    "/engines",
    response_model=list[OCREngineInfo],
    status_code=status.HTTP_200_OK,
    summary="List available OCR engine backends",
    description="Inspects system environment and returns health/availability for Tesseract, EasyOCR, and Mock engines.",
)
async def list_ocr_engines(
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> list[OCREngineInfo]:
    """List OCR engines and availability status."""
    ocr_service = get_ocr_service()
    return ocr_service.factory.list_engine_info()
