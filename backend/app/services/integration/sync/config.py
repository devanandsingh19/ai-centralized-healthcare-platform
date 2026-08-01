"""
Synchronization Engine Configuration Schemas and Enums.
"""

import uuid
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field


class SyncMode(str, Enum):
    """Synchronization modes."""

    INITIAL = "initial"
    INCREMENTAL = "incremental"
    DELTA = "delta"


class SyncJobStatus(str, Enum):
    """Lifecycle status of a synchronization job."""

    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    PARTIAL_SUCCESS = "partial_success"
    FAILED = "failed"
    CANCELLED = "cancelled"


class ConflictStrategy(str, Enum):
    """Conflict resolution strategy."""

    SOURCE_WINS = "source_wins"
    TARGET_WINS = "target_wins"
    TIMESTAMP_WINS = "timestamp_wins"
    MANUAL_FLAG = "manual_flag"


class SyncJobConfig(BaseModel):
    """Configuration model for synchronization jobs."""

    job_id: uuid.UUID = Field(default_factory=uuid.uuid4)
    connector_id: uuid.UUID = Field(default_factory=uuid.uuid4)
    hospital_id: uuid.UUID = Field(default_factory=uuid.uuid4)
    sync_mode: SyncMode = Field(SyncMode.INCREMENTAL, description="Sync mode: initial, incremental, or delta")
    batch_size: int = Field(500, ge=1, le=10000, description="Record batch size")
    cron_schedule: Optional[str] = Field(None, description="Optional cron schedule expression (e.g. '0 */2 * * *')")
    interval_minutes: Optional[int] = Field(15, ge=1, description="Interval in minutes for recurring schedule")
    watermark_column: str = Field("updated_at", description="Watermark column name for incremental sync")
    last_watermark_value: Optional[Any] = Field(None, description="Current high-watermark baseline")
    conflict_strategy: ConflictStrategy = Field(ConflictStrategy.TIMESTAMP_WINS, description="Conflict resolution rule")
    max_retries: int = Field(3, ge=0, le=10, description="Max retry attempts for failed batches before DLQ")
    retry_delay_seconds: float = Field(2.0, ge=0.5, description="Initial retry delay seconds for exponential backoff")
    entity_type: str = Field("patient", description="Primary domain entity type (patient, vitals, encounter, lab)")
