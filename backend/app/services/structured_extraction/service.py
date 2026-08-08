"""
Structured Medical Extraction Service.

Orchestrates conversion of OCR output text into structured healthcare records
across 7 domain schemas, missing field detection, validation, staging persistence,
clinician review processing, and manual patient record synchronization.
"""

from __future__ import annotations

import logging
import uuid
from datetime import datetime, timezone
from typing import Any, Optional, Tuple

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.ai.structured_extraction import (
    StructuredExtractionRecord,
    StructuredJobStatusEnum,
    StructuredMedicalExtractionJob,
    StructuredRecordReviewStatusEnum,
    TargetEntityTypeEnum,
)
from app.models.core import (
    Diagnosis,
    Encounter,
    LabResult,
    MedicalDocument,
    Observation,
    Patient,
    Prescription,
    VitalSigns,
)
from app.schemas.ai.structured_extraction import (
    ApplyStructuredDataResult,
    StructuredExtractionReviewItem,
)
from app.services.structured_extraction.mapper import StructuredDataMapper
from app.services.structured_extraction.missing_field_detector import MissingFieldDetector
from app.services.structured_extraction.validator import StructuredDataValidator

logger = logging.getLogger(__name__)


class StructuredMedicalExtractionService:
    """Service providing structured medical data extraction, missing field detection, and review workflows."""

    async def extract_structured_records(
        self,
        db: AsyncSession,
        ocr_text: Optional[str] = None,
        document_id: Optional[uuid.UUID] = None,
        patient_id: Optional[uuid.UUID] = None,
        ocr_job_id: Optional[str] = None,
        user_id: Optional[uuid.UUID] = None,
    ) -> StructuredMedicalExtractionJob:
        """
        Convert OCR output text into structured healthcare domain records (Patient, Encounter, Diagnosis, Medication, Lab Result, Observation, Document).

        NOTE: Does NOT update operational database tables automatically. Staged in PENDING_REVIEW status.
        """
        input_text = ocr_text or ""
        doc_record = None

        if document_id:
            stmt = select(MedicalDocument).where(
                MedicalDocument.id == document_id, MedicalDocument.is_deleted == False
            )
            res = await db.execute(stmt)
            doc_record = res.scalar_one_or_none()
            if doc_record and not input_text:
                input_text = doc_record.extracted_text or doc_record.summary or doc_record.title or ""
                if not patient_id and doc_record.patient_id:
                    patient_id = doc_record.patient_id

        if not input_text:
            raise ValueError("Structured extraction OCR text content cannot be empty.")

        # 1. Map raw OCR text to target healthcare schemas
        raw_mapped_records = StructuredDataMapper.map_ocr_to_domain_records(input_text)

        mapped_record_models: list[StructuredExtractionRecord] = []
        all_missing_fields: list[dict[str, Any]] = []
        confidence_sum = 0.0

        for target_type, payload, conf in raw_mapped_records:
            val_status, val_msgs = StructuredDataValidator.validate_record(target_type, payload)
            missing = MissingFieldDetector.detect_missing_fields(target_type, payload)
            all_missing_fields.extend(missing)

            record_model = StructuredExtractionRecord(
                target_entity_type=target_type.value if isinstance(target_type, TargetEntityTypeEnum) else target_type,
                mapped_data=payload,
                confidence_score=conf,
                validation_status=val_status,
                validation_messages=val_msgs,
                missing_fields=missing,
                review_status=StructuredRecordReviewStatusEnum.PENDING.value,
                created_by=user_id,
            )
            mapped_record_models.append(record_model)
            confidence_sum += conf

        overall_confidence = (
            round(confidence_sum / len(mapped_record_models), 2)
            if mapped_record_models
            else 0.0
        )

        # 2. Stage extraction job in ai schema
        job = StructuredMedicalExtractionJob(
            document_id=document_id,
            patient_id=patient_id,
            ocr_job_id=ocr_job_id,
            raw_text=input_text,
            overall_confidence=overall_confidence,
            status=StructuredJobStatusEnum.PENDING_REVIEW.value,
            total_records_mapped=len(mapped_record_models),
            missing_fields_summary=all_missing_fields,
            created_by=user_id,
            records=mapped_record_models,
        )

        db.add(job)
        await db.commit()

        refetched = await self.get_job(db, job.id)
        return refetched if refetched else job

    async def get_job(
        self, db: AsyncSession, job_id: uuid.UUID
    ) -> Optional[StructuredMedicalExtractionJob]:
        """Fetch structured extraction job by ID with records loaded."""
        stmt = (
            select(StructuredMedicalExtractionJob)
            .options(selectinload(StructuredMedicalExtractionJob.records))
            .where(
                StructuredMedicalExtractionJob.id == job_id,
                StructuredMedicalExtractionJob.is_deleted == False,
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
    ) -> Tuple[list[StructuredMedicalExtractionJob], int]:
        """List structured extraction jobs with filtering and pagination."""
        query = select(StructuredMedicalExtractionJob).where(StructuredMedicalExtractionJob.is_deleted == False)

        if status:
            query = query.where(StructuredMedicalExtractionJob.status == status)
        if patient_id:
            query = query.where(StructuredMedicalExtractionJob.patient_id == patient_id)

        count_stmt = select(func.count()).select_from(query.subquery())
        total_res = await db.execute(count_stmt)
        total = total_res.scalar_one_or_none() or 0

        query = (
            query.options(selectinload(StructuredMedicalExtractionJob.records))
            .order_by(StructuredMedicalExtractionJob.created_at.desc())
            .offset(skip)
            .limit(limit)
        )
        res = await db.execute(query)
        items = list(res.scalars().all())

        return items, total

    async def review_job(
        self,
        db: AsyncSession,
        job_id: uuid.UUID,
        review_notes: Optional[str],
        record_reviews: list[StructuredExtractionReviewItem],
        reviewer_id: uuid.UUID,
    ) -> StructuredMedicalExtractionJob:
        """Process clinician review decisions for structured extraction job."""
        job = await self.get_job(db, job_id)
        if not job:
            raise ValueError(f"Structured extraction job {job_id} not found.")

        record_map = {r.id: r for r in job.records}
        approved_count = 0
        rejected_count = 0

        for rev in record_reviews:
            if rev.record_id in record_map:
                rec = record_map[rev.record_id]
                rec.review_status = rev.review_status.value if isinstance(rev.review_status, StructuredRecordReviewStatusEnum) else rev.review_status
                if rev.user_override_data:
                    rec.user_override_data = rev.user_override_data

                if rec.review_status in [StructuredRecordReviewStatusEnum.APPROVED.value, StructuredRecordReviewStatusEnum.MODIFIED.value]:
                    approved_count += 1
                elif rec.review_status == StructuredRecordReviewStatusEnum.REJECTED.value:
                    rejected_count += 1

        job.reviewed_by_id = reviewer_id
        job.reviewed_at = datetime.now(timezone.utc)
        if review_notes:
            job.review_notes = review_notes

        total_records = len(job.records)
        if approved_count == total_records and total_records > 0:
            job.status = StructuredJobStatusEnum.APPROVED.value
        elif rejected_count == total_records and total_records > 0:
            job.status = StructuredJobStatusEnum.REJECTED.value
        elif approved_count > 0:
            job.status = StructuredJobStatusEnum.PARTIALLY_APPROVED.value

        db.add(job)
        await db.commit()

        refetched = await self.get_job(db, job_id)
        return refetched if refetched else job

    async def apply_approved_records(
        self,
        db: AsyncSession,
        job_id: uuid.UUID,
        user_id: uuid.UUID,
        target_patient_id: Optional[uuid.UUID] = None,
    ) -> ApplyStructuredDataResult:
        """Explicitly apply human-approved structured records to operational patient database."""
        job = await self.get_job(db, job_id)
        if not job:
            raise ValueError(f"Structured extraction job {job_id} not found.")

        pid = target_patient_id or job.patient_id
        if not pid:
            raise ValueError("Target patient ID is required to apply structured records.")

        stmt = select(Patient).where(Patient.id == pid, Patient.is_deleted == False)
        p_res = await db.execute(stmt)
        patient = p_res.scalar_one_or_none()
        if not patient:
            raise ValueError(f"Patient {pid} not found.")

        applied_details: dict[str, int] = {
            "encounters": 0,
            "diagnoses": 0,
            "prescriptions": 0,
            "labs": 0,
            "vitals": 0,
        }
        applied_total = 0

        for rec in job.records:
            if rec.review_status not in [StructuredRecordReviewStatusEnum.APPROVED.value, StructuredRecordReviewStatusEnum.MODIFIED.value]:
                continue

            data = rec.user_override_data or rec.mapped_data or {}

            if rec.target_entity_type == TargetEntityTypeEnum.DIAGNOSIS.value:
                diag = Diagnosis(
                    patient_id=pid,
                    clinical_status=data.get("clinical_status", "active"),
                    verification_status="confirmed",
                    icd10_code=data.get("icd10_code"),
                    diagnosis_text=data.get("diagnosis_text", "Extracted Diagnosis"),
                    recorded_date=datetime.now(timezone.utc).date(),
                    created_by=user_id,
                )
                db.add(diag)
                applied_details["diagnoses"] += 1
                applied_total += 1

            elif rec.target_entity_type == TargetEntityTypeEnum.MEDICATION.value:
                rx = Prescription(
                    patient_id=pid,
                    status=data.get("status", "active"),
                    prescribed_date=datetime.now(timezone.utc).date(),
                    notes=f"{data.get('drug_name', '')} {data.get('dosage', '')} {data.get('frequency', '')}".strip(),
                    created_by=user_id,
                )
                db.add(rx)
                applied_details["prescriptions"] += 1
                applied_total += 1

            elif rec.target_entity_type == TargetEntityTypeEnum.OBSERVATION.value:
                v_type = data.get("observation_type", "")
                vital = VitalSigns(
                    patient_id=pid,
                    measured_at=datetime.now(timezone.utc),
                    systolic_bp=data.get("systolic"),
                    diastolic_bp=data.get("diastolic"),
                    heart_rate=data.get("value") if v_type == "heart_rate" else None,
                    temperature=data.get("value") if v_type == "temperature" else None,
                    created_by=user_id,
                )
                db.add(vital)
                applied_details["vitals"] += 1
                applied_total += 1

            elif rec.target_entity_type == TargetEntityTypeEnum.ENCOUNTER.value:
                enc = Encounter(
                    patient_id=pid,
                    status=data.get("status", "completed"),
                    encounter_class=data.get("encounter_type", "outpatient"),
                    reason_code=data.get("reason"),
                    start_time=datetime.now(timezone.utc),
                    created_by=user_id,
                )
                db.add(enc)
                applied_details["encounters"] += 1
                applied_total += 1

        job.status = StructuredJobStatusEnum.PROCESSED.value
        db.add(job)
        await db.commit()

        return ApplyStructuredDataResult(
            job_id=job_id,
            patient_id=pid,
            applied_count=applied_total,
            details=applied_details,
        )


_structured_extraction_service: Optional[StructuredMedicalExtractionService] = None


def get_structured_extraction_service() -> StructuredMedicalExtractionService:
    """Get singleton instance of StructuredMedicalExtractionService."""
    global _structured_extraction_service
    if _structured_extraction_service is None:
        _structured_extraction_service = StructuredMedicalExtractionService()
    return _structured_extraction_service
