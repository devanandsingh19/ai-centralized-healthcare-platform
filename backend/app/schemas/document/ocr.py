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
