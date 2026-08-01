"""
Pydantic DTO schemas for Enterprise Patient Search.

Supports searching by EUPID, Hospital MRN, Name, Phone, Email, DOB (exact & range),
Government ID (SSN), Hospitals, Blood Group, Gender, with sorting and pagination.
"""

from __future__ import annotations

import uuid
from datetime import date, datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.core.patient import PatientRead


class SearchSortBy(str, Enum):
    """Sortable column choices for Enterprise Patient Search."""

    CREATED_AT = "created_at"
    FIRST_NAME = "first_name"
    LAST_NAME = "last_name"
    DATE_OF_BIRTH = "date_of_birth"
    EUPID = "eupid"


class SearchSortOrder(str, Enum):
    """Sort direction."""

    ASC = "asc"
    DESC = "desc"


class EnterprisePatientSearchRequest(BaseModel):
    """Request payload for Enterprise Patient Search."""

    query_string: Optional[str] = Field(None, max_length=200, description="Global search string (matches EUPID, MRN, Name, SSN, Phone, Email)")
    eupid: Optional[str] = Field(None, max_length=50, description="Enterprise Unique Patient ID (EUPID)")
    hospital_patient_id: Optional[str] = Field(None, max_length=100, description="Hospital Patient ID / MRN")
    first_name: Optional[str] = Field(None, max_length=100, description="First name filter")
    last_name: Optional[str] = Field(None, max_length=100, description="Last name filter")
    phone: Optional[str] = Field(None, max_length=20, description="Phone number filter")
    email: Optional[str] = Field(None, max_length=255, description="Email address filter")
    date_of_birth: Optional[date] = Field(None, description="Exact Date of Birth filter")
    dob_start: Optional[date] = Field(None, description="DOB range start date")
    dob_end: Optional[date] = Field(None, description="DOB range end date")
    national_id: Optional[str] = Field(None, max_length=50, description="Government ID / SSN")
    hospital_ids: Optional[list[uuid.UUID]] = Field(None, description="Filter by list of hospital UUIDs")
    blood_group: Optional[str] = Field(None, max_length=10, description="Blood group filter (e.g. A+, O-)")
    gender: Optional[str] = Field(None, max_length=20, description="Gender filter (male, female, other, unknown)")
    exact_match: bool = Field(False, description="Enforce exact matching instead of partial/fuzzy ILIKE match")
    include_deleted: bool = Field(False, description="Include soft-deleted patient records")
    sort_by: SearchSortBy = Field(SearchSortBy.CREATED_AT, description="Column to sort by")
    sort_order: SearchSortOrder = Field(SearchSortOrder.DESC, description="Sort direction")
    page: int = Field(1, ge=1, description="Page index (1-based)")
    page_size: int = Field(20, ge=1, le=100, description="Page size limit")


class EnterprisePatientSearchResult(BaseModel):
    """Search result item wrapping Patient profile with canonical EUPID and hospital identifiers."""

    model_config = ConfigDict(from_attributes=True)

    patient: PatientRead
    eupid: Optional[str] = Field(None, description="Canonical Enterprise Unique Patient ID")
    primary_mrn: Optional[str] = Field(None, description="Primary hospital Medical Record Number (MRN)")
    hospital_name: Optional[str] = Field(None, description="Hospital organization name")


class EnterprisePatientSearchResponse(BaseModel):
    """Paginated response payload for Enterprise Patient Search."""

    total_results: int = Field(..., ge=0, description="Total matching patient records count")
    page: int = Field(..., ge=1, description="Current page number")
    page_size: int = Field(..., ge=1, description="Page size limit")
    total_pages: int = Field(..., ge=0, description="Total pages available")
    results: list[EnterprisePatientSearchResult] = Field(default_factory=list, description="Matching patient search results")
