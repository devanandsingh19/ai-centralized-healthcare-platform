"""Pydantic DTO schemas for DocumentShare authorization management."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


ALLOWED_PERMISSION_LEVELS = {
    "view",
    "download",
    "edit",
    "admin",
}


class DocumentShareBase(BaseModel):
    """Base attributes for DocumentShare DTO."""

    document_id: uuid.UUID = Field(..., description="Target MedicalDocument ID")
    shared_by_id: Optional[uuid.UUID] = Field(None, description="Sharing user ID")
    shared_with_user_id: Optional[uuid.UUID] = Field(None, description="Recipient user ID")
    shared_with_email: Optional[str] = Field(None, max_length=255, description="Target email for external recipient")
    permission_level: str = Field("view", max_length=30, description="Permission: view, download, edit, admin")
    shared_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        description="Share timestamp",
    )
    expires_at: Optional[datetime] = Field(None, description="Expiration timestamp")
    access_passcode: Optional[str] = Field(None, max_length=100, description="Link verification passcode")
    is_revoked: bool = Field(False, description="Whether share grant was revoked")
    revoked_at: Optional[datetime] = Field(None, description="Revocation timestamp")
    revoked_by_id: Optional[uuid.UUID] = Field(None, description="User ID who revoked share")
    notes: Optional[str] = Field(None, description="Share notes")

    @field_validator("permission_level")
    @classmethod
    def validate_permission_level(cls, v: str) -> str:
        s = v.lower().strip()
        if s not in ALLOWED_PERMISSION_LEVELS:
            raise ValueError(
                f"Invalid permission_level '{v}'. Allowed values: {', '.join(sorted(ALLOWED_PERMISSION_LEVELS))}"
            )
        return s


class DocumentShareCreate(DocumentShareBase):
    """Schema for creating a DocumentShare record."""

    pass


class DocumentShareUpdate(BaseModel):
    """Schema for updating a DocumentShare record."""

    permission_level: Optional[str] = Field(None, max_length=30)
    expires_at: Optional[datetime] = None
    access_passcode: Optional[str] = Field(None, max_length=100)
    is_revoked: Optional[bool] = None
    revoked_at: Optional[datetime] = None
    revoked_by_id: Optional[uuid.UUID] = None
    notes: Optional[str] = None

    @field_validator("permission_level")
    @classmethod
    def validate_permission_level(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        s = v.lower().strip()
        if s not in ALLOWED_PERMISSION_LEVELS:
            raise ValueError(
                f"Invalid permission_level '{v}'. Allowed values: {', '.join(sorted(ALLOWED_PERMISSION_LEVELS))}"
            )
        return s


class DocumentShareRead(DocumentShareBase):
    """Schema for reading DocumentShare details."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    created_by: Optional[uuid.UUID] = None
    updated_by: Optional[uuid.UUID] = None
    is_deleted: bool = False


class DocumentSharePaginatedResponse(BaseModel):
    """Paginated response for DocumentShare list."""

    items: list[DocumentShareRead]
    total: int = Field(..., description="Total matching records")
    page: int = Field(..., description="Current page number")
    page_size: int = Field(..., description="Items per page")
    total_pages: int = Field(..., description="Total pages count")
