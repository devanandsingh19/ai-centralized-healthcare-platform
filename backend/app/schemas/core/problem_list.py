"""Pydantic DTO schemas for Problem List management."""

from __future__ import annotations

import uuid
from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class ProblemListBase(BaseModel):
    """Base attributes for ProblemList DTO."""

    patient_id: uuid.UUID = Field(..., description="Target Patient ID")
    diagnosis_id: Optional[uuid.UUID] = Field(None, description="Associated Diagnosis ID")
    problem_name: str = Field(..., max_length=200, description="Problem / condition name")
    icd10_code: Optional[str] = Field(None, max_length=20, description="ICD-10 code")
    snomed_code: Optional[str] = Field(None, max_length=20, description="SNOMED CT code")
    status: str = Field("active", max_length=20, description="Status: active, resolved, inactive, recurrent")
    is_chronic: bool = Field(False, description="Whether problem is chronic")
    onset_date: Optional[date] = Field(None, description="Onset date")
    resolved_date: Optional[date] = Field(None, description="Resolved date")
    notes: Optional[str] = Field(None, description="Additional problem notes")


class ProblemListCreate(ProblemListBase):
    """Schema for creating a ProblemList entry."""

    pass


class ProblemListUpdate(BaseModel):
    """Schema for updating a ProblemList entry."""

    problem_name: Optional[str] = Field(None, max_length=200)
    icd10_code: Optional[str] = Field(None, max_length=20)
    snomed_code: Optional[str] = Field(None, max_length=20)
    status: Optional[str] = Field(None, max_length=20)
    is_chronic: Optional[bool] = None
    onset_date: Optional[date] = None
    resolved_date: Optional[date] = None
    notes: Optional[str] = None


class ProblemListRead(ProblemListBase):
    """Schema for reading ProblemList details."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    created_by: Optional[uuid.UUID] = None
    updated_by: Optional[uuid.UUID] = None
    is_deleted: bool = False


class ProblemListPaginatedResponse(BaseModel):
    """Paginated list response for Problem List."""

    items: list[ProblemListRead]
    total: int = Field(..., description="Total count of matching items")
    page: int = Field(..., description="Current page number")
    page_size: int = Field(..., description="Page size limit")
    total_pages: int = Field(..., description="Total number of pages")
