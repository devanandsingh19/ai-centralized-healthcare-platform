"""
Document Processing Pipeline ORM models.

Defines `PipelineProcessingJob` and `PipelineStageExecution` models for tracking end-to-end processing jobs
across 7 workflow stages: Upload -> OCR -> Classification -> Entity Extraction -> Validation -> Structured Mapping -> Manual Review -> Database Sync.
"""

from __future__ import annotations

import enum
import uuid
from typing import Any, Optional

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import BaseModel


class PipelineJobStatusEnum(str, enum.Enum):
    """Overall status of document processing pipeline job."""

    QUEUED = "QUEUED"
    PROCESSING = "PROCESSING"
    PENDING_REVIEW = "PENDING_REVIEW"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


class PipelineStageEnum(str, enum.Enum):
    """Stages within document processing pipeline."""

    UPLOAD = "UPLOAD"
    OCR = "OCR"
    CLASSIFICATION = "CLASSIFICATION"
    ENTITY_EXTRACTION = "ENTITY_EXTRACTION"
    VALIDATION = "VALIDATION"
    STRUCTURED_MAPPING = "STRUCTURED_MAPPING"
    MANUAL_REVIEW = "MANUAL_REVIEW"
    DATABASE_SYNC = "DATABASE_SYNC"


class PipelineStageStatusEnum(str, enum.Enum):
    """Status of individual pipeline stage execution."""

    NOT_STARTED = "NOT_STARTED"
    IN_PROGRESS = "IN_PROGRESS"
    SUCCESS = "SUCCESS"
    FAILED = "FAILED"
    SKIPPED = "SKIPPED"
    RETRYING = "RETRYING"


class PipelineProcessingJob(BaseModel):
    """
    ORM model representing an end-to-end document processing job.
    
    Tracks progress across 7 pipeline stages, stores confidence metrics, retry counts, and audit parameters.
    """

    __tablename__ = "document_processing_pipeline_jobs"
    __table_args__ = (
        CheckConstraint(
            "progress_percent >= 0.0 AND progress_percent <= 100.0",
            name="ck_pipeline_job_progress",
        ),
        Index("ix_pipeline_jobs_patient_status", "patient_id", "status"),
        Index("ix_pipeline_jobs_document_status", "document_id", "status"),
        {"schema": "ai"},
    )

    document_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.medical_documents.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
        comment="Associated medical document ID",
    )
    patient_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.patients.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
        comment="Associated patient ID",
    )
    status: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default=PipelineJobStatusEnum.QUEUED.value,
        index=True,
        comment="Overall pipeline status: QUEUED, PROCESSING, PENDING_REVIEW, COMPLETED, FAILED, CANCELLED",
    )
    current_stage: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default=PipelineStageEnum.UPLOAD.value,
        index=True,
        comment="Active pipeline stage",
    )
    progress_percent: Mapped[float] = mapped_column(
        Float,
        nullable=False,
        default=0.0,
        comment="Progress percentage from 0.0 to 100.0",
    )
    total_stages_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=8,
        comment="Total count of pipeline stages",
    )
    completed_stages_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        comment="Count of successfully completed stages",
    )
    overall_confidence_score: Mapped[Optional[float]] = mapped_column(
        Float,
        nullable=True,
        comment="Overall extraction & validation confidence score (0.0 to 1.0)",
    )
    quality_score: Mapped[Optional[float]] = mapped_column(
        Float,
        nullable=True,
        comment="Extracted clinical data quality score (0.0 to 1.0)",
    )
    review_required: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        index=True,
        comment="Flag indicating if human clinician review is required",
    )
    retry_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        comment="Number of retry attempts executed",
    )
    max_retries: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=3,
        comment="Maximum retry attempts allowed",
    )
    error_message: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="Error message if pipeline execution failed",
    )
    error_details: Mapped[Optional[dict[str, Any]]] = mapped_column(
        JSONB,
        nullable=True,
        comment="Structured error details and tracebacks",
    )
    metadata_json: Mapped[Optional[dict[str, Any]]] = mapped_column(
        JSONB,
        nullable=True,
        comment="Arbitrary pipeline job metadata",
    )

    # Cross-references to individual stage output job IDs
    ocr_job_id: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
        comment="Reference ID of OCR job",
    )
    entity_job_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        nullable=True,
        comment="Reference ID of MedicalEntityExtractionJob",
    )
    validation_report_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        nullable=True,
        comment="Reference ID of ClinicalValidationReport",
    )
    structured_job_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        nullable=True,
        comment="Reference ID of StructuredMedicalExtractionJob",
    )

    # Clinician review metadata
    reviewed_by_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("security.users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
        comment="User ID of reviewing clinician",
    )
    reviewed_at: Mapped[Optional[Any]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        comment="Timestamp when manual review was completed",
    )

    # Relationships
    stage_executions: Mapped[list[PipelineStageExecution]] = relationship(
        "PipelineStageExecution",
        back_populates="job",
        cascade="all, delete-orphan",
        order_by="PipelineStageExecution.created_at",
    )


class PipelineStageExecution(BaseModel):
    """
    ORM model tracking execution metrics and diagnostics for a single stage within a pipeline job.
    """

    __tablename__ = "pipeline_stage_executions"
    __table_args__ = (
        {"schema": "ai"},
    )

    pipeline_job_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("ai.document_processing_pipeline_jobs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="Foreign key linking to parent pipeline job",
    )
    stage_name: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        index=True,
        comment="Pipeline stage name: UPLOAD, OCR, CLASSIFICATION, ENTITY_EXTRACTION, VALIDATION, STRUCTURED_MAPPING, MANUAL_REVIEW, DATABASE_SYNC",
    )
    stage_status: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default=PipelineStageStatusEnum.NOT_STARTED.value,
        index=True,
        comment="Status: NOT_STARTED, IN_PROGRESS, SUCCESS, FAILED, SKIPPED, RETRYING",
    )
    started_at: Mapped[Optional[Any]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        comment="Timestamp when stage execution started",
    )
    completed_at: Mapped[Optional[Any]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        comment="Timestamp when stage execution completed",
    )
    execution_duration_ms: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True,
        comment="Stage execution duration in milliseconds",
    )
    retry_attempt: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        comment="Retry attempt number for this stage",
    )
    stage_output: Mapped[Optional[dict[str, Any]]] = mapped_column(
        JSONB,
        nullable=True,
        comment="Stage execution output payload",
    )
    error_message: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="Error message if stage execution failed",
    )

    # Relationship
    job: Mapped[PipelineProcessingJob] = relationship(
        "PipelineProcessingJob",
        back_populates="stage_executions",
    )
