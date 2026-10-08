"""Pydantic DTO schemas for Encounter management."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.core.encounter_participant import EncounterParticipantRead
from app.schemas.core.encounter_status import EncounterStatusRead
from app.schemas.core.soap_note import SOAPNoteRead
from app.schemas.core.visit_type import VisitTypeRead


class EncounterBase(BaseModel):
    """Base attributes for Encounter DTO."""

    patient_id: uuid.UUID = Field(..., description="Target Patient ID")
    hospital_id: uuid.UUID = Field(..., description="Hospital Organization ID")
    doctor_id: Optional[uuid.UUID] = Field(None, description="Doctor/User ID")
    department_id: Optional[uuid.UUID] = Field(None, description="Department ID")
    visit_id: Optional[uuid.UUID] = Field(None, description="Parent Visit ID")
    visit_type_id: Optional[uuid.UUID] = Field(None, description="Visit Type Reference ID")
    status_id: Optional[uuid.UUID] = Field(None, description="Encounter Status Reference ID")
    encounter_type: str = Field(
        "outpatient",
        max_length=30,
        description="Encounter type: outpatient, inpatient, emergency, telemedicine, home_visit, teleconsultation, day_case",
    )
    status: str = Field(
        "planned",
        max_length=20,
        description="Encounter status: planned, arrived, in_progress, on_hold, completed, cancelled, discharged",
    )
    priority: Optional[str] = Field(
        None,
        max_length=20,
        description="Priority: routine, urgent, emergency, stat",
    )
    admission_date: Optional[datetime] = Field(None, description="Admission/check-in timestamp")
    discharge_date: Optional[datetime] = Field(None, description="Discharge timestamp")
    chief_complaint: Optional[str] = Field(None, description="Chief complaint / reason for encounter")
    discharge_summary: Optional[str] = Field(None, description="Discharge summary notes")
    discharge_disposition: Optional[str] = Field(None, max_length=50, description="Discharge disposition")
    length_of_stay_days: Optional[int] = Field(None, description="Length of stay in days")
    source_system_id: Optional[str] = Field(None, max_length=255, description="Source system encounter identifier")
    source_hospital_id: Optional[uuid.UUID] = Field(None, description="Source hospital organization ID")


class EncounterCreate(EncounterBase):
    """Schema for creating an Encounter."""

    pass


class EncounterUpdate(BaseModel):
    """Schema for updating an Encounter."""

    doctor_id: Optional[uuid.UUID] = None
    department_id: Optional[uuid.UUID] = None
    visit_id: Optional[uuid.UUID] = None
    visit_type_id: Optional[uuid.UUID] = None
    status_id: Optional[uuid.UUID] = None
    encounter_type: Optional[str] = Field(None, max_length=30)
    status: Optional[str] = Field(None, max_length=20)
    priority: Optional[str] = Field(None, max_length=20)
    admission_date: Optional[datetime] = None
    discharge_date: Optional[datetime] = None
    chief_complaint: Optional[str] = None
    discharge_summary: Optional[str] = None
    discharge_disposition: Optional[str] = Field(None, max_length=50)
    length_of_stay_days: Optional[int] = None
    source_system_id: Optional[str] = Field(None, max_length=255)
    source_hospital_id: Optional[uuid.UUID] = None


class EncounterRead(EncounterBase):
    """Schema for reading Encounter details."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    created_by: Optional[uuid.UUID] = None
    updated_by: Optional[uuid.UUID] = None
    is_deleted: bool = False

    patient_name: Optional[str] = None
    doctor_name: Optional[str] = None
    hospital_name: Optional[str] = None
    visit_type_ref: Optional[VisitTypeRead] = None
    status_ref: Optional[EncounterStatusRead] = None
    participants: list[EncounterParticipantRead] = Field(default_factory=list)
    soap_notes: list[SOAPNoteRead] = Field(default_factory=list)


class EncounterPaginatedResponse(BaseModel):
    """Paginated list response for Encounters."""

    items: list[EncounterRead]
    total: int = Field(..., description="Total count of matching encounters")
    page: int = Field(..., description="Current page number")
    page_size: int = Field(..., description="Page size limit")
    total_pages: int = Field(..., description="Total number of pages")
