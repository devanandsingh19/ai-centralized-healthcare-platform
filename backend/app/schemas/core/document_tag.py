"""Pydantic DTO schemas for DocumentTag management."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class DocumentTagBase(BaseModel):
    """Base attributes for DocumentTag DTO."""

    document_id: uuid.UUID = Field(..., description="Target MedicalDocument ID")
    tag_name: str = Field(..., max_length=100, description="Tag key/name e.g. specialty")
    tag_value: Optional[str] = Field(None, max_length=100, description="Tag value e.g. Cardiology")


class DocumentTagCreate(DocumentTagBase):
    """Schema for creating a DocumentTag."""

    pass


class DocumentTagRead(DocumentTagBase):
    """Schema for reading DocumentTag details."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    created_by: Optional[uuid.UUID] = None
    updated_by: Optional[uuid.UUID] = None
    is_deleted: bool = False
