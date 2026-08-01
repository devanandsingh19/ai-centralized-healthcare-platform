"""
End-to-End Synchronization Engine Orchestrator.
"""

import logging
import time
from datetime import datetime, timezone
from typing import Any, Optional

from app.services.integration.connectors.base import BaseConnector
from app.services.integration.sync.config import ConflictStrategy, SyncJobConfig, SyncJobStatus, SyncMode
from app.services.integration.sync.conflict import ConflictResolver
from app.services.integration.sync.delta import DeltaSyncEngine
from app.services.integration.sync.history import SyncJobHistory, SyncMetricsTracker
from app.services.integration.sync.idempotency import IdempotentProcessor
from app.services.integration.sync.queue import DeadLetterQueue, RetryItem, RetryQueue
from app.services.integration.transformation.pipeline import TransformationPipeline
from app.services.integration.validation.engine import ValidationEngine

logger = logging.getLogger(__name__)


class SyncEngine:
    """
    End-to-End Synchronization Engine.

    Orchestrates connectors, transformation pipelines, validation rules, delta change detection,
    idempotency hashing, conflict resolution, retry backoff queues, Dead Letter Queue (DLQ),
    and telemetry metrics reporting.
    """

    def __init__(self) -> None:
        self.idempotent_processor = IdempotentProcessor()
        self.delta_engine = DeltaSyncEngine()
        self.retry_queue = RetryQueue()
        self.dlq = DeadLetterQueue()

    async def run_sync_job(
        self,
        config: SyncJobConfig,
        connector: Optional[BaseConnector] = None,
        transformation_pipeline: Optional[TransformationPipeline] = None,
        validation_engine: Optional[ValidationEngine] = None,
        source_records: Optional[list[dict[str, Any]]] = None,
        target_state_snapshot: Optional[list[dict[str, Any]]] = None,
    ) -> SyncJobHistory:
        """
        Execute an end-to-end synchronization job according to config settings.

        :param config: SyncJobConfig parameters.
        :param connector: Active connector instance for extracting raw hospital data.
        :param transformation_pipeline: Optional transformation pipeline instance.
        :param validation_engine: Optional validation engine instance.
        :param source_records: Optional direct payload records override.
        :param target_state_snapshot: Optional target state snapshot records for delta/conflict checks.
        :return: Completed SyncJobHistory telemetry.
        """
        start_time = time.perf_counter()
        history = SyncJobHistory(
            job_id=config.job_id,
            connector_id=config.connector_id,
            hospital_id=config.hospital_id,
            sync_mode=config.sync_mode,
            status=SyncJobStatus.RUNNING,
            started_at=datetime.now(timezone.utc),
            watermark_start=config.last_watermark_value,
        )

        try:
            # 1. Extract raw records from connector or direct payload
            if source_records is None and connector is not None:
                params = {"table_name": config.entity_type}
                if config.sync_mode == SyncMode.INCREMENTAL:
                    params["watermark_override"] = config.last_watermark_value
                extracted_records = await connector.fetch_data(params)
            else:
                extracted_records = source_records or []

            history.total_records_extracted = len(extracted_records)
            logger.info("Sync job '%s' extracted %d records in %s mode", config.job_id, len(extracted_records), config.sync_mode.value)

            if not extracted_records:
                history.status = SyncJobStatus.SUCCESS
                history.completed_at = datetime.now(timezone.utc)
                history.duration_ms = round((time.perf_counter() - start_time) * 1000.0, 2)
                SyncMetricsTracker.calculate_metrics(history)
                return history

            # 2. Pre-seed target state if delta mode
            if config.sync_mode == SyncMode.DELTA and target_state_snapshot:
                for tgt_rec in target_state_snapshot:
                    tgt_id = str(tgt_rec.get("id") or tgt_rec.get("patient_id") or "")
                    if tgt_id:
                        h = self.delta_engine.compute_content_hash(tgt_rec)
                        self.delta_engine.set_target_state(tgt_id, h)

            # 3. Idempotent Deduplication
            unprocessed_records, skipped_count = self.idempotent_processor.filter_idempotent(
                extracted_records, entity_id_field="id"
            )
            history.records_skipped += skipped_count

            # 4. Delta Sync Categorization
            if config.sync_mode == SyncMode.DELTA:
                delta_stream = self.delta_engine.compute_delta(unprocessed_records, entity_id_field="id")
                records_to_process = delta_stream.added + delta_stream.modified
                history.records_skipped += len(delta_stream.unchanged)
            else:
                records_to_process = unprocessed_records

            # 5. Process in batches
            batch_size = config.batch_size
            for i in range(0, len(records_to_process), batch_size):
                batch = records_to_process[i : i + batch_size]
                self._process_batch(
                    batch=batch,
                    config=config,
                    history=history,
                    transformation_pipeline=transformation_pipeline,
                    validation_engine=validation_engine,
                    target_state_snapshot=target_state_snapshot,
                )

            # Mark history status
            if history.records_failed > 0 or history.records_dlq > 0:
                history.status = SyncJobStatus.PARTIAL_SUCCESS if history.records_created > 0 or history.records_updated > 0 else SyncJobStatus.FAILED
            else:
                history.status = SyncJobStatus.SUCCESS

            # Advance watermark
            if extracted_records and config.watermark_column:
                w_vals = [r.get(config.watermark_column) for r in extracted_records if r.get(config.watermark_column)]
                if w_vals:
                    history.watermark_end = max(w_vals)

        except Exception as exc:
            history.status = SyncJobStatus.FAILED
            history.error_log.append(f"Fatal sync engine exception: {str(exc)}")
            logger.error("Sync job '%s' fatal failure: %s", config.job_id, exc)

        history.completed_at = datetime.now(timezone.utc)
        history.duration_ms = round((time.perf_counter() - start_time) * 1000.0, 2)
        SyncMetricsTracker.calculate_metrics(history)

        return history

    def _process_batch(
        self,
        batch: list[dict[str, Any]],
        config: SyncJobConfig,
        history: SyncJobHistory,
        transformation_pipeline: Optional[TransformationPipeline],
        validation_engine: Optional[ValidationEngine],
        target_state_snapshot: Optional[list[dict[str, Any]]],
    ) -> None:
        """Process a single record batch with transformation, validation, conflict checks, and retry/DLQ."""
        try:
            for rec in batch:
                # Transformation
                transformed_rec = transformation_pipeline.transform_record(rec) if transformation_pipeline else rec

                # Validation
                if validation_engine:
                    val_report = validation_engine.validate_record(transformed_rec)
                    if val_report.is_rejected:
                        history.records_failed += 1
                        history.error_log.append(f"Record rejected by validation engine: {val_report.issues}")
                        continue

                # Conflict Resolution check against target snapshot
                resolved_rec = transformed_rec
                if target_state_snapshot:
                    rec_id = str(transformed_rec.get("id") or transformed_rec.get("patient_id") or "")
                    target_match = next((t for t in target_state_snapshot if str(t.get("id") or t.get("patient_id")) == rec_id), None)
                    if target_match:
                        resolved_rec, resolution_status = ConflictResolver.resolve_conflict(
                            source_record=transformed_rec,
                            target_record=target_match,
                            strategy=config.conflict_strategy,
                            timestamp_field=config.watermark_column,
                        )
                        history.records_updated += 1
                    else:
                        history.records_created += 1
                else:
                    history.records_created += 1

        except Exception as exc:
            logger.warning("Batch processing failed in sync job '%s': %s", config.job_id, exc)
            retry_item = RetryItem(
                job_id=config.job_id,
                payload=batch,
                max_retries=config.max_retries,
                base_delay_seconds=config.retry_delay_seconds,
                last_error=str(exc),
            )
            if retry_item.retry_count < config.max_retries:
                self.retry_queue.enqueue(retry_item)
                history.records_failed += len(batch)
            else:
                self.dlq.push(
                    job_id=config.job_id,
                    connector_id=config.connector_id,
                    hospital_id=config.hospital_id,
                    payload=batch,
                    failure_reason=str(exc),
                    total_retries_attempted=retry_item.retry_count,
                )
                history.records_dlq += len(batch)
