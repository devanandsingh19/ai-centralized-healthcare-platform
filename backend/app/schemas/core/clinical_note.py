"""Pydantic DTO schemas for Clinical Note."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class ClinicalNoteBase(BaseModel):
    """Base attributes for ClinicalNote DTO."""

    medical_record_id: Optional[uuid.UUID] = Field(None, description="Parent Medical Record ID")
    encounter_id: uuid.UUID = Field(..., description="Associated Encounter ID")
    patient_id: uuid.UUID = Field(..., description="Target Patient ID")
    author_id: Optional[uuid.UUID] = Field(None, description="Author User ID")
    note_type: str = Field(
        "progress",
        max_length=30,
        description="Note type: progress, admission, discharge, consultation, nursing, operative, pathology, soap",
    )
    title: Optional[str] = Field(None, max_length=200, description="Note title")
    content: str = Field(..., description="Note body content")
    content_format: str = Field("plain_text", max_length=20, description="Content format: plain_text, markdown, html")
    is_addendum: bool = Field(False, description="Whether note is an addendum")
    parent_note_id: Optional[uuid.UUID] = Field(None, description="Parent note ID if addendum")
    signed_at: Optional[datetime] = Field(None, description="Electronic signature timestamp")
    signed_by: Optional[uuid.UUID] = Field(None, description="Signer User ID")


class ClinicalNoteCreate(ClinicalNoteBase):
    """Schema for creating a ClinicalNote."""

    pass


class ClinicalNoteUpdate(BaseModel):
    """Schema for updating a ClinicalNote."""

    title: Optional[str] = Field(None, max_length=200)
    content: Optional[str] = None
    content_format: Optional[str] = Field(None, max_length=20)
    is_addendum: Optional[bool] = None
    signed_at: Optional[datetime] = None
    signed_by: Optional[uuid.UUID] = None


class ClinicalNoteRead(ClinicalNoteBase):
    """Schema for reading ClinicalNote details."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    created_by: Optional[uuid.UUID] = None
    updated_by: Optional[uuid.UUID] = None
    is_deleted: bool = False
