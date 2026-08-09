"""
Document Processing Pipeline Service.

Provides asynchronous pipeline execution, job queue management, real-time stage progress status,
retry handling, cancellation, and manual clinician database synchronization.
"""

from __future__ import annotations

import asyncio
import logging
import uuid
from datetime import datetime, timezone
from typing import Any, Optional, Tuple

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database.session import async_session_scope
from app.models.ai.document_pipeline import (
    PipelineJobStatusEnum,
    PipelineProcessingJob,
    PipelineStageEnum,
)
from app.schemas.ai.document_pipeline import ApplyPipelineDataResult
from app.services.document_pipeline.pipeline_manager import DocumentProcessingPipelineManager
from app.services.structured_extraction.service import get_structured_extraction_service

logger = logging.getLogger(__name__)


class DocumentProcessingPipelineService:
    """Service for managing document processing pipeline jobs, status metrics, and database sync."""

    async def start_pipeline(
        self,
        db: AsyncSession,
        document_id: Optional[uuid.UUID] = None,
        raw_text: Optional[str] = None,
        patient_id: Optional[uuid.UUID] = None,
        file_content: Optional[bytes] = None,
        filename: Optional[str] = None,
        user_id: Optional[uuid.UUID] = None,
    ) -> PipelineProcessingJob:
        """
        Create pipeline processing job in QUEUED status and launch background processing task.
        """
        if not document_id and not raw_text and not file_content:
            raise ValueError("Either document_id, raw_text, or file_content must be provided to start pipeline.")

        now = datetime.now(timezone.utc)
        job = PipelineProcessingJob(
            id=uuid.uuid4(),
            document_id=document_id,
            patient_id=patient_id,
            status=PipelineJobStatusEnum.QUEUED.value,
            current_stage=PipelineStageEnum.UPLOAD.value,
            progress_percent=0.0,
            total_stages_count=8,
            completed_stages_count=0,
            retry_count=0,
            max_retries=3,
            review_required=True,
            created_by=user_id,
            created_at=now,
            updated_at=now,
            stage_executions=[],
        )

        db.add(job)
        await db.commit()

        # Launch background task for async pipeline execution
        try:
            loop = asyncio.get_running_loop()
            loop.create_task(
                self._run_pipeline_background(
                    job_id=job.id,
                    raw_text=raw_text,
                    file_content=file_content,
                    filename=filename,
                    user_id=user_id,
                )
            )
        except RuntimeError:
            logger.warning(f"No running event loop to schedule background pipeline for job {job.id}")

        refetched = await self.get_job(db, job.id)
        return refetched if refetched else job

    async def _run_pipeline_background(
        self,
        job_id: uuid.UUID,
        raw_text: Optional[str],
        file_content: Optional[bytes],
        filename: Optional[str],
        user_id: Optional[uuid.UUID],
    ) -> None:
        """Background task running pipeline execution with isolated session."""
        async with async_session_scope() as db:
            try:
                manager = DocumentProcessingPipelineManager()
                await manager.execute_pipeline(
                    db=db,
                    job_id=job_id,
                    raw_text=raw_text,
                    file_content=file_content,
                    filename=filename,
                    user_id=user_id,
                )
            except Exception as e:
                logger.error(f"Background pipeline task failed for job {job_id}: {e}", exc_info=True)

    async def get_job(
        self, db: AsyncSession, job_id: uuid.UUID
    ) -> Optional[PipelineProcessingJob]:
        """Fetch pipeline processing job by ID with stage executions loaded."""
        stmt = (
            select(PipelineProcessingJob)
            .options(selectinload(PipelineProcessingJob.stage_executions))
            .where(
                PipelineProcessingJob.id == job_id,
                PipelineProcessingJob.is_deleted == False,
            )
        )
        res = await db.execute(stmt)
        return res.scalar_one_or_none()

    async def list_jobs(
        self,
        db: AsyncSession,
        status: Optional[str] = None,
        patient_id: Optional[uuid.UUID] = None,
        skip: int = 0,
        limit: int = 50,
    ) -> Tuple[list[PipelineProcessingJob], int]:
        """List pipeline jobs with filtering and pagination."""
        query = select(PipelineProcessingJob).where(PipelineProcessingJob.is_deleted == False)

        if status:
            query = query.where(PipelineProcessingJob.status == status)
        if patient_id:
            query = query.where(PipelineProcessingJob.patient_id == patient_id)

        count_stmt = select(func.count()).select_from(query.subquery())
        total_res = await db.execute(count_stmt)
        total = total_res.scalar_one_or_none() or 0

        query = (
            query.options(selectinload(PipelineProcessingJob.stage_executions))
            .order_by(PipelineProcessingJob.created_at.desc())
            .offset(skip)
            .limit(limit)
        )
        res = await db.execute(query)
        items = list(res.scalars().all())

        return items, total

    async def retry_job(
        self, db: AsyncSession, job_id: uuid.UUID, user_id: uuid.UUID
    ) -> PipelineProcessingJob:
        """Retry a failed or stalled pipeline processing job."""
        job = await self.get_job(db, job_id)
        if not job:
            raise ValueError(f"Pipeline processing job {job_id} not found.")

        job.status = PipelineJobStatusEnum.QUEUED.value
        job.retry_count += 1
        job.error_message = None
        db.add(job)
        await db.commit()

        # Relaunch background pipeline execution
        asyncio.create_task(
            self._run_pipeline_background(
                job_id=job.id,
                raw_text=None,
                file_content=None,
                filename=None,
                user_id=user_id,
            )
        )

        refetched = await self.get_job(db, job_id)
        return refetched if refetched else job

    async def cancel_job(
        self, db: AsyncSession, job_id: uuid.UUID, user_id: uuid.UUID
    ) -> PipelineProcessingJob:
        """Cancel a queued or processing pipeline job."""
        job = await self.get_job(db, job_id)
        if not job:
            raise ValueError(f"Pipeline processing job {job_id} not found.")

        job.status = PipelineJobStatusEnum.CANCELLED.value
        job.error_message = "Pipeline job cancelled by user."
        db.add(job)
        await db.commit()

        refetched = await self.get_job(db, job_id)
        return refetched if refetched else job

    async def apply_pipeline_results(
        self,
        db: AsyncSession,
        job_id: uuid.UUID,
        user_id: uuid.UUID,
        target_patient_id: Optional[uuid.UUID] = None,
    ) -> ApplyPipelineDataResult:
        """Explicitly apply human-approved structured pipeline outputs to operational patient chart."""
        job = await self.get_job(db, job_id)
        if not job:
            raise ValueError(f"Pipeline processing job {job_id} not found.")

        if not job.structured_job_id:
            raise ValueError("Pipeline job does not have an associated structured extraction output to apply.")

        struct_service = get_structured_extraction_service()
        res = await struct_service.apply_approved_records(
            db=db,
            job_id=job.structured_job_id,
            user_id=user_id,
            target_patient_id=target_patient_id or job.patient_id,
        )

        job.status = PipelineJobStatusEnum.COMPLETED.value
        job.progress_percent = 100.0
        job.completed_stages_count = 8
        job.reviewed_by_id = user_id
        job.reviewed_at = datetime.now(timezone.utc)
        db.add(job)
        await db.commit()

        return ApplyPipelineDataResult(
            job_id=job_id,
            patient_id=res.patient_id,
            applied_count=res.applied_count,
            details=res.details,
        )


_document_pipeline_service: Optional[DocumentProcessingPipelineService] = None


def get_document_pipeline_service() -> DocumentProcessingPipelineService:
    """Get singleton instance of DocumentProcessingPipelineService."""
    global _document_pipeline_service
    if _document_pipeline_service is None:
        _document_pipeline_service = DocumentProcessingPipelineService()
    return _document_pipeline_service
