"""
OCR Asynchronous Job Queue and Progress Tracker.

Schedules, executes, and tracks asynchronous OCR jobs in background workers.
"""

from __future__ import annotations

import asyncio
import logging
import uuid
from datetime import datetime, timezone
from typing import TYPE_CHECKING, Optional

if TYPE_CHECKING:
    from app.services.ocr.ocr_service import OCRService

from app.schemas.document.ocr import (
    OCRConfig,
    OCRJobStatus,
    OCRResult,
    OCRStatus,
)

logger = logging.getLogger(__name__)


class OCRJobQueue:
    """In-memory async job queue & status tracker for OCR execution."""

    def __init__(self) -> None:
        self._jobs: dict[str, OCRJobStatus] = {}
        self._results: dict[str, OCRResult] = {}

    def create_job(
        self,
        job_id: str,
        file_name: str,
    ) -> OCRJobStatus:
        """Create and register a new pending job status."""
        job_status = OCRJobStatus(
            job_id=job_id,
            status=OCRStatus.PENDING,
            progress_percent=0,
            message=f"Queued job for file '{file_name}'",
            created_at=datetime.now(timezone.utc),
        )
        self._jobs[job_id] = job_status
        logger.info(f"[OCRJobQueue] Registered new pending job '{job_id}'")
        return job_status

    def update_job_progress(
        self,
        job_id: str,
        status: OCRStatus,
        progress_percent: int,
        message: Optional[str] = None,
        result: Optional[OCRResult] = None,
    ) -> Optional[OCRJobStatus]:
        """Update job status and progress percentage."""
        if job_id not in self._jobs:
            return None

        job = self._jobs[job_id]
        job.status = status
        job.progress_percent = progress_percent
        if message:
            job.message = message
        if result:
            job.result = result
            self._results[job_id] = result
        if status in (OCRStatus.COMPLETED, OCRStatus.FAILED, OCRStatus.CANCELLED):
            job.completed_at = datetime.now(timezone.utc)

        logger.debug(f"[OCRJobQueue] Updated job '{job_id}': status={status.value}, progress={progress_percent}%")
        return job

    def get_job_status(self, job_id: str) -> Optional[OCRJobStatus]:
        """Get status of an active or completed job."""
        return self._jobs.get(job_id)

    def list_jobs(self) -> list[OCRJobStatus]:
        """List all active and recent OCR jobs."""
        return list(self._jobs.values())


_default_ocr_job_queue = OCRJobQueue()


def get_ocr_job_queue() -> OCRJobQueue:
    """Return default singleton OCRJobQueue instance."""
    return _default_ocr_job_queue
