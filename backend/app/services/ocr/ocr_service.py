"""
OCRService Facade Orchestrator.

Provides high-level unified interface for synchronous and asynchronous OCR processing
across PDF documents and medical image formats (JPEG, PNG, TIFF, BMP).
"""

from __future__ import annotations

import asyncio
import logging
import time
import uuid
from datetime import datetime, timezone
from typing import TYPE_CHECKING, Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.schemas.document.ocr import (
    OCRConfig,
    OCRJobStatus,
    OCRPageResult,
    OCRProcessRequest,
    OCRResult,
    OCRStatus,
)
from app.services.ocr.factory import OCRFactory, get_ocr_factory
from app.services.ocr.format_handlers import (
    ALL_SUPPORTED_EXTENSIONS,
    detect_file_format,
)
from app.services.ocr.job_queue import OCRJobQueue, get_ocr_job_queue
from app.services.ocr.storage import OCRStorageService, get_ocr_storage_service

logger = logging.getLogger(__name__)


class OCRService:
    """High-level service facade for document & image OCR extraction."""

    def __init__(
        self,
        factory: Optional[OCRFactory] = None,
        storage: Optional[OCRStorageService] = None,
        job_queue: Optional[OCRJobQueue] = None,
    ) -> None:
        self.factory = factory or get_ocr_factory()
        self.storage = storage or get_ocr_storage_service()
        self.job_queue = job_queue or get_ocr_job_queue()

    async def process_document_sync(
        self,
        file_bytes: bytes,
        file_name: str,
        document_id: Optional[uuid.UUID] = None,
        config: Optional[OCRConfig] = None,
        db: Optional[AsyncSession] = None,
    ) -> OCRResult:
        """
        Synchronously process document/image file bytes and return OCRResult.

        :param file_bytes: Raw file bytes (PDF, JPEG, PNG, TIFF, BMP).
        :param file_name: File name with extension.
        :param document_id: Optional core medical document ID.
        :param config: OCR execution config.
        :param db: Optional AsyncSession for DB persistence.
        :return: OCRResult model.
        """
        start_time = time.time()
        job_id = f"ocr-job-{uuid.uuid4()}"
        cfg = config or OCRConfig()

        file_type = detect_file_format(file_name, file_bytes)
        if file_type not in ALL_SUPPORTED_EXTENSIONS:
            logger.warning(f"[OCRService] Unsupported or unknown file format '{file_type}' for file '{file_name}'")

        engine = self.factory.get_engine(cfg.engine)
        logger.info(f"[OCRService] Processing '{file_name}' (type={file_type}, engine={engine.name}, job={job_id})")

        # Record initial pending job status
        self.job_queue.create_job(job_id, file_name)
        self.job_queue.update_job_progress(job_id, OCRStatus.PROCESSING, 20, "Executing OCR engine extraction")

        if db is not None:
            try:
                await self.storage.create_job_record(db, job_id, file_name, file_type, engine.name, document_id)
            except Exception as db_err:
                logger.error(f"[OCRService] Failed to create DB job record: {db_err}")

        try:
            pages: list[OCRPageResult] = []
            if file_type == "pdf":
                res_pages = []
                try:
                    import io
                    import pypdf
                    reader = pypdf.PdfReader(io.BytesIO(file_bytes))
                    for idx, page in enumerate(reader.pages, start=1):
                        txt = page.extract_text() or ""
                        if txt.strip():
                            res_pages.append(
                                OCRPageResult(
                                    page_number=idx,
                                    text=txt.strip(),
                                    confidence=0.98,
                                    width=800,
                                    height=1000,
                                    word_boxes=[],
                                )
                            )
                except Exception as p_err:
                    logger.debug(f"[OCRService] pypdf extraction exception: {p_err}")

                if not res_pages:
                    res_pages = await engine.process_pdf_bytes(file_bytes, cfg)
                pages.extend(res_pages)
            else:
                res_pages = await engine.process_image_bytes(file_bytes, file_type, cfg)
                pages.extend(res_pages)

            total_pages = len(pages)
            full_text = "\n\n".join([f"--- PAGE {p.page_number} ---\n" + p.text for p in pages if p.text])
            confidences = [p.confidence for p in pages if p.confidence > 0]
            avg_conf = (sum(confidences) / len(confidences)) if confidences else 0.90
            processing_time = round(time.time() - start_time, 3)

            result = OCRResult(
                job_id=job_id,
                document_id=document_id,
                file_name=file_name,
                file_type=file_type,
                status=OCRStatus.COMPLETED,
                engine_used=engine.name,
                total_pages=total_pages,
                full_text=full_text,
                average_confidence=round(avg_conf, 4),
                processing_time_seconds=processing_time,
                error_message=None,
                pages=pages,
                created_at=datetime.now(timezone.utc),
            )

            # Update queue status & DB persistence
            self.job_queue.update_job_progress(
                job_id, OCRStatus.COMPLETED, 100, "OCR extraction completed successfully", result=result
            )

            if db is not None:
                try:
                    await self.storage.update_job_success(db, job_id, result)
                except Exception as db_err:
                    logger.error(f"[OCRService] Failed to update DB success record: {db_err}")

            return result

        except Exception as err:
            err_msg = f"OCR processing failed for '{file_name}': {err}"
            logger.error(f"[OCRService] {err_msg}", exc_info=True)
            processing_time = round(time.time() - start_time, 3)

            failed_result = OCRResult(
                job_id=job_id,
                document_id=document_id,
                file_name=file_name,
                file_type=file_type,
                status=OCRStatus.FAILED,
                engine_used=engine.name,
                total_pages=1,
                full_text=None,
                average_confidence=None,
                processing_time_seconds=processing_time,
                error_message=str(err),
                pages=[],
                created_at=datetime.now(timezone.utc),
            )

            self.job_queue.update_job_progress(job_id, OCRStatus.FAILED, 100, message=str(err), result=failed_result)

            if db is not None:
                try:
                    await self.storage.update_job_failure(db, job_id, str(err))
                except Exception as db_err:
                    logger.error(f"[OCRService] Failed to update DB failure record: {db_err}")

            return failed_result

    async def submit_async_job(
        self,
        file_bytes: bytes,
        file_name: str,
        document_id: Optional[uuid.UUID] = None,
        config: Optional[OCRConfig] = None,
        db: Optional[AsyncSession] = None,
    ) -> OCRJobStatus:
        """
        Submit document/image for asynchronous OCR processing in background task.

        :return: Initial OCRJobStatus contract.
        """
        job_id = f"ocr-job-{uuid.uuid4()}"
        job_status = self.job_queue.create_job(job_id, file_name)

        # Launch background task
        asyncio.create_task(
            self.process_document_sync(
                file_bytes=file_bytes,
                file_name=file_name,
                document_id=document_id,
                config=config,
                db=db,
            )
        )
        logger.info(f"[OCRService] Launched background async OCR job '{job_id}'")
        return job_status


_default_ocr_service = OCRService()


def get_ocr_service() -> OCRService:
    """Return default singleton OCRService instance."""
    return _default_ocr_service
