"""Pydantic DTO schemas for Allergy Reaction manifestations."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class AllergyReactionBase(BaseModel):
    """Base attributes for AllergyReaction DTO."""

    allergy_id: uuid.UUID = Field(..., description="Target Allergy ID")
    reaction_description: str = Field(..., max_length=200, description="Manifestation description (e.g. Rash, Hives, Anaphylaxis)")
    reaction_code: Optional[str] = Field(None, max_length=50, description="SNOMED CT manifestation code")
    severity: Optional[str] = Field(None, max_length=20, description="Severity: mild, moderate, severe, life_threatening")
    onset_at: Optional[datetime] = Field(None, description="Onset timestamp of reaction")
    notes: Optional[str] = Field(None, description="Additional reaction notes")


class AllergyReactionCreate(AllergyReactionBase):
    """Schema for creating an AllergyReaction."""

    pass


class AllergyReactionUpdate(BaseModel):
    """Schema for updating an AllergyReaction."""

    reaction_description: Optional[str] = Field(None, max_length=200)
    reaction_code: Optional[str] = Field(None, max_length=50)
    severity: Optional[str] = Field(None, max_length=20)
    onset_at: Optional[datetime] = None
    notes: Optional[str] = None


class AllergyReactionRead(AllergyReactionBase):
    """Schema for reading AllergyReaction details."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    created_by: Optional[uuid.UUID] = None
    updated_by: Optional[uuid.UUID] = None
    is_deleted: bool = False
