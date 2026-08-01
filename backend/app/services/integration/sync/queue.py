"""
Retry Queue and Dead Letter Queue (DLQ) Resilience Management.
"""

import time
import uuid
from datetime import datetime, timezone
from typing import Any, Optional

from pydantic import BaseModel, Field


class RetryItem(BaseModel):
    """Value object representing a record or batch queued for retry."""

    item_id: uuid.UUID = Field(default_factory=uuid.uuid4)
    job_id: uuid.UUID = Field(..., description="Parent sync job UUID")
    payload: list[dict[str, Any]] = Field(default_factory=list, description="Failed record batch payload")
    retry_count: int = Field(0, ge=0, description="Current retry attempt counter")
    max_retries: int = Field(3, ge=1, description="Maximum retry limit before moving to DLQ")
    base_delay_seconds: float = Field(2.0, ge=0.5)
    next_retry_timestamp: float = Field(default_factory=time.time)
    last_error: Optional[str] = Field(None)


class DLQItem(BaseModel):
    """Value object representing a permanently failed item in Dead Letter Queue."""

    dlq_id: uuid.UUID = Field(default_factory=uuid.uuid4)
    job_id: uuid.UUID = Field(...)
    connector_id: uuid.UUID = Field(...)
    hospital_id: uuid.UUID = Field(...)
    payload: list[dict[str, Any]] = Field(default_factory=list)
    failure_reason: str = Field(...)
    total_retries_attempted: int = Field(0, ge=0)
    failed_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class RetryQueue:
    """
    Manages exponential backoff retry scheduling for failed sync batches.
    """

    def __init__(self) -> None:
        self._queue: list[RetryItem] = []

    def enqueue(self, item: RetryItem) -> None:
        """Add item to retry queue with calculated exponential backoff delay."""
        item.retry_count += 1
        delay = item.base_delay_seconds * (2 ** (item.retry_count - 1))
        item.next_retry_timestamp = time.time() + delay
        self._queue.append(item)

    def get_ready_items(self) -> list[RetryItem]:
        """Extract items whose retry delay has elapsed."""
        now = time.time()
        ready: list[RetryItem] = []
        remaining: list[RetryItem] = []

        for item in self._queue:
            if item.next_retry_timestamp <= now:
                ready.append(item)
            else:
                remaining.append(item)

        self._queue = remaining
        return ready

    def size(self) -> int:
        return len(self._queue)


class DeadLetterQueue:
    """
    Storage and audit manager for permanently failed records/batches (Dead Letter Queue).
    """

    def __init__(self) -> None:
        self._dlq_items: list[DLQItem] = []

    def push(
        self,
        job_id: uuid.UUID,
        connector_id: uuid.UUID,
        hospital_id: uuid.UUID,
        payload: list[dict[str, Any]],
        failure_reason: str,
        total_retries_attempted: int = 0,
    ) -> DLQItem:
        """Move a permanently failed batch into the Dead Letter Queue."""
        dlq_item = DLQItem(
            job_id=job_id,
            connector_id=connector_id,
            hospital_id=hospital_id,
            payload=payload,
            failure_reason=failure_reason,
            total_retries_attempted=total_retries_attempted,
        )
        self._dlq_items.append(dlq_item)
        return dlq_item

    def list_items(self) -> list[DLQItem]:
        """Return all items in Dead Letter Queue."""
        return list(self._dlq_items)

    def size(self) -> int:
        return len(self._dlq_items)

    def clear(self) -> None:
        """Clear DLQ items."""
        self._dlq_items.clear()
