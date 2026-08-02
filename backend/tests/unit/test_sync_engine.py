"""
Unit tests for Synchronization Engine, Sync Modes, Delta Sync, Conflict Resolution, Idempotency, Queues, History, Metrics, and Scheduler.
"""

import uuid

import pytest

from app.services.integration.sync import (
    ConflictResolver,
    ConflictStrategy,
    DeadLetterQueue,
    DeltaSyncEngine,
    IdempotentProcessor,
    RetryItem,
    RetryQueue,
    SyncEngine,
    SyncJobConfig,
    SyncJobHistory,
    SyncJobScheduler,
    SyncJobStatus,
    SyncMetricsTracker,
    SyncMode,
)


@pytest.fixture
def base_sync_config():
    """Return base SyncJobConfig payload."""
    return SyncJobConfig(
        job_id=uuid.uuid4(),
        connector_id=uuid.uuid4(),
        hospital_id=uuid.uuid4(),
        sync_mode=SyncMode.INITIAL,
        batch_size=50,
        conflict_strategy=ConflictStrategy.TIMESTAMP_WINS,
    )


@pytest.mark.asyncio
async def test_initial_sync_job_execution(base_sync_config):
    """Verify initial sync mode extracts and processes baseline records."""
    engine = SyncEngine()

    source_records = [
        {"id": "PAT-101", "name": "Alice Smith", "updated_at": "2026-08-01T10:00:00Z"},
        {"id": "PAT-102", "name": "Bob Jones", "updated_at": "2026-08-01T11:00:00Z"},
    ]

    history = await engine.run_sync_job(
        config=base_sync_config,
        source_records=source_records,
    )

    assert history.status == SyncJobStatus.SUCCESS
    assert history.total_records_extracted == 2
    assert history.records_created == 2
    assert history.records_skipped == 0
    assert history.duration_ms > 0.0


@pytest.mark.asyncio
async def test_incremental_sync_watermark_progression():
    """Verify incremental sync mode advances watermark checkpoint."""
    engine = SyncEngine()
    config = SyncJobConfig(
        sync_mode=SyncMode.INCREMENTAL,
        watermark_column="updated_at",
        last_watermark_value="2026-08-01T09:00:00Z",
    )

    source_records = [
        {"id": "PAT-101", "name": "Alice", "updated_at": "2026-08-01T10:00:00Z"},
        {"id": "PAT-102", "name": "Bob", "updated_at": "2026-08-01T12:30:00Z"},
    ]

    history = await engine.run_sync_job(config=config, source_records=source_records)
    assert history.status == SyncJobStatus.SUCCESS
    assert history.watermark_start == "2026-08-01T09:00:00Z"
    assert history.watermark_end == "2026-08-01T12:30:00Z"


def test_delta_sync_engine():
    """Verify DeltaSyncEngine categorizes records into added, modified, and unchanged streams."""
    delta = DeltaSyncEngine()
    delta.set_target_state("PAT-1", delta.compute_content_hash({"id": "PAT-1", "name": "Alice"}))
    delta.set_target_state("PAT-2", delta.compute_content_hash({"id": "PAT-2", "name": "Bob Old"}))

    incoming = [
        {"id": "PAT-1", "name": "Alice"},       # Unchanged
        {"id": "PAT-2", "name": "Bob Updated"}, # Modified
        {"id": "PAT-3", "name": "Charlie"},     # Added
    ]

    stream = delta.compute_delta(incoming, entity_id_field="id")
    assert len(stream.unchanged) == 1
    assert len(stream.modified) == 1
    assert len(stream.added) == 1
    assert stream.added[0]["id"] == "PAT-3"
    assert stream.modified[0]["id"] == "PAT-2"


def test_conflict_resolver():
    """Verify ConflictResolver strategies (SOURCE_WINS, TARGET_WINS, TIMESTAMP_WINS)."""
    src = {"id": "1", "name": "New Source", "updated_at": "2026-08-01T12:00:00Z"}
    tgt = {"id": "1", "name": "Old Target", "updated_at": "2026-08-01T10:00:00Z"}

    # Timestamp wins (Source newer -> Source wins)
    win_rec, status = ConflictResolver.resolve_conflict(src, tgt, ConflictStrategy.TIMESTAMP_WINS)
    assert win_rec["name"] == "New Source"
    assert "timestamp" in status

    # Target wins
    win_tgt, status_tgt = ConflictResolver.resolve_conflict(src, tgt, ConflictStrategy.TARGET_WINS)
    assert win_tgt["name"] == "Old Target"


def test_idempotent_processor():
    """Verify IdempotentProcessor prevents re-processing identical payloads."""
    processor = IdempotentProcessor()
    records = [
        {"id": "PAT-1", "val": "A"},
        {"id": "PAT-1", "val": "A"},
        {"id": "PAT-2", "val": "B"},
    ]

    unprocessed, skipped = processor.filter_idempotent(records)
    assert len(unprocessed) == 2
    assert skipped == 1


def test_retry_queue_and_dead_letter_queue():
    """Verify RetryQueue backoff and DeadLetterQueue (DLQ) overflow."""
    retry_q = RetryQueue()
    dlq = DeadLetterQueue()

    item = RetryItem(
        job_id=uuid.uuid4(),
        payload=[{"id": "1"}],
        max_retries=2,
    )

    retry_q.enqueue(item)
    assert retry_q.size() == 1
    assert item.retry_count == 1

    # Push to DLQ when max retries exceeded
    dlq_item = dlq.push(
        job_id=item.job_id,
        connector_id=uuid.uuid4(),
        hospital_id=uuid.uuid4(),
        payload=item.payload,
        failure_reason="Network Timeout",
        total_retries_attempted=2,
    )
    assert dlq.size() == 1
    assert dlq_item.failure_reason == "Network Timeout"


def test_job_scheduler():
    """Verify SyncJobScheduler registers, triggers, and cancels job tasks."""
    scheduler = SyncJobScheduler()
    config = SyncJobConfig(interval_minutes=30)

    task = scheduler.schedule_job(config)
    assert task.is_active is True

    success = scheduler.trigger_task_execution(config.job_id)
    assert success is True
    assert task.execution_count == 1

    cancelled = scheduler.cancel_job(config.job_id)
    assert cancelled is True
    assert task.is_active is False


def test_sync_metrics_tracker(base_sync_config):
    """Verify SyncMetricsTracker throughput and error rate telemetry calculation."""
    history = SyncJobHistory(
        job_id=base_sync_config.job_id,
        connector_id=base_sync_config.connector_id,
        hospital_id=base_sync_config.hospital_id,
        sync_mode=SyncMode.INITIAL,
        status=SyncJobStatus.SUCCESS,
        total_records_extracted=1000,
        records_created=1000,
        records_failed=0,
        duration_ms=2000.0,  # 2 seconds -> 500 records/sec
    )

    metrics = SyncMetricsTracker.calculate_metrics(history)
    assert metrics["throughput_records_per_sec"] == 500.0
    assert metrics["error_rate_percentage"] == 0.0
