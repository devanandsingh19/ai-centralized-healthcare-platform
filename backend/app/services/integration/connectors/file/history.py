"""
Import Progress Tracking and Ingestion History.
"""

import uuid
from collections.abc import Callable
from datetime import datetime, timezone
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class ImportStatus(str, Enum):
    """Lifecycle status of a batch file import job."""

    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"


class ImportJobProgress(BaseModel):
    """Value object capturing current real-time import progress and statistics."""

    job_id: uuid.UUID = Field(default_factory=uuid.uuid4)
    file_name: str = Field("unknown_file")
    status: ImportStatus = Field(ImportStatus.PENDING)
    total_records: int = Field(0, ge=0)
    processed_records: int = Field(0, ge=0)
    successful_records: int = Field(0, ge=0)
    failed_records: int = Field(0, ge=0)
    duplicate_records: int = Field(0, ge=0)
    batch_count: int = Field(0, ge=0)
    progress_percentage: float = Field(0.0, ge=0.0, le=100.0)
    error_messages: list[str] = Field(default_factory=list)
    started_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    completed_at: Optional[datetime] = Field(None)


class ImportHistoryTracker:
    """
    Tracks and updates file import progress metrics and notifies progress subscribers.
    """

    def __init__(self, file_name: str = "import_file") -> None:
        self.progress = ImportJobProgress(file_name=file_name)
        self._callbacks: list[Callable[[ImportJobProgress], None]] = []

    def register_progress_callback(self, callback: Callable[[ImportJobProgress], None]) -> None:
        """Register a callback subscriber to receive real-time progress updates."""
        self._callbacks.append(callback)

    def start_job(self, total_records: int = 0) -> None:
        """Mark job as started with estimated total records."""
        self.progress.status = ImportStatus.IN_PROGRESS
        self.progress.total_records = total_records
        self.progress.started_at = datetime.now(timezone.utc)
        self._notify()

    def update_batch_progress(self, batch_success: int, batch_failed: int = 0, batch_duplicates: int = 0) -> None:
        """Increment record counters for a completed batch."""
        self.progress.batch_count += 1
        self.progress.successful_records += batch_success
        self.progress.failed_records += batch_failed
        self.progress.duplicate_records += batch_duplicates
        self.progress.processed_records += (batch_success + batch_failed + batch_duplicates)

        if self.progress.total_records > 0:
            pct = (self.progress.processed_records / self.progress.total_records) * 100.0
            self.progress.progress_percentage = min(round(pct, 2), 100.0)

        self._notify()

    def record_error(self, message: str) -> None:
        """Log an error message on the progress tracker."""
        self.progress.error_messages.append(message)
        self._notify()

    def complete_job(self) -> None:
        """Mark job as successfully completed."""
        self.progress.status = ImportStatus.COMPLETED
        self.progress.progress_percentage = 100.0
        self.progress.completed_at = datetime.now(timezone.utc)
        self._notify()

    def fail_job(self, reason: str) -> None:
        """Mark job as failed with reason."""
        self.progress.status = ImportStatus.FAILED
        self.progress.error_messages.append(reason)
        self.progress.completed_at = datetime.now(timezone.utc)
        self._notify()

    def _notify(self) -> None:
        """Notify registered progress subscribers."""
        for cb in self._callbacks:
            try:
                cb(self.progress)
            except Exception:
                pass
