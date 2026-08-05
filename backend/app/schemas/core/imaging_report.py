"""Pydantic DTO schemas for ImagingReport management."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


ALLOWED_REPORT_STATUSES = {
    "draft",
    "preliminary",
    "final",
    "amended",
    "cancelled",
}


class ImagingReportBase(BaseModel):
    """Base attributes for ImagingReport DTO."""

    report_number: str = Field(..., max_length=50, description="Unique radiology report number")
    study_id: uuid.UUID = Field(..., description="Target ImagingStudy ID")
    radiologist_id: Optional[uuid.UUID] = Field(None, description="Interpreting Radiologist User ID")
    status: str = Field("final", max_length=30, description="Report status: draft, preliminary, final, amended, cancelled")
    findings: str = Field(..., description="Radiology findings text")
    impression: Optional[str] = Field(None, description="Diagnostic impression / conclusion")
    comparison: Optional[str] = Field(None, description="Comparison with prior exams")
    reported_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        description="Report completion timestamp",
    )

    @field_validator("status")
    @classmethod
    def validate_status(cls, v: str) -> str:
        s = v.lower().strip()
        if s not in ALLOWED_REPORT_STATUSES:
            raise ValueError(
                f"Invalid status '{v}'. Allowed values: {', '.join(sorted(ALLOWED_REPORT_STATUSES))}"
            )
        return s


class ImagingReportCreate(ImagingReportBase):
    """Schema for creating an ImagingReport."""

    pass


class ImagingReportUpdate(BaseModel):
    """Schema for updating an ImagingReport."""

    radiologist_id: Optional[uuid.UUID] = None
    status: Optional[str] = Field(None, max_length=30)
    findings: Optional[str] = None
    impression: Optional[str] = None
    comparison: Optional[str] = None
    reported_at: Optional[datetime] = None

    @field_validator("status")
    @classmethod
    def validate_status(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        s = v.lower().strip()
        if s not in ALLOWED_REPORT_STATUSES:
            raise ValueError(
                f"Invalid status '{v}'. Allowed values: {', '.join(sorted(ALLOWED_REPORT_STATUSES))}"
            )
        return s


class ImagingReportRead(ImagingReportBase):
    """Schema for reading ImagingReport details."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    created_by: Optional[uuid.UUID] = None
    updated_by: Optional[uuid.UUID] = None
    is_deleted: bool = False


class ImagingReportPaginatedResponse(BaseModel):
    """Paginated response for ImagingReport list."""

    items: list[ImagingReportRead]
    total: int = Field(..., description="Total matching records")
    page: int = Field(..., description="Current page number")
    page_size: int = Field(..., description="Items per page")
    total_pages: int = Field(..., description="Total pages count")
