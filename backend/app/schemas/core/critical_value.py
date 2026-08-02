"""Pydantic DTO schemas for Critical Value management."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class CriticalValueBase(BaseModel):
    """Base attributes for CriticalValue DTO."""

    result_item_id: Optional[uuid.UUID] = Field(None, description="Associated Lab Result Item ID")
    critical_value_text: str = Field(..., description="Critical alert text description")
    notified_to_doctor_id: Optional[uuid.UUID] = Field(None, description="Notified Physician User ID")
    notified_at: Optional[datetime] = Field(None, description="Timestamp physician was notified")
    notification_method: Optional[str] = Field(None, max_length=50, description="Notification channel e.g. phone, pager")
    acknowledged_at: Optional[datetime] = Field(None, description="Timestamp alert was acknowledged")
    acknowledged_by: Optional[uuid.UUID] = Field(None, description="User ID who acknowledged alert")
    comments: Optional[str] = Field(None, description="Additional alert comments")


class CriticalValueCreate(CriticalValueBase):
    """Schema for creating a CriticalValue alert."""

    pass


class CriticalValueUpdate(BaseModel):
    """Schema for updating a CriticalValue alert."""

    critical_value_text: Optional[str] = None
    notified_to_doctor_id: Optional[uuid.UUID] = None
    notified_at: Optional[datetime] = None
    notification_method: Optional[str] = Field(None, max_length=50)
    acknowledged_at: Optional[datetime] = None
    acknowledged_by: Optional[uuid.UUID] = None
    comments: Optional[str] = None


class CriticalValueRead(CriticalValueBase):
    """Schema for reading CriticalValue alert details."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    result_id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    created_by: Optional[uuid.UUID] = None
    updated_by: Optional[uuid.UUID] = None
    is_deleted: bool = False
