"""Pydantic DTO schemas for SOAP Note."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class SOAPNoteBase(BaseModel):
    """Base attributes for SOAPNote DTO."""

    medical_record_id: Optional[uuid.UUID] = Field(None, description="Parent Medical Record ID")
    clinical_note_id: Optional[uuid.UUID] = Field(None, description="Associated Clinical Note ID")
    encounter_id: uuid.UUID = Field(..., description="Associated Encounter ID")
    patient_id: uuid.UUID = Field(..., description="Target Patient ID")
    author_id: Optional[uuid.UUID] = Field(None, description="Author User ID")
    subjective: Optional[str] = Field(None, description="Subjective section: patient complaints, narrative")
    objective: Optional[str] = Field(None, description="Objective section: physical exam, vitals, lab results")
    assessment: Optional[str] = Field(None, description="Assessment section: clinical impressions, diagnoses")
    plan: Optional[str] = Field(None, description="Plan section: treatment, medications, orders, follow-up")


class SOAPNoteCreate(SOAPNoteBase):
    """Schema for creating a SOAPNote."""

    pass


class SOAPNoteUpdate(BaseModel):
    """Schema for updating a SOAPNote."""

    subjective: Optional[str] = None
    objective: Optional[str] = None
    assessment: Optional[str] = None
    plan: Optional[str] = None


class SOAPNoteRead(SOAPNoteBase):
    """Schema for reading SOAPNote details."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    created_by: Optional[uuid.UUID] = None
    updated_by: Optional[uuid.UUID] = None
    is_deleted: bool = False
    author_name: Optional[str] = None
    patient_name: Optional[str] = None


class SOAPNotePaginatedResponse(BaseModel):
    """Paginated list response for SOAP notes."""

    items: list[SOAPNoteRead]
    total: int = Field(..., description="Total count of matching SOAP notes")
    page: int = Field(..., description="Current page number")
    page_size: int = Field(..., description="Page size limit")
    total_pages: int = Field(..., description="Total number of pages")

