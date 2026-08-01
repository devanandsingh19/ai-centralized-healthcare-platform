"""
Sync History Tracking and Metrics Telemetry.
"""

import uuid
from datetime import datetime, timezone
from typing import Any, Optional

from pydantic import BaseModel, Field

from app.services.integration.sync.config import SyncJobStatus, SyncMode


class SyncJobHistory(BaseModel):
    """Value object recording execution telemetry and metrics for a sync job."""

    job_id: uuid.UUID = Field(default_factory=uuid.uuid4)
    connector_id: uuid.UUID = Field(...)
    hospital_id: uuid.UUID = Field(...)
    sync_mode: SyncMode = Field(SyncMode.INCREMENTAL)
    status: SyncJobStatus = Field(SyncJobStatus.PENDING)
    started_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    completed_at: Optional[datetime] = Field(None)
    duration_ms: float = Field(0.0, ge=0.0)
    total_records_extracted: int = Field(0, ge=0)
    records_created: int = Field(0, ge=0)
    records_updated: int = Field(0, ge=0)
    records_skipped: int = Field(0, ge=0)
    records_failed: int = Field(0, ge=0)
    records_dlq: int = Field(0, ge=0)
    throughput_records_per_sec: float = Field(0.0, ge=0.0)
    error_rate_percentage: float = Field(0.0, ge=0.0, le=100.0)
    watermark_start: Optional[Any] = Field(None)
    watermark_end: Optional[Any] = Field(None)
    error_log: list[str] = Field(default_factory=list)


class SyncMetricsTracker:
    """
    Computes performance metrics, error rates, throughput, and sync statistics.
    """

    @classmethod
    def calculate_metrics(cls, history: SyncJobHistory) -> dict[str, Any]:
        """
        Calculate metrics payload for a completed SyncJobHistory instance.

        :param history: SyncJobHistory instance.
        :return: Metrics summary dictionary.
        """
        total = history.total_records_extracted
        failed = history.records_failed + history.records_dlq
        duration_sec = history.duration_ms / 1000.0 if history.duration_ms > 0 else 0.001

        throughput = round(total / duration_sec, 2)
        error_rate = round((failed / total * 100.0), 2) if total > 0 else 0.0

        history.throughput_records_per_sec = throughput
        history.error_rate_percentage = error_rate

        return {
            "job_id": str(history.job_id),
            "connector_id": str(history.connector_id),
            "sync_mode": history.sync_mode.value,
            "status": history.status.value,
            "duration_ms": history.duration_ms,
            "total_extracted": total,
            "created": history.records_created,
            "updated": history.records_updated,
            "skipped": history.records_skipped,
            "failed": history.records_failed,
            "dlq": history.records_dlq,
            "throughput_records_per_sec": throughput,
            "error_rate_percentage": error_rate,
        }
