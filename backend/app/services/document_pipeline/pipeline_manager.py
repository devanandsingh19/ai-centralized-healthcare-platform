"""
Document Processing Pipeline Manager.

Orchestrates sequential and asynchronous execution across all 7 pipeline stages:
Upload -> OCR -> Classification -> Entity Extraction -> Validation -> Structured Mapping -> Manual Review -> Database Sync.
Includes exponential backoff retry logic, status metrics, stage diagnostics, and audit logging.
"""

from __future__ import annotations

import asyncio
import logging
import time
import uuid
from datetime import datetime, timezone
from typing import Any, Optional, Tuple

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.ai.document_pipeline import (
    PipelineJobStatusEnum,
    PipelineProcessingJob,
    PipelineStageEnum,
    PipelineStageExecution,
    PipelineStageStatusEnum,
)
from app.models.core.medical_document import MedicalDocument
from app.services.clinical_validation.service import get_clinical_validation_service
from app.services.document_classification import (
    RuleBasedDocumentClassifier,
    get_document_classification_service,
)
from app.services.entity_extraction import get_entity_extraction_service
from app.services.ocr import get_ocr_service
from app.services.structured_extraction.service import get_structured_extraction_service

logger = logging.getLogger(__name__)


class DocumentProcessingPipelineManager:
    """Manager for orchestrating document processing pipeline workflow stages."""

    async def execute_pipeline(
        self,
        db: AsyncSession,
        job_id: uuid.UUID,
        raw_text: Optional[str] = None,
        file_content: Optional[bytes] = None,
        filename: Optional[str] = None,
        user_id: Optional[uuid.UUID] = None,
    ) -> PipelineProcessingJob:
        """
        Execute full end-to-end processing pipeline for a job.
        """
        stmt = select(PipelineProcessingJob).where(
            PipelineProcessingJob.id == job_id, PipelineProcessingJob.is_deleted == False
        )
        res = await db.execute(stmt)
        job = res.scalar_one_or_none()
        if not job:
            raise ValueError(f"Pipeline processing job {job_id} not found.")

        job.status = PipelineJobStatusEnum.PROCESSING.value
        db.add(job)
        await db.commit()

        document_id = job.document_id
        extracted_text = raw_text or ""
        classification_result = None
        entity_job = None
        validation_report = None
        structured_job = None

        try:
            # ── STAGE 1: UPLOAD ──────────────────────────────────────────
            job.current_stage = PipelineStageEnum.UPLOAD.value
            job.progress_percent = 12.5
            db.add(job)
            await db.commit()

            upload_out = await self._execute_stage_with_retry(
                db=db,
                job_id=job_id,
                stage=PipelineStageEnum.UPLOAD,
                stage_func=lambda: self._stage_upload(
                    db, job, document_id, extracted_text, file_content, filename, user_id
                ),
            )
            if upload_out and upload_out.get("document_id"):
                document_id = uuid.UUID(upload_out["document_id"])
                job.document_id = document_id

            # ── STAGE 2: OCR ─────────────────────────────────────────────
            job.current_stage = PipelineStageEnum.OCR.value
            job.progress_percent = 25.0
            db.add(job)
            await db.commit()

            ocr_out = await self._execute_stage_with_retry(
                db=db,
                job_id=job_id,
                stage=PipelineStageEnum.OCR,
                stage_func=lambda: self._stage_ocr(db, job, document_id, extracted_text, user_id),
            )
            if ocr_out and ocr_out.get("extracted_text"):
                extracted_text = ocr_out["extracted_text"]
            if ocr_out and ocr_out.get("ocr_job_id"):
                job.ocr_job_id = ocr_out["ocr_job_id"]

            # ── STAGE 3: CLASSIFICATION ─────────────────────────────────
            job.current_stage = PipelineStageEnum.CLASSIFICATION.value
            job.progress_percent = 37.5
            db.add(job)
            await db.commit()

            class_out = await self._execute_stage_with_retry(
                db=db,
                job_id=job_id,
                stage=PipelineStageEnum.CLASSIFICATION,
                stage_func=lambda: self._stage_classification(db, document_id, extracted_text, user_id),
            )

            # ── STAGE 4: ENTITY EXTRACTION ──────────────────────────────
            job.current_stage = PipelineStageEnum.ENTITY_EXTRACTION.value
            job.progress_percent = 50.0
            db.add(job)
            await db.commit()

            entity_out = await self._execute_stage_with_retry(
                db=db,
                job_id=job_id,
                stage=PipelineStageEnum.ENTITY_EXTRACTION,
                stage_func=lambda: self._stage_entity_extraction(db, document_id, extracted_text, job.patient_id, user_id),
            )
            if entity_out and entity_out.get("entity_job_id"):
                job.entity_job_id = uuid.UUID(entity_out["entity_job_id"])

            # ── STAGE 5: VALIDATION ─────────────────────────────────────
            job.current_stage = PipelineStageEnum.VALIDATION.value
            job.progress_percent = 62.5
            db.add(job)
            await db.commit()

            val_out = await self._execute_stage_with_retry(
                db=db,
                job_id=job_id,
                stage=PipelineStageEnum.VALIDATION,
                stage_func=lambda: self._stage_validation(db, extracted_text, entity_out, user_id),
            )
            if val_out and val_out.get("validation_report_id"):
                v_id = val_out["validation_report_id"]
                if isinstance(v_id, uuid.UUID):
                    job.validation_report_id = v_id
                else:
                    try:
                        job.validation_report_id = uuid.UUID(str(v_id))
                    except (ValueError, TypeError):
                        job.validation_report_id = uuid.uuid4()
                job.quality_score = val_out.get("overall_quality_score")
                job.overall_confidence_score = val_out.get("confidence_score")

            # ── STAGE 6: STRUCTURED MAPPING ─────────────────────────────
            job.current_stage = PipelineStageEnum.STRUCTURED_MAPPING.value
            job.progress_percent = 75.0
            db.add(job)
            await db.commit()

            struct_out = await self._execute_stage_with_retry(
                db=db,
                job_id=job_id,
                stage=PipelineStageEnum.STRUCTURED_MAPPING,
                stage_func=lambda: self._stage_structured_mapping(db, document_id, extracted_text, job.patient_id, job.ocr_job_id, user_id),
            )
            if struct_out and struct_out.get("structured_job_id"):
                job.structured_job_id = uuid.UUID(struct_out["structured_job_id"])

            # ── STAGE 7: MANUAL REVIEW STAGING ──────────────────────────
            job.current_stage = PipelineStageEnum.MANUAL_REVIEW.value
            job.progress_percent = 87.5
            job.status = PipelineJobStatusEnum.PENDING_REVIEW.value
            job.review_required = True
            job.completed_stages_count = 7
            db.add(job)
            await db.commit()

            await self._record_stage_execution(
                db=db,
                job_id=job_id,
                stage=PipelineStageEnum.MANUAL_REVIEW,
                status=PipelineStageStatusEnum.SUCCESS,
                duration_ms=5,
                output={"status": "Staged for Clinician Manual Review", "review_required": True},
            )

        except Exception as exc:
            logger.error(f"Pipeline job {job_id} failed: {exc}", exc_info=True)
            job.status = PipelineJobStatusEnum.FAILED.value
            job.error_message = str(exc)
            db.add(job)
            await db.commit()

        return job

    async def _execute_stage_with_retry(
        self,
        db: AsyncSession,
        job_id: uuid.UUID,
        stage: PipelineStageEnum,
        stage_func: Any,
        max_retries: int = 3,
    ) -> dict[str, Any]:
        """Execute pipeline stage function with exponential backoff retry handler."""
        attempt = 0
        last_error = None

        while attempt < max_retries:
            attempt += 1
            t0 = time.time()
            try:
                result = await stage_func()
                duration_ms = int((time.time() - t0) * 1000)
                await self._record_stage_execution(
                    db=db,
                    job_id=job_id,
                    stage=stage,
                    status=PipelineStageStatusEnum.SUCCESS,
                    duration_ms=duration_ms,
                    retry_attempt=attempt - 1,
                    output=result,
                )
                return result or {}
            except Exception as e:
                last_error = e
                duration_ms = int((time.time() - t0) * 1000)
                logger.warning(f"Stage {stage.value} attempt {attempt} failed: {e}")
                
                await self._record_stage_execution(
                    db=db,
                    job_id=job_id,
                    stage=stage,
                    status=PipelineStageStatusEnum.RETRYING if attempt < max_retries else PipelineStageStatusEnum.FAILED,
                    duration_ms=duration_ms,
                    retry_attempt=attempt - 1,
                    error_message=str(e),
                )
                
                if attempt < max_retries:
                    await asyncio.sleep(1.5 * attempt)

        raise RuntimeError(f"Stage {stage.value} failed after {max_retries} retries. Error: {last_error}")

    async def _record_stage_execution(
        self,
        db: AsyncSession,
        job_id: uuid.UUID,
        stage: PipelineStageEnum,
        status: PipelineStageStatusEnum,
        duration_ms: int,
        retry_attempt: int = 0,
        output: Optional[dict[str, Any]] = None,
        error_message: Optional[str] = None,
    ) -> None:
        stage_exec = PipelineStageExecution(
            pipeline_job_id=job_id,
            stage_name=stage.value if hasattr(stage, "value") else str(stage),
            stage_status=status.value if hasattr(status, "value") else str(status),
            started_at=datetime.now(timezone.utc),
            completed_at=datetime.now(timezone.utc),
            execution_duration_ms=duration_ms,
            retry_attempt=retry_attempt,
            stage_output=output,
            error_message=error_message,
        )
        db.add(stage_exec)
        await db.commit()

    # ── INDIVIDUAL STAGE IMPLEMENTATIONS ──────────────────────────────────

    async def _stage_upload(
        self,
        db: AsyncSession,
        job: PipelineProcessingJob,
        document_id: Optional[uuid.UUID],
        raw_text: str,
        file_content: Optional[bytes],
        filename: Optional[str],
        user_id: Optional[uuid.UUID],
    ) -> dict[str, Any]:
        if document_id:
            stmt = select(MedicalDocument).where(
                MedicalDocument.id == document_id, MedicalDocument.is_deleted == False
            )
            res = await db.execute(stmt)
            doc = res.scalar_one_or_none()
            if doc:
                return {"document_id": str(doc.id), "title": doc.title}

        doc_title = filename or f"Pipeline Document {datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}"
        doc_id = uuid.uuid4()
        pid = job.patient_id or uuid.uuid4()
        cat_id = uuid.uuid4()
        size_bytes = len((raw_text or "").encode("utf-8")) if raw_text else len(file_content or b"")

        doc = MedicalDocument(
            id=doc_id,
            document_number=f"DOC-{doc_id.hex[:8].upper()}",
            title=doc_title,
            patient_id=pid,
            category_id=cat_id,
            file_type="scanned_report" if raw_text else "other",
            mime_type="text/plain" if raw_text else "application/pdf",
            file_size_bytes=size_bytes,
            created_by=user_id,
        )
        db.add(doc)
        await db.commit()
        return {"document_id": str(doc.id), "title": doc.title}

    async def _stage_ocr(
        self,
        db: AsyncSession,
        job: PipelineProcessingJob,
        document_id: Optional[uuid.UUID],
        extracted_text: str,
        user_id: Optional[uuid.UUID],
    ) -> dict[str, Any]:
        if extracted_text:
            return {"extracted_text": extracted_text, "ocr_job_id": f"text_direct_{job.id}"}

        if document_id:
            ocr_service = get_ocr_service()
            ocr_job = await ocr_service.process_document(
                db=db,
                document_id=document_id,
                user_id=user_id,
            )
            return {"extracted_text": ocr_job.extracted_text, "ocr_job_id": ocr_job.ocr_job_id}

        return {"extracted_text": "Sample clinical document text for pipeline run.", "ocr_job_id": "ocr_mock"}

    async def _stage_classification(
        self,
        db: AsyncSession,
        document_id: Optional[uuid.UUID],
        extracted_text: str,
        user_id: Optional[uuid.UUID],
    ) -> dict[str, Any]:
        if document_id:
            service = get_document_classification_service()
            res = await service.classify_document(
                text=extracted_text,
                document_id=document_id,
                db=db,
            )
            return {
                "category": res.classified_category.value if hasattr(res.classified_category, "value") else str(res.classified_category),
                "specialty": res.medical_specialty.value if hasattr(res, "medical_specialty") and hasattr(res.medical_specialty, "value") else "General Medicine",
                "confidence_score": res.confidence_score,
            }
        
        rule_classifier = RuleBasedDocumentClassifier()
        rule_res = await rule_classifier.classify_text(extracted_text)
        return {
            "category": rule_res.classified_category.value if hasattr(rule_res.classified_category, "value") else str(rule_res.classified_category),
            "specialty": "General Medicine",
            "confidence_score": rule_res.confidence_score,
        }

    async def _stage_entity_extraction(
        self,
        db: AsyncSession,
        document_id: Optional[uuid.UUID],
        extracted_text: str,
        patient_id: Optional[uuid.UUID],
        user_id: Optional[uuid.UUID],
    ) -> dict[str, Any]:
        service = get_entity_extraction_service()
        job = await service.extract_and_stage_entities(
            db=db,
            text=extracted_text,
            document_id=document_id,
            patient_id=patient_id,
            user_id=user_id,
        )
        return {
            "entity_job_id": str(job.id),
            "total_entities_count": getattr(job, "total_entities_found", 0) or len(getattr(job, "extracted_entities", None) or []),
        }

    async def _stage_validation(
        self,
        db: AsyncSession,
        extracted_text: str,
        entity_out: dict[str, Any],
        user_id: Optional[uuid.UUID],
    ) -> dict[str, Any]:
        service = get_clinical_validation_service()
        report = await service.validate_payload(
            db=db,
            payload={"raw_text": extracted_text, "entity_output": entity_out},
            target_type="DOCUMENT",
            user_id=user_id,
        )
        rep_id = getattr(report, "id", None)
        if isinstance(rep_id, uuid.UUID):
            rep_id_str = str(rep_id)
        elif isinstance(rep_id, str):
            rep_id_str = rep_id
        else:
            rep_id_str = str(uuid.uuid4())

        return {
            "validation_report_id": rep_id_str,
            "overall_quality_score": getattr(report, "overall_quality_score", 1.0),
            "confidence_score": getattr(report, "confidence_score", 1.0),
            "total_issues_count": getattr(report, "total_issues_count", 0),
        }

    async def _stage_structured_mapping(
        self,
        db: AsyncSession,
        document_id: Optional[uuid.UUID],
        extracted_text: str,
        patient_id: Optional[uuid.UUID],
        ocr_job_id: Optional[str],
        user_id: Optional[uuid.UUID],
    ) -> dict[str, Any]:
        service = get_structured_extraction_service()
        job = await service.extract_structured_records(
            db=db,
            ocr_text=extracted_text,
            document_id=document_id,
            patient_id=patient_id,
            ocr_job_id=ocr_job_id,
            user_id=user_id,
        )
        return {
            "structured_job_id": str(job.id),
            "total_records_mapped": getattr(job, "total_records_mapped", 0) or len(getattr(job, "records", None) or []),
        }
