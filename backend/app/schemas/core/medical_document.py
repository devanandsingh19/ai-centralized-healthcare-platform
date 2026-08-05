"""Pydantic DTO schemas for MedicalDocument metadata management."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


ALLOWED_FILE_TYPES = {
    "pdf",
    "image",
    "word",
    "scanned_report",
    "dicom",
    "other",
}

ALLOWED_DOCUMENT_STATUSES = {
    "draft",
    "active",
    "archived",
    "superseded",
    "deleted",
}

ALLOWED_CONFIDENTIALITY_LEVELS = {
    "normal",
    "restricted",
    "very_restricted",
}


class MedicalDocumentBase(BaseModel):
    """Base attributes for MedicalDocument DTO."""

    document_number: str = Field(..., max_length=50, description="Unique document identifier")
    title: str = Field(..., max_length=255, description="Document title")
    patient_id: uuid.UUID = Field(..., description="Target Patient ID")
    encounter_id: Optional[uuid.UUID] = Field(None, description="Associated Encounter ID")
    category_id: uuid.UUID = Field(..., description="DocumentCategory ID")
    hospital_id: Optional[uuid.UUID] = Field(None, description="Hospital Organization ID")
    author_id: Optional[uuid.UUID] = Field(None, description="Author Practitioner User ID")
    file_type: str = Field(..., max_length=30, description="Format: pdf, image, word, scanned_report, dicom, other")
    mime_type: str = Field(..., max_length=100, description="MIME type e.g. application/pdf, image/png")
    file_size_bytes: int = Field(0, ge=0, description="File size in bytes")
    file_path: str = Field(..., max_length=500, description="Storage URI or path reference")
    file_hash: Optional[str] = Field(None, max_length=128, description="SHA-256 or MD5 integrity hash")
    current_version: int = Field(1, ge=1, description="Latest active version number")
    status: str = Field("active", max_length=30, description="Status: draft, active, archived, superseded, deleted")
    confidentiality_level: str = Field("normal", max_length=30, description="Access level: normal, restricted, very_restricted")
    description: Optional[str] = Field(None, description="Document summary or description")
    notes: Optional[str] = Field(None, description="Additional notes")

    @field_validator("file_type")
    @classmethod
    def validate_file_type(cls, v: str) -> str:
        s = v.lower().strip()
        if s not in ALLOWED_FILE_TYPES:
            raise ValueError(
                f"Invalid file_type '{v}'. Allowed values: {', '.join(sorted(ALLOWED_FILE_TYPES))}"
            )
        return s

    @field_validator("status")
    @classmethod
    def validate_status(cls, v: str) -> str:
        s = v.lower().strip()
        if s not in ALLOWED_DOCUMENT_STATUSES:
            raise ValueError(
                f"Invalid status '{v}'. Allowed values: {', '.join(sorted(ALLOWED_DOCUMENT_STATUSES))}"
            )
        return s

    @field_validator("confidentiality_level")
    @classmethod
    def validate_confidentiality(cls, v: str) -> str:
        s = v.lower().strip()
        if s not in ALLOWED_CONFIDENTIALITY_LEVELS:
            raise ValueError(
                f"Invalid confidentiality_level '{v}'. Allowed values: {', '.join(sorted(ALLOWED_CONFIDENTIALITY_LEVELS))}"
            )
        return s


class MedicalDocumentCreate(MedicalDocumentBase):
    """Schema for creating a MedicalDocument."""

    pass


class MedicalDocumentUpdate(BaseModel):
    """Schema for updating MedicalDocument metadata."""

    title: Optional[str] = Field(None, max_length=255)
    category_id: Optional[uuid.UUID] = None
    author_id: Optional[uuid.UUID] = None
    file_type: Optional[str] = Field(None, max_length=30)
    mime_type: Optional[str] = Field(None, max_length=100)
    file_size_bytes: Optional[int] = Field(None, ge=0)
    file_path: Optional[str] = Field(None, max_length=500)
    file_hash: Optional[str] = Field(None, max_length=128)
    current_version: Optional[int] = Field(None, ge=1)
    status: Optional[str] = Field(None, max_length=30)
    confidentiality_level: Optional[str] = Field(None, max_length=30)
    description: Optional[str] = None
    notes: Optional[str] = None

    @field_validator("file_type")
    @classmethod
    def validate_file_type(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        s = v.lower().strip()
        if s not in ALLOWED_FILE_TYPES:
            raise ValueError(
                f"Invalid file_type '{v}'. Allowed values: {', '.join(sorted(ALLOWED_FILE_TYPES))}"
            )
        return s

    @field_validator("status")
    @classmethod
    def validate_status(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        s = v.lower().strip()
        if s not in ALLOWED_DOCUMENT_STATUSES:
            raise ValueError(
                f"Invalid status '{v}'. Allowed values: {', '.join(sorted(ALLOWED_DOCUMENT_STATUSES))}"
            )
        return s

    @field_validator("confidentiality_level")
    @classmethod
    def validate_confidentiality(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        s = v.lower().strip()
        if s not in ALLOWED_CONFIDENTIALITY_LEVELS:
            raise ValueError(
                f"Invalid confidentiality_level '{v}'. Allowed values: {', '.join(sorted(ALLOWED_CONFIDENTIALITY_LEVELS))}"
            )
        return s


class MedicalDocumentRead(MedicalDocumentBase):
    """Schema for reading MedicalDocument details."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    created_by: Optional[uuid.UUID] = None
    updated_by: Optional[uuid.UUID] = None
    is_deleted: bool = False


class MedicalDocumentPaginatedResponse(BaseModel):
    """Paginated response for MedicalDocument list."""

    items: list[MedicalDocumentRead]
    total: int = Field(..., description="Total matching records")
    page: int = Field(..., description="Current page number")
    page_size: int = Field(..., description="Items per page")
    total_pages: int = Field(..., description="Total pages count")
