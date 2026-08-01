"""
Pydantic DTO Schemas for Synchronization triggers, job status, and history.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field


class SyncJobTriggerRequest(BaseModel):
    """Request payload for triggering a sync job manually."""

    sync_mode: str = Field("incremental", description="Sync mode: initial, incremental, delta")
    batch_size: int = Field(500, ge=1, le=10000)
    watermark_override: Optional[str] = Field(None, description="Optional watermark start override value")
    conflict_strategy: str = Field("timestamp_wins", description="Conflict resolution strategy: source_wins, target_wins, timestamp_wins, manual_flag")


class SyncJobRead(BaseModel):
    """Response DTO for synchronization job executions."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    connector_id: uuid.UUID
    hospital_id: uuid.UUID
    sync_mode: str
    status: str
    total_records: int = 0
    created_records: int = 0
    updated_records: int = 0
    skipped_records: int = 0
    failed_records: int = 0
    dlq_records: int = 0
    duration_ms: float = 0.0
    throughput: float = 0.0
    error_log: list[Any] = Field(default_factory=list)
    watermark_start: Optional[str] = None
    watermark_end: Optional[str] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None


class SyncStatusResponse(BaseModel):
    """Response DTO for sync status checks."""

    job_id: uuid.UUID
    connector_id: uuid.UUID
    status: str
    sync_mode: str
    total_records: int
    processed_records: int
    error_count: int
    duration_ms: float
    throughput_records_per_sec: float
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class SyncHistoryPaginatedResponse(BaseModel):
    """Paginated response payload for sync history log list."""

    items: list[SyncJobRead]
    total: int = Field(..., ge=0)
    page: int = Field(..., ge=1)
    size: int = Field(..., ge=1)
    pages: int = Field(..., ge=0)
