"""Pydantic DTO schemas for Appointment Reminder management."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class AppointmentReminderBase(BaseModel):
    """Base attributes for AppointmentReminder DTO."""

    appointment_id: uuid.UUID = Field(..., description="Target Appointment ID")
    reminder_type: str = Field("sms", max_length=30, description="Type: sms, email, push, phone_call")
    scheduled_time: datetime = Field(..., description="Scheduled reminder time")
    status: str = Field("pending", max_length=20, description="Status: pending, sent, failed, cancelled")
    sent_at: Optional[datetime] = Field(None, description="Actual sent time")
    notes: Optional[str] = Field(None, description="Reminder notes")


class AppointmentReminderCreate(AppointmentReminderBase):
    """Schema for creating an AppointmentReminder."""

    pass


class AppointmentReminderUpdate(BaseModel):
    """Schema for updating an AppointmentReminder."""

    reminder_type: Optional[str] = Field(None, max_length=30)
    scheduled_time: Optional[datetime] = None
    status: Optional[str] = Field(None, max_length=20)
    sent_at: Optional[datetime] = None
    notes: Optional[str] = None


class AppointmentReminderRead(AppointmentReminderBase):
    """Schema for reading AppointmentReminder details."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    created_by: Optional[uuid.UUID] = None
    updated_by: Optional[uuid.UUID] = None
    is_deleted: bool = False
