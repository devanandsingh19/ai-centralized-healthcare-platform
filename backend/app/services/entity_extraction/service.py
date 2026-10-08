"""
Medical Entity Extraction Service.

Orchestrates entity extraction, validation, normalization, staging persistence,
human review processing, and optional patient record synchronization.
"""

from __future__ import annotations

import logging
import uuid
from datetime import datetime, timezone
from typing import Any, Optional, Tuple

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.ai.entity_extraction import (
    EntityReviewStatusEnum,
    EntityTypeEnum,
    ExtractedEntity,
    ExtractionJobStatusEnum,
    ExtractorTypeEnum,
    MedicalEntityExtractionJob,
    ValidationStatusEnum,
)
from app.models.core import (
    Diagnosis,
    Encounter,
    LabResult,
    MedicalDocument,
    Patient,
    Prescription,
    VitalSigns,
)
from app.models.integration import Organization
from app.schemas.ai.entity_extraction import (
    ApplyApprovedEntitiesResult,
    EntityReviewItem,
    NormalizeEntityResponse,
)
from app.services.entity_extraction.factory import EntityExtractorFactory
from app.services.entity_extraction.normalizer import EntityNormalizer
from app.services.entity_extraction.validator import EntityValidator

logger = logging.getLogger(__name__)


class MedicalEntityExtractionService:
    """Service providing medical entity extraction, validation, normalization, and review workflows."""

    async def extract_and_stage_entities(
        self,
        db: AsyncSession,
        text: Optional[str] = None,
        document_id: Optional[uuid.UUID] = None,
        patient_id: Optional[uuid.UUID] = None,
        extractor_type: str | ExtractorTypeEnum = ExtractorTypeEnum.HYBRID,
        user_id: Optional[uuid.UUID] = None,
    ) -> MedicalEntityExtractionJob:
        """
        Extract medical entities from text or stored document, validate, normalize, and stage for human review.

        NOTE: Does NOT update patient records automatically. All entities remain staged in PENDING_REVIEW status.
        """
        input_text = text or ""
        doc_record = None

        if document_id:
            stmt = select(MedicalDocument).where(
                MedicalDocument.id == document_id, MedicalDocument.is_deleted == False
            )
            res = await db.execute(stmt)
            doc_record = res.scalar_one_or_none()
            if doc_record and not input_text:
                input_text = doc_record.extracted_text or doc_record.title or ""
                if not patient_id and doc_record.patient_id:
                    patient_id = doc_record.patient_id

        if not input_text:
            raise ValueError("Extraction text content cannot be empty.")

        # 1. Run Extractor strategy engine
        extractor = EntityExtractorFactory.get_extractor(extractor_type)
        raw_candidates = extractor.extract(input_text)

        # 2. Process, Normalize, Validate entities
        extracted_entities_models: list[ExtractedEntity] = []
        confidence_sum = 0.0

        for candidate in raw_candidates:
            normalized = EntityNormalizer.normalize(candidate.entity_type, candidate.raw_value)
            val_status, val_messages = EntityValidator.validate(
                candidate.entity_type, candidate.raw_value, normalized
            )

            entity_model = ExtractedEntity(
                entity_type=candidate.entity_type.value if isinstance(candidate.entity_type, EntityTypeEnum) else candidate.entity_type,
                raw_value=candidate.raw_value,
                normalized_value=normalized,
                confidence_score=candidate.confidence_score,
                validation_status=val_status.value if isinstance(val_status, ValidationStatusEnum) else val_status,
                validation_messages=val_messages,
                review_status=EntityReviewStatusEnum.PENDING.value,
                start_char=candidate.start_char,
                end_char=candidate.end_char,
                created_by=user_id,
            )
            extracted_entities_models.append(entity_model)
            confidence_sum += candidate.confidence_score

        overall_confidence = (
            round(confidence_sum / len(extracted_entities_models), 2)
            if extracted_entities_models
            else 0.0
        )

        # 3. Save extraction job to staging table (ai schema)
        job = MedicalEntityExtractionJob(
            document_id=document_id,
            patient_id=patient_id,
            raw_text=input_text,
            extractor_type=extractor_type.value if isinstance(extractor_type, ExtractorTypeEnum) else extractor_type,
            status=ExtractionJobStatusEnum.PENDING_REVIEW.value,
            overall_confidence=overall_confidence,
            total_entities_found=len(extracted_entities_models),
            created_by=user_id,
            entities=extracted_entities_models,
        )

        db.add(job)
        await db.commit()

        # Re-fetch job with entities loaded
        refetched_job = await self.get_job(db, job.id)
        if not refetched_job:
            return job
        return refetched_job

    async def get_job(
        self, db: AsyncSession, job_id: uuid.UUID
    ) -> Optional[MedicalEntityExtractionJob]:
        """Fetch extraction job by ID with entities preloaded."""
        stmt = (
            select(MedicalEntityExtractionJob)
            .options(selectinload(MedicalEntityExtractionJob.entities))
            .where(
                MedicalEntityExtractionJob.id == job_id,
                MedicalEntityExtractionJob.is_deleted == False,
            )
        )
        res = await db.execute(stmt)
        return res.scalar_one_or_none()

    async def list_jobs(
        self,
        db: AsyncSession,
        status: Optional[str] = None,
        document_id: Optional[uuid.UUID] = None,
        patient_id: Optional[uuid.UUID] = None,
        skip: int = 0,
        limit: int = 50,
    ) -> Tuple[list[MedicalEntityExtractionJob], int]:
        """List extraction jobs with filtering and pagination."""
        query = select(MedicalEntityExtractionJob).where(MedicalEntityExtractionJob.is_deleted == False)

        if status:
            query = query.where(MedicalEntityExtractionJob.status == status)
        if document_id:
            query = query.where(MedicalEntityExtractionJob.document_id == document_id)
        if patient_id:
            query = query.where(MedicalEntityExtractionJob.patient_id == patient_id)

        # Total count
        count_stmt = select(func.count()).select_from(query.subquery())
        total_res = await db.execute(count_stmt)
        total = total_res.scalar_one_or_none() or 0

        # Paginated query
        query = (
            query.options(selectinload(MedicalEntityExtractionJob.entities))
            .order_by(MedicalEntityExtractionJob.created_at.desc())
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
        entity_reviews: list[EntityReviewItem],
        reviewer_id: uuid.UUID,
    ) -> MedicalEntityExtractionJob:
        """
        Process human review decisions for an extraction job.
        
        Updates individual entity review statuses and job aggregate status.
        """
        job = await self.get_job(db, job_id)
        if not job:
            raise ValueError(f"Extraction job {job_id} not found.")

        entity_map = {e.id: e for e in job.entities}

        approved_count = 0
        rejected_count = 0

        for rev in entity_reviews:
            if rev.entity_id in entity_map:
                ent = entity_map[rev.entity_id]
                ent.review_status = rev.review_status.value if isinstance(rev.review_status, EntityReviewStatusEnum) else rev.review_status
                if rev.user_corrected_value:
                    ent.user_corrected_value = rev.user_corrected_value

                if ent.review_status in [EntityReviewStatusEnum.APPROVED.value, EntityReviewStatusEnum.MODIFIED.value]:
                    approved_count += 1
                elif ent.review_status == EntityReviewStatusEnum.REJECTED.value:
                    rejected_count += 1

        job.reviewed_by_id = reviewer_id
        job.reviewed_at = datetime.now(timezone.utc)
        if review_notes:
            job.review_notes = review_notes

        total_entities = len(job.entities)
        if approved_count == total_entities and total_entities > 0:
            job.status = ExtractionJobStatusEnum.APPROVED.value
        elif rejected_count == total_entities and total_entities > 0:
            job.status = ExtractionJobStatusEnum.REJECTED.value
        elif approved_count > 0:
            job.status = ExtractionJobStatusEnum.PARTIALLY_APPROVED.value

        db.add(job)
        await db.commit()

        refetched = await self.get_job(db, job_id)
        return refetched if refetched else job

    async def apply_approved_entities(
        self,
        db: AsyncSession,
        job_id: uuid.UUID,
        user_id: uuid.UUID,
        target_patient_id: Optional[uuid.UUID] = None,
    ) -> ApplyApprovedEntitiesResult:
        """
        Explicitly apply human-approved entities to permanent patient operational records.
        """
        job = await self.get_job(db, job_id)
        if not job:
            raise ValueError(f"Extraction job {job_id} not found.")

        pid = target_patient_id or job.patient_id
        if not pid:
            raise ValueError("Target patient ID is required to apply extracted entities to patient records.")

        # Ensure patient exists
        stmt = select(Patient).where(Patient.id == pid, Patient.is_deleted == False)
        p_res = await db.execute(stmt)
        patient = p_res.scalar_one_or_none()
        if not patient:
            raise ValueError(f"Patient {pid} not found.")

        # Ensure encounter exists for clinical documentation linkage
        stmt_enc = select(Encounter).where(Encounter.patient_id == pid, Encounter.is_deleted == False).order_by(Encounter.created_at.desc())
        enc_res = await db.execute(stmt_enc)
        encounter = enc_res.scalars().first()

        # Resolve valid hospital_id
        hosp_id = getattr(patient, "hospital_id", None)
        if not hosp_id:
            hosp_res = await db.execute(select(Organization.id).limit(1))
            hosp_id = hosp_res.scalar_one_or_none() or uuid.uuid4()

        if not encounter:
            encounter = Encounter(
                patient_id=pid,
                hospital_id=hosp_id,
                doctor_id=user_id,
                encounter_type="outpatient",
                status="completed",
                admission_date=datetime.now(timezone.utc),
                created_by=user_id,
            )
            db.add(encounter)
            await db.flush()

        applied_details: dict[str, int] = {
            "diagnoses": 0,
            "vitals": 0,
            "prescriptions": 0,
            "labs": 0,
        }
        applied_total = 0

        for ent in job.entities:
            # Only apply entities that have been approved or modified by human reviewer
            if ent.review_status not in [EntityReviewStatusEnum.APPROVED.value, EntityReviewStatusEnum.MODIFIED.value]:
                continue

            value_dict = ent.user_corrected_value or ent.normalized_value or {}

            if ent.entity_type == EntityTypeEnum.DIAGNOSIS.value:
                desc = value_dict.get("description") or ent.raw_value
                diag = Diagnosis(
                    encounter_id=encounter.id,
                    patient_id=pid,
                    doctor_id=user_id,
                    clinical_status="active",
                    diagnosis_type="primary" if applied_details["diagnoses"] == 0 else "secondary",
                    icd10_code=value_dict.get("icd10_code") or "R69",
                    icd10_description=desc,
                    diagnosis_date=datetime.now(timezone.utc).date(),
                    notes=f"Extracted from document entity {ent.id}",
                    created_by=user_id,
                )
                db.add(diag)
                applied_details["diagnoses"] += 1
                applied_total += 1

            elif ent.entity_type == EntityTypeEnum.VITAL_SIGNS.value:
                v_type = value_dict.get("vital_type")
                sys_val = value_dict.get("systolic")
                dia_val = value_dict.get("diastolic")
                v_val = value_dict.get("value")

                vital = VitalSigns(
                    patient_id=pid,
                    encounter_id=encounter.id,
                    recorded_at=datetime.now(timezone.utc),
                    recorded_by=user_id,
                    systolic_bp=int(sys_val) if sys_val is not None else None,
                    diastolic_bp=int(dia_val) if dia_val is not None else None,
                    heart_rate=int(v_val) if v_type == "heart_rate" and v_val is not None else None,
                    temperature=float(v_val) if v_type == "temperature" and v_val is not None else None,
                    oxygen_saturation=float(v_val) if v_type == "spo2" and v_val is not None else None,
                    created_by=user_id,
                )
                db.add(vital)
                applied_details["vitals"] += 1
                applied_total += 1

            elif ent.entity_type == EntityTypeEnum.MEDICATIONS.value:
                drug = value_dict.get("drug_name") or ent.raw_value
                dose = value_dict.get("dosage") or ""
                freq = value_dict.get("frequency") or ""
                rx = Prescription(
                    prescription_number=f"RX-{uuid.uuid4().hex[:8].upper()}",
                    patient_id=pid,
                    encounter_id=encounter.id,
                    doctor_id=user_id,
                    hospital_id=hosp_id,
                    status="active",
                    prescribed_date=datetime.now(timezone.utc),
                    notes=f"{drug} {dose} {freq}".strip(),
                    created_by=user_id,
                )
                db.add(rx)
                applied_details["prescriptions"] += 1
                applied_total += 1

        job.status = ExtractionJobStatusEnum.PROCESSED.value
        db.add(job)
        await db.commit()

        return ApplyApprovedEntitiesResult(
            job_id=job_id,
            patient_id=pid,
            applied_count=applied_total,
            details=applied_details,
        )

    def normalize_and_validate_entity(
        self, entity_type: str | EntityTypeEnum, raw_value: str
    ) -> NormalizeEntityResponse:
        """Utility method to normalize and validate raw entity text on-the-fly."""
        if isinstance(entity_type, str):
            try:
                entity_type_enum = EntityTypeEnum(entity_type)
            except ValueError:
                entity_type_enum = EntityTypeEnum.DIAGNOSIS
        else:
            entity_type_enum = entity_type

        normalized = EntityNormalizer.normalize(entity_type_enum, raw_value)
        val_status, val_messages = EntityValidator.validate(entity_type_enum, raw_value, normalized)

        return NormalizeEntityResponse(
            entity_type=entity_type_enum,
            raw_value=raw_value,
            normalized_value=normalized,
            confidence_score=0.90 if val_status == ValidationStatusEnum.VALID else 0.70,
            validation_status=val_status,
            validation_messages=val_messages,
        )


_entity_extraction_service: Optional[MedicalEntityExtractionService] = None


def get_entity_extraction_service() -> MedicalEntityExtractionService:
    """Get singleton instance of MedicalEntityExtractionService."""
    global _entity_extraction_service
    if _entity_extraction_service is None:
        _entity_extraction_service = MedicalEntityExtractionService()
    return _entity_extraction_service
