"""Pydantic DTO schemas for Laboratory Order management."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.core.laboratory_order_item import LaboratoryOrderItemCreate, LaboratoryOrderItemRead


class LaboratoryOrderBase(BaseModel):
    """Base attributes for LaboratoryOrder DTO."""

    order_number: str = Field(..., max_length=50, description="Unique requisition order number")
    patient_id: uuid.UUID = Field(..., description="Target Patient ID")
    encounter_id: Optional[uuid.UUID] = Field(None, description="Associated Encounter ID")
    doctor_id: Optional[uuid.UUID] = Field(None, description="Ordering Doctor User ID")
    hospital_id: uuid.UUID = Field(..., description="Hospital Organization ID")
    laboratory_id: Optional[uuid.UUID] = Field(None, description="Fulfilling Laboratory ID")
    order_type: str = Field("blood_work", max_length=50, description="Order category type")
    status: str = Field("draft", max_length=30, description="Status: draft, ordered, received, specimen_collected, in_progress, completed, cancelled, rejected")
    priority: str = Field("routine", max_length=20, description="Priority: routine, urgent, stat, asap")
    clinical_notes: Optional[str] = Field(None, description="Clinical history or rationale")
    diagnosis_code: Optional[str] = Field(None, max_length=50, description="ICD-10 justification code")
    ordered_at: datetime = Field(default_factory=datetime.utcnow, description="Order timestamp")
    specimen_collected_at: Optional[datetime] = Field(None, description="Specimen collection timestamp")
    expected_completion_at: Optional[datetime] = Field(None, description="Expected results timestamp")
    completed_at: Optional[datetime] = Field(None, description="Order completion timestamp")
    cancellation_reason: Optional[str] = Field(None, description="Cancellation reason if cancelled")


class LaboratoryOrderCreate(LaboratoryOrderBase):
    """Schema for creating a LaboratoryOrder with optional line items."""

    items: Optional[list[LaboratoryOrderItemCreate]] = Field(default_factory=list, description="Ordered test items")


class LaboratoryOrderUpdate(BaseModel):
    """Schema for updating a LaboratoryOrder."""

    laboratory_id: Optional[uuid.UUID] = None
    order_type: Optional[str] = Field(None, max_length=50)
    status: Optional[str] = Field(None, max_length=30)
    priority: Optional[str] = Field(None, max_length=20)
    clinical_notes: Optional[str] = None
    diagnosis_code: Optional[str] = Field(None, max_length=50)
    specimen_collected_at: Optional[datetime] = None
    expected_completion_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    cancellation_reason: Optional[str] = None


class LaboratoryOrderRead(LaboratoryOrderBase):
    """Schema for reading LaboratoryOrder details."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    created_by: Optional[uuid.UUID] = None
    updated_by: Optional[uuid.UUID] = None
    is_deleted: bool = False

    items: list[LaboratoryOrderItemRead] = Field(default_factory=list, description="Order line items")


class LaboratoryOrderPaginatedResponse(BaseModel):
    """Paginated response for LaboratoryOrder list."""

    items: list[LaboratoryOrderRead]
    total: int = Field(..., description="Total matching records")
    page: int = Field(..., description="Current page number")
    page_size: int = Field(..., description="Items per page")
    total_pages: int = Field(..., description="Total pages count")
