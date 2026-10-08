"""Pydantic DTO schemas for Appointment management."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.core.appointment_type import AppointmentTypeRead


class AppointmentBase(BaseModel):
    """Base attributes for Appointment DTO."""

    patient_id: uuid.UUID = Field(..., description="Target Patient ID")
    doctor_id: Optional[uuid.UUID] = Field(None, description="Doctor User ID")
    hospital_id: uuid.UUID = Field(..., description="Hospital ID")
    department_id: Optional[uuid.UUID] = Field(None, description="Department ID")
    encounter_id: Optional[uuid.UUID] = Field(None, description="Linked Encounter ID")
    appointment_type_id: Optional[uuid.UUID] = Field(None, description="AppointmentType ID")
    appointment_type: str = Field("consultation", max_length=30, description="Type: consultation, follow_up, procedure, lab, imaging, vaccination, teleconsult")
    status: str = Field("scheduled", max_length=20, description="Status: scheduled, confirmed, checked_in, in_progress, completed, cancelled, no_show, rescheduled")
    scheduled_start: datetime = Field(..., description="Scheduled start time")
    scheduled_end: datetime = Field(..., description="Scheduled end time")
    actual_start: Optional[datetime] = Field(None, description="Actual start time")
    actual_end: Optional[datetime] = Field(None, description="Actual end time")
    reason: Optional[str] = Field(None, description="Reason for appointment")
    notes: Optional[str] = Field(None, description="Appointment notes")
    cancellation_reason: Optional[str] = Field(None, description="Reason if cancelled")
    cancelled_at: Optional[datetime] = Field(None, description="Cancellation timestamp")
    cancelled_by: Optional[uuid.UUID] = Field(None, description="User ID who cancelled")
    rescheduled_from_id: Optional[uuid.UUID] = Field(None, description="Previous Appointment ID if rescheduled")
    reschedule_reason: Optional[str] = Field(None, description="Reschedule reason")


class AppointmentCreate(AppointmentBase):
    """Schema for creating (booking) an Appointment."""

    pass


class AppointmentUpdate(BaseModel):
    """Schema for updating an Appointment."""

    doctor_id: Optional[uuid.UUID] = None
    department_id: Optional[uuid.UUID] = None
    appointment_type_id: Optional[uuid.UUID] = None
    appointment_type: Optional[str] = Field(None, max_length=30)
    status: Optional[str] = Field(None, max_length=20)
    scheduled_start: Optional[datetime] = None
    scheduled_end: Optional[datetime] = None
    actual_start: Optional[datetime] = None
    actual_end: Optional[datetime] = None
    reason: Optional[str] = None
    notes: Optional[str] = None
    cancellation_reason: Optional[str] = None
    cancelled_at: Optional[datetime] = None
    cancelled_by: Optional[uuid.UUID] = None
    rescheduled_from_id: Optional[uuid.UUID] = None
    reschedule_reason: Optional[str] = None


class AppointmentRead(AppointmentBase):
    """Schema for reading Appointment details."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    created_by: Optional[uuid.UUID] = None
    updated_by: Optional[uuid.UUID] = None
    is_deleted: bool = False

    appointment_type_obj: Optional[AppointmentTypeRead] = None
    patient_name: Optional[str] = None
    doctor_name: Optional[str] = None
    hospital_name: Optional[str] = None
    department_name: Optional[str] = None


class AppointmentPaginatedResponse(BaseModel):
    """Paginated list response for Appointments."""

    items: list[AppointmentRead]
    total: int = Field(..., description="Total count of matching appointments")
    page: int = Field(..., description="Current page number")
    page_size: int = Field(..., description="Page size limit")
    total_pages: int = Field(..., description="Total number of pages")
