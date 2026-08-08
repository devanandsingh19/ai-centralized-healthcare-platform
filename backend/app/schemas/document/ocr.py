"""Pydantic DTO schemas for OCR Infrastructure management."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field


class OCREngineType(str, Enum):
    """Supported OCR engine backends."""

    TESSERACT = "tesseract"
    EASYOCR = "easyocr"
    AUTO = "auto"
    MOCK = "mock"


class OCRStatus(str, Enum):
    """OCR job execution state."""

    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class OCRConfig(BaseModel):
    """Configuration options for OCR engine processing."""

    engine: OCREngineType = Field(OCREngineType.AUTO, description="Engine backend (tesseract, easyocr, auto, mock)")
    languages: list[str] = Field(default_factory=lambda: ["en"], description="ISO 639-1 language codes")
    dpi: int = Field(300, ge=72, le=600, description="DPI resolution for rendering PDF pages to image frames")
    confidence_threshold: float = Field(0.0, ge=0.0, le=1.0, description="Minimum confidence filter (0.0 to 1.0)")
    preserve_layout: bool = Field(True, description="Whether to preserve text layout formatting")
    max_pages: int = Field(100, ge=1, le=1000, description="Maximum PDF pages to process")
    output_format: str = Field("text", description="Output format: text, json, or hocr")


class OCRWordBox(BaseModel):
    """Bounding box metadata for extracted word/text line."""

    text: str = Field(..., description="Extracted word or line text")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Confidence score")
    x0: int = Field(0, description="Left coordinate")
    y0: int = Field(0, description="Top coordinate")
    x1: int = Field(0, description="Right coordinate")
    y1: int = Field(0, description="Bottom coordinate")


class OCRPageResult(BaseModel):
    """Extraction output for an individual document page."""

    page_number: int = Field(..., ge=1, description="Page index (1-based)")
    text: str = Field(..., description="Full text extracted from page")
    confidence: float = Field(0.0, ge=0.0, le=1.0, description="Average confidence score for page")
    width: int = Field(0, description="Image frame width in pixels")
    height: int = Field(0, description="Image frame height in pixels")
    word_boxes: list[OCRWordBox] = Field(default_factory=list, description="Word bounding boxes")


class OCRResult(BaseModel):
    """Unified result contract for document/image OCR extraction."""

    model_config = ConfigDict(from_attributes=True)

    job_id: str = Field(..., description="Unique job identifier")
    document_id: Optional[uuid.UUID] = Field(None, description="Linked core medical document ID")
    file_name: str = Field(..., description="Original source file name")
    file_type: str = Field(..., description="File extension / format (pdf, jpeg, png, tiff, bmp)")
    status: OCRStatus = Field(..., description="Processing status")
    engine_used: str = Field(..., description="Engine used for extraction")
    total_pages: int = Field(1, ge=1, description="Total pages processed")
    full_text: Optional[str] = Field(None, description="Combined extracted full text")
    average_confidence: Optional[float] = Field(None, ge=0.0, le=1.0, description="Overall average confidence")
    processing_time_seconds: Optional[float] = Field(None, ge=0.0, description="Processing duration in seconds")
    error_message: Optional[str] = Field(None, description="Failure reason if status=failed")
    pages: list[OCRPageResult] = Field(default_factory=list, description="Page-by-page extraction details")
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc), description="Job creation timestamp")


class OCRJobStatus(BaseModel):
    """Job status tracking DTO for asynchronous processing queue."""

    job_id: str = Field(..., description="Unique OCR job ID")
    status: OCRStatus = Field(..., description="Current job status")
    progress_percent: int = Field(0, ge=0, le=100, description="Processing progress percentage (0-100)")
    message: Optional[str] = Field(None, description="Current progress status message")
    created_at: datetime = Field(..., description="Job start timestamp")
    completed_at: Optional[datetime] = Field(None, description="Job completion timestamp")
    result: Optional[OCRResult] = Field(None, description="Extraction result when completed")


class OCRProcessRequest(BaseModel):
    """Payload request for submitting a document for OCR processing."""

    document_id: Optional[uuid.UUID] = Field(None, description="Optional core medical document ID")
    file_name: str = Field(..., min_length=1, max_length=255, description="File name with extension")
    file_type: Optional[str] = Field(None, description="Format override (pdf, jpeg, png, tiff, bmp)")
    async_processing: bool = Field(True, description="Whether to run in background job queue")
    config: OCRConfig = Field(default_factory=OCRConfig, description="OCR execution settings")


class OCREngineInfo(BaseModel):
    """Status metadata for an OCR engine backend."""

    name: str = Field(..., description="Engine identifier e.g. tesseract, easyocr, mock")
    description: str = Field(..., description="Engine description")
    is_available: bool = Field(..., description="Whether engine libraries/dependencies are available")
    supported_languages: list[str] = Field(default_factory=list, description="Supported language codes")
    supported_formats: list[str] = Field(default_factory=list, description="Supported file formats")


class OCRClassificationResult(BaseModel):
    """Document classification output for an OCR job."""

    job_id: str = Field(..., description="OCR job ID")
    document_type: str = Field(..., description="Predicted medical document type e.g. LAB_REPORT, DISCHARGE_SUMMARY")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Classification confidence score")
    category: Optional[str] = Field(None, description="Broad medical category")
    rule_matched: Optional[str] = Field(None, description="Matched classification rule or feature")
    extracted_features: list[str] = Field(default_factory=list, description="Key features or keywords identified")


class OCREntityItem(BaseModel):
    """Extracted medical entity DTO."""

    text: str = Field(..., description="Raw extracted text entity")
    category: str = Field(..., description="Entity category e.g. DIAGNOSIS, MEDICATION, LAB_VALUE, VITAL_SIGN")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Entity extraction confidence score")
    normalized_value: Optional[str] = Field(None, description="Normalized SNOMED/LOINC/RxNorm concept code or value")
    metadata: dict[str, Any] = Field(default_factory=dict, description="Additional entity attributes (dosage, unit, range)")


class OCREntityExtractionResult(BaseModel):
    """Medical entity extraction output for an OCR document."""

    job_id: str = Field(..., description="OCR job ID")
    total_entities: int = Field(0, ge=0, description="Total entities extracted")
    entities: list[OCREntityItem] = Field(default_factory=list, description="Extracted entity list")
    categories_found: list[str] = Field(default_factory=list, description="Unique categories detected")


class OCRValidationIssueItem(BaseModel):
    """Individual clinical validation issue."""

    issue_type: str = Field(..., description="Anomaly type e.g. MISSING_VALUE, IMPOSSIBLE_VALUE, INVALID_DATE")
    severity: str = Field(..., description="Severity level: CRITICAL, WARNING, INFO")
    field_name: str = Field(..., description="Target field or entity attribute name")
    description: str = Field(..., description="Detailed issue diagnostic message")
    recommendation: Optional[str] = Field(None, description="Suggested resolution or correction")


class OCRValidationReportResult(BaseModel):
    """Clinical validation report for an OCR job."""

    job_id: str = Field(..., description="OCR job ID")
    validation_status: str = Field(..., description="Overall status: PASSED, NEEDS_REVIEW, REJECTED")
    overall_quality_score: float = Field(..., ge=0.0, le=1.0, description="Quality score (0.0 to 1.0)")
    confidence_score: float = Field(..., ge=0.0, le=1.0, description="Confidence score")
    total_issues_count: int = Field(0, ge=0, description="Total issues detected")
    issues: list[OCRValidationIssueItem] = Field(default_factory=list, description="List of detected validation issues")


class OCRApproveRequest(BaseModel):
    """Request payload to approve extracted OCR data."""

    patient_id: Optional[uuid.UUID] = Field(None, description="Target patient ID to commit clinical records")
    reviewer_notes: Optional[str] = Field(None, description="Optional clinician review notes")
    sync_to_patient_chart: bool = Field(True, description="Whether to commit approved records into core tables")


class OCRApproveResponse(BaseModel):
    """Response returned upon approving OCR extraction."""

    job_id: str = Field(..., description="Approved OCR job ID")
    status: str = Field("approved", description="New status after approval")
    approved_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc), description="Timestamp of approval")
    approved_by: Optional[uuid.UUID] = Field(None, description="ID of approving clinician")
    synced_records_count: int = Field(0, ge=0, description="Number of clinical records synced to chart")
    message: str = Field("OCR extraction approved successfully", description="Status message")


class OCRRejectRequest(BaseModel):
    """Request payload to reject extracted OCR data."""

    rejection_reason: str = Field(..., min_length=3, max_length=500, description="Reason for rejection")
    feedback_notes: Optional[str] = Field(None, description="Optional feedback for re-processing or correction")


class OCRRejectResponse(BaseModel):
    """Response returned upon rejecting OCR extraction."""

    job_id: str = Field(..., description="Rejected OCR job ID")
    status: str = Field("rejected", description="New status after rejection")
    rejected_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc), description="Timestamp of rejection")
    rejected_by: Optional[uuid.UUID] = Field(None, description="ID of clinician rejecting document")
    rejection_reason: str = Field(..., description="Recorded rejection reason")
    message: str = Field("OCR extraction rejected", description="Status message")


class OCRReprocessRequest(BaseModel):
    """Request payload to reprocess an OCR job/document."""

    engine: OCREngineType = Field(OCREngineType.AUTO, description="Engine selection for reprocessing")
    dpi: int = Field(300, ge=72, le=600, description="DPI resolution for rendering PDF pages")
    languages: list[str] = Field(default_factory=lambda: ["en"], description="Language codes")
    force_reextract: bool = Field(True, description="Whether to bypass cached OCR output")


class OCRJobPaginatedResponse(BaseModel):
    """Paginated response wrapper for listing OCR jobs."""

    items: list[OCRJobStatus] = Field(default_factory=list, description="List of OCR jobs for current page")
    total: int = Field(0, ge=0, description="Total matching OCR jobs count")
    page: int = Field(1, ge=1, description="Current page index (1-based)")
    size: int = Field(20, ge=1, le=100, description="Page size")
    pages: int = Field(0, ge=0, description="Total number of pages")

