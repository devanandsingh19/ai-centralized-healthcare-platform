"""Pydantic DTO schemas for DocumentAccess audit log management."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


ALLOWED_ACCESS_TYPES = {
    "view",
    "download",
    "print",
    "update",
    "share",
    "delete",
}


class DocumentAccessBase(BaseModel):
    """Base attributes for DocumentAccess DTO."""

    document_id: uuid.UUID = Field(..., description="Target MedicalDocument ID")
    user_id: Optional[uuid.UUID] = Field(None, description="User ID accessing document")
    access_type: str = Field(..., max_length=30, description="Action: view, download, print, update, share, delete")
    accessed_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        description="Timestamp of access",
    )
    ip_address: Optional[str] = Field(None, max_length=50, description="IP address")
    user_agent: Optional[str] = Field(None, max_length=255, description="Client user agent")
    notes: Optional[str] = Field(None, description="Access notes")

    @field_validator("access_type")
    @classmethod
    def validate_access_type(cls, v: str) -> str:
        s = v.lower().strip()
        if s not in ALLOWED_ACCESS_TYPES:
            raise ValueError(
                f"Invalid access_type '{v}'. Allowed values: {', '.join(sorted(ALLOWED_ACCESS_TYPES))}"
            )
        return s


class DocumentAccessCreate(DocumentAccessBase):
    """Schema for creating a DocumentAccess log entry."""

    pass


class DocumentAccessRead(DocumentAccessBase):
    """Schema for reading DocumentAccess details."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    created_by: Optional[uuid.UUID] = None
    updated_by: Optional[uuid.UUID] = None
    is_deleted: bool = False


class DocumentAccessPaginatedResponse(BaseModel):
    """Paginated response for DocumentAccess log list."""

    items: list[DocumentAccessRead]
    total: int = Field(..., description="Total matching records")
    page: int = Field(..., description="Current page number")
    page_size: int = Field(..., description="Items per page")
    total_pages: int = Field(..., description="Total pages count")
