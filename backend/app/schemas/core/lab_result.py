"""Pydantic DTO schemas for Lab Result management."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.core.critical_value import CriticalValueCreate, CriticalValueRead
from app.schemas.core.lab_result_item import LabResultItemCreate, LabResultItemRead
from app.schemas.core.result_attachment import ResultAttachmentCreate, ResultAttachmentRead
from app.schemas.core.result_verification import ResultVerificationCreate, ResultVerificationRead


class LabResultBase(BaseModel):
    """Base attributes for LabResult DTO."""

    order_id: uuid.UUID = Field(..., description="Associated Laboratory Order ID")
    patient_id: uuid.UUID = Field(..., description="Target Patient ID")
    encounter_id: Optional[uuid.UUID] = Field(None, description="Associated Encounter ID")
    doctor_id: Optional[uuid.UUID] = Field(None, description="Ordering/Verifying Doctor User ID")
    hospital_id: uuid.UUID = Field(..., description="Hospital Organization ID")
    laboratory_id: Optional[uuid.UUID] = Field(None, description="Fulfilling Laboratory ID")
    report_number: str = Field(..., max_length=50, description="Unique lab report number")
    status: str = Field("final", max_length=30, description="Status: registered, preliminary, final, amended, corrected, cancelled")
    overall_interpretation: Optional[str] = Field(None, description="Clinical practitioner impression and notes")
    performed_at: Optional[datetime] = Field(None, description="Timestamp testing was performed")
    result_date: datetime = Field(default_factory=datetime.utcnow, description="Report issue timestamp")


class LabResultCreate(LabResultBase):
    """Schema for creating a LabResult with nested items, attachments, critical values, and verifications."""

    items: Optional[list[LabResultItemCreate]] = Field(default_factory=list, description="Result test items")
    attachments: Optional[list[ResultAttachmentCreate]] = Field(default_factory=list, description="Report attachments")
    critical_values: Optional[list[CriticalValueCreate]] = Field(default_factory=list, description="Critical value alerts")
    verifications: Optional[list[ResultVerificationCreate]] = Field(default_factory=list, description="Sign-off verifications")


class LabResultUpdate(BaseModel):
    """Schema for updating a LabResult."""

    status: Optional[str] = Field(None, max_length=30)
    overall_interpretation: Optional[str] = None
    performed_at: Optional[datetime] = None


class LabResultRead(LabResultBase):
    """Schema for reading LabResult details."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    created_by: Optional[uuid.UUID] = None
    updated_by: Optional[uuid.UUID] = None
    is_deleted: bool = False

    items: list[LabResultItemRead] = Field(default_factory=list, description="Result test items")
    attachments: list[ResultAttachmentRead] = Field(default_factory=list, description="Report attachments")
    critical_values: list[CriticalValueRead] = Field(default_factory=list, description="Critical value alerts")
    verifications: list[ResultVerificationRead] = Field(default_factory=list, description="Sign-off verifications")


class LabResultPaginatedResponse(BaseModel):
    """Paginated response for LabResult list."""

    items: list[LabResultRead]
    total: int = Field(..., description="Total matching records")
    page: int = Field(..., description="Current page number")
    page_size: int = Field(..., description="Items per page")
    total_pages: int = Field(..., description="Total pages count")
