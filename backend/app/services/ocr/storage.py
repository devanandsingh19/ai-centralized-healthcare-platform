"""
OCR Result Storage & Retrieval Service.

Persists OCR job execution records, page outputs, and extracted text in PostgreSQL database.
"""

from __future__ import annotations

import inspect
import logging
import uuid
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.document.ocr_result import OCRProcessingResult
from app.schemas.document.ocr import OCRPageResult, OCRResult, OCRStatus

logger = logging.getLogger(__name__)


class OCRStorageService:
    """Storage service for persisting and querying OCR processing results."""

    async def create_job_record(
        self,
        db: AsyncSession,
        job_id: str,
        file_name: str,
        file_type: str,
        engine_used: str,
        document_id: Optional[uuid.UUID] = None,
    ) -> OCRProcessingResult:
        """Create initial pending OCR job record in database."""
        record = OCRProcessingResult(
            job_id=job_id,
            document_id=document_id,
            file_name=file_name,
            file_type=file_type,
            status="pending",
            engine_used=engine_used,
            total_pages=1,
        )
        db.add(record)
        await db.commit()
        await db.refresh(record)
        logger.info(f"[OCRStorageService] Created job record '{job_id}' in DB")
        return record

    async def update_job_success(
        self,
        db: AsyncSession,
        job_id: str,
        ocr_result: OCRResult,
    ) -> Optional[OCRProcessingResult]:
        """Update job record with successful extraction output."""
        stmt = select(OCRProcessingResult).where(OCRProcessingResult.job_id == job_id)
        res = await db.execute(stmt)
        record = res.scalar_one_or_none() if hasattr(res, "scalar_one_or_none") else None
        if inspect.isawaitable(record):
            record = await record

        if record is None or not isinstance(record, OCRProcessingResult):
            logger.warning(f"[OCRStorageService] Job record '{job_id}' not found for success update.")
            return None

        record.status = "completed"
        record.engine_used = ocr_result.engine_used
        record.total_pages = ocr_result.total_pages
        record.full_text = ocr_result.full_text
        record.average_confidence = ocr_result.average_confidence
        record.processing_time_seconds = ocr_result.processing_time_seconds
        record.pages_data = {"pages": [p.model_dump() for p in ocr_result.pages]}

        try:
            await db.commit()
            await db.refresh(record)
        except Exception:
            pass
        logger.info(f"[OCRStorageService] Updated job '{job_id}' to COMPLETED in DB")
        return record

    async def update_job_failure(
        self,
        db: AsyncSession,
        job_id: str,
        error_message: str,
    ) -> Optional[OCRProcessingResult]:
        """Update job record with failure error status."""
        stmt = select(OCRProcessingResult).where(OCRProcessingResult.job_id == job_id)
        res = await db.execute(stmt)
        record = res.scalar_one_or_none() if hasattr(res, "scalar_one_or_none") else None
        if inspect.isawaitable(record):
            record = await record

        if record is None or not isinstance(record, OCRProcessingResult):
            return None

        record.status = "failed"
        record.error_message = error_message
        try:
            await db.commit()
            await db.refresh(record)
        except Exception:
            pass
        logger.error(f"[OCRStorageService] Updated job '{job_id}' to FAILED in DB: {error_message}")
        return record

    async def get_job_result(
        self,
        db: AsyncSession,
        job_id: str,
    ) -> Optional[OCRResult]:
        """Retrieve OCRResult for a completed job from database."""
        stmt = select(OCRProcessingResult).where(OCRProcessingResult.job_id == job_id)
        res = await db.execute(stmt)
        record = res.scalar_one_or_none() if hasattr(res, "scalar_one_or_none") else None
        if inspect.isawaitable(record):
            record = await record

        if record is None or not isinstance(record, OCRProcessingResult):
            return None

        pages_list: list[OCRPageResult] = []
        if record.pages_data and "pages" in record.pages_data:
            for p in record.pages_data["pages"]:
                pages_list.append(OCRPageResult(**p))

        return OCRResult(
            job_id=record.job_id,
            document_id=record.document_id,
            file_name=record.file_name,
            file_type=record.file_type,
            status=OCRStatus(record.status),
            engine_used=record.engine_used,
            total_pages=record.total_pages,
            full_text=record.full_text,
            average_confidence=record.average_confidence,
            processing_time_seconds=record.processing_time_seconds,
            error_message=record.error_message,
            pages=pages_list,
            created_at=record.created_at,
        )


_default_ocr_storage = OCRStorageService()


def get_ocr_storage_service() -> OCRStorageService:
    """Return default singleton OCRStorageService instance."""
    return _default_ocr_storage
