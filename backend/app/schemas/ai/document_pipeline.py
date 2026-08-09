"""
Pydantic Schemas for Document Processing Pipeline.

Defines DTOs for requesting document processing, tracking real-time status and stage metrics across 7 stages,
retrying jobs, and applying clinician-approved outputs to patient charts.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field

from app.models.ai.document_pipeline import (
    PipelineJobStatusEnum,
    PipelineStageEnum,
    PipelineStageStatusEnum,
)


class StartPipelineProcessingRequest(BaseModel):
    """Payload to initiate a document processing pipeline run."""

    document_id: Optional[uuid.UUID] = Field(default=None, description="Optional existing medical document ID")
    raw_text: Optional[str] = Field(default=None, description="Optional raw text payload to process directly")
    patient_id: Optional[uuid.UUID] = Field(default=None, description="Optional target patient ID")


class PipelineStageExecutionBase(BaseModel):
    """Base schema for single stage execution metrics."""

    stage_name: PipelineStageEnum = Field(..., description="Stage identifier")
    stage_status: PipelineStageStatusEnum = Field(default=PipelineStageStatusEnum.NOT_STARTED)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    execution_duration_ms: Optional[int] = Field(default=None, ge=0, description="Stage duration in ms")
    retry_attempt: int = Field(default=0, ge=0)
    stage_output: Optional[dict[str, Any]] = None
    error_message: Optional[str] = None


class PipelineStageExecutionRead(PipelineStageExecutionBase):
    """Read schema for stage execution."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    pipeline_job_id: uuid.UUID
    created_at: datetime
    updated_at: datetime


class PipelineProcessingJobBase(BaseModel):
    """Base schema for document processing job status."""

    document_id: Optional[uuid.UUID] = None
    patient_id: Optional[uuid.UUID] = None
    status: Optional[PipelineJobStatusEnum] = Field(default=PipelineJobStatusEnum.QUEUED)
    current_stage: Optional[PipelineStageEnum] = Field(default=PipelineStageEnum.UPLOAD)
    progress_percent: Optional[float] = Field(default=0.0, ge=0.0, le=100.0)
    total_stages_count: Optional[int] = Field(default=8)
    completed_stages_count: Optional[int] = Field(default=0)
    overall_confidence_score: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    quality_score: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    review_required: Optional[bool] = Field(default=True)
    retry_count: Optional[int] = Field(default=0, ge=0)
    max_retries: Optional[int] = Field(default=3, ge=0)
    error_message: Optional[str] = None
    error_details: Optional[dict[str, Any]] = None
    metadata_json: Optional[dict[str, Any]] = None
    ocr_job_id: Optional[str] = None
    entity_job_id: Optional[uuid.UUID] = None
    validation_report_id: Optional[uuid.UUID] = None
    structured_job_id: Optional[uuid.UUID] = None


class PipelineProcessingJobRead(PipelineProcessingJobBase):
    """Read schema for pipeline processing job."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    reviewed_by_id: Optional[uuid.UUID] = None
    reviewed_at: Optional[datetime] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    stage_executions: list[PipelineStageExecutionRead] = Field(default_factory=list)


class PipelineJobPaginatedResponse(BaseModel):
    """Paginated response model for pipeline jobs."""

    items: list[PipelineProcessingJobRead]
    total: int
    page: int
    size: int
    pages: int


class PipelineRetryJobRequest(BaseModel):
    """Payload to retry a failed pipeline job."""

    max_retries_override: Optional[int] = Field(default=None, ge=1, le=10, description="Optional override for max retries")


class ApplyPipelineDataRequest(BaseModel):
    """Payload to sync human-approved pipeline output records into patient chart."""

    target_patient_id: Optional[uuid.UUID] = Field(default=None, description="Target patient ID if not set on pipeline job")


class ApplyPipelineDataResult(BaseModel):
    """Result response model for database synchronization."""

    job_id: uuid.UUID
    patient_id: uuid.UUID
    applied_count: int
    details: dict[str, int]
