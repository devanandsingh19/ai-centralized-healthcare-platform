"""Pydantic DTO schemas for Encounter Participant."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class EncounterParticipantBase(BaseModel):
    """Base attributes for EncounterParticipant DTO."""

    encounter_id: uuid.UUID = Field(..., description="Target Encounter ID")
    user_id: Optional[uuid.UUID] = Field(None, description="Participant User ID")
    participant_type: str = Field("primary_provider", max_length=50, description="Participant role/type")
    status: str = Field("active", max_length=20, description="Status of participation")
    start_time: Optional[datetime] = Field(None, description="Participation start time")
    end_time: Optional[datetime] = Field(None, description="Participation end time")
    notes: Optional[str] = Field(None, description="Notes regarding participation")


class EncounterParticipantCreate(EncounterParticipantBase):
    """Schema for creating an EncounterParticipant."""

    pass


class EncounterParticipantUpdate(BaseModel):
    """Schema for updating an EncounterParticipant."""

    user_id: Optional[uuid.UUID] = None
    participant_type: Optional[str] = Field(None, max_length=50)
    status: Optional[str] = Field(None, max_length=20)
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    notes: Optional[str] = None


class EncounterParticipantRead(EncounterParticipantBase):
    """Schema for reading EncounterParticipant details."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    created_by: Optional[uuid.UUID] = None
    updated_by: Optional[uuid.UUID] = None
    is_deleted: bool = False
