"""
Pydantic DTO schemas for Patient Matching Engine and Master Patient Index (MPI).
"""

from __future__ import annotations

import uuid
from datetime import date, datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class MatchClassification(str, Enum):
    """Classification outcomes for patient matching."""

    EXACT_MATCH = "EXACT_MATCH"
    POSSIBLE_MATCH = "POSSIBLE_MATCH"
    NO_MATCH = "NO_MATCH"


class MatchingRuleConfig(BaseModel):
    """Configurable weights and thresholds for the Patient Matching Engine."""

    weight_government_id: float = Field(0.30, ge=0.0, le=1.0, description="Weight for SSN/National ID match")
    weight_hospital_id: float = Field(0.25, ge=0.0, le=1.0, description="Weight for Hospital MRN match")
    weight_name: float = Field(0.20, ge=0.0, le=1.0, description="Weight for Name match")
    weight_dob: float = Field(0.15, ge=0.0, le=1.0, description="Weight for Date of Birth match")
    weight_phone: float = Field(0.10, ge=0.0, le=1.0, description="Weight for Phone number match")
    weight_email: float = Field(0.10, ge=0.0, le=1.0, description="Weight for Email match")
    weight_address: float = Field(0.10, ge=0.0, le=1.0, description="Weight for Address match")

    exact_match_threshold: float = Field(0.85, ge=0.0, le=1.0, description="Threshold for EXACT_MATCH classification")
    possible_match_threshold: float = Field(0.50, ge=0.0, le=1.0, description="Threshold for POSSIBLE_MATCH classification")

    enable_fuzzy_matching: bool = Field(True, description="Enable fuzzy string comparison (Levenshtein / Jaro-Winkler)")
    enable_phonetic_matching: bool = Field(True, description="Enable phonetic matching (Soundex)")


class DemographicQuery(BaseModel):
    """Demographic query payload for patient matching."""

    first_name: Optional[str] = Field(None, max_length=100)
    middle_name: Optional[str] = Field(None, max_length=100)
    last_name: Optional[str] = Field(None, max_length=100)
    date_of_birth: Optional[date] = Field(None)
    phone: Optional[str] = Field(None, max_length=20)
    email: Optional[str] = Field(None, max_length=255)
    national_id: Optional[str] = Field(None, max_length=50, description="Government ID / SSN")
    hospital_id: Optional[uuid.UUID] = Field(None, description="Source hospital UUID")
    hospital_patient_id: Optional[str] = Field(None, max_length=100, description="Hospital Patient ID / MRN")
    address_line_1: Optional[str] = Field(None)
    city: Optional[str] = Field(None, max_length=100)
    state: Optional[str] = Field(None, max_length=100)
    country: Optional[str] = Field(None, max_length=100)
    postal_code: Optional[str] = Field(None, max_length=20)


class MatchScoreBreakdown(BaseModel):
    """Breakdown of individual similarity scores per demographic field."""

    name_score: float = Field(0.0, ge=0.0, le=1.0)
    dob_score: float = Field(0.0, ge=0.0, le=1.0)
    phone_score: float = Field(0.0, ge=0.0, le=1.0)
    email_score: float = Field(0.0, ge=0.0, le=1.0)
    government_id_score: float = Field(0.0, ge=0.0, le=1.0)
    hospital_id_score: float = Field(0.0, ge=0.0, le=1.0)
    address_score: float = Field(0.0, ge=0.0, le=1.0)


class CandidateMatch(BaseModel):
    """Candidate match result for a single patient."""

    model_config = ConfigDict(from_attributes=True)

    patient_id: uuid.UUID
    mpi_id: Optional[uuid.UUID] = None
    eupid: Optional[str] = None
    hospital_id: Optional[uuid.UUID] = None
    first_name: str
    middle_name: Optional[str] = None
    last_name: str
    date_of_birth: date
    email: Optional[str] = None
    phone: Optional[str] = None
    national_id: Optional[str] = None
    confidence_score: float = Field(..., ge=0.0, le=1.0)
    classification: MatchClassification
    score_breakdown: MatchScoreBreakdown
    recommendation: str


class PatientMatchRequest(BaseModel):
    """Request payload for finding patient matches."""

    demographics: DemographicQuery
    rule_config: Optional[MatchingRuleConfig] = None
    limit: int = Field(10, ge=1, le=100)


class PatientMatchResponse(BaseModel):
    """Response payload containing candidate patient matches."""

    query: DemographicQuery
    total_candidates_evaluated: int
    matches: list[CandidateMatch]


class PatientMergeRequest(BaseModel):
    """Request payload for human-approved patient merging."""

    target_patient_id: uuid.UUID = Field(..., description="Canonical patient ID to retain")
    source_patient_id: uuid.UUID = Field(..., description="Duplicate patient ID to merge into target")
    merge_reason: str = Field(..., min_length=3, description="Human operator justification for merge")
    merged_by_user_id: Optional[uuid.UUID] = Field(None, description="User ID approving the merge")
    confidence_score: Optional[float] = Field(None, ge=0.0, le=1.0)


class PatientMergeResponse(BaseModel):
    """Response payload after performing a patient record merge."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    target_patient_id: uuid.UUID
    source_patient_id: uuid.UUID
    target_mpi_id: uuid.UUID
    source_mpi_id: Optional[uuid.UUID] = None
    status: str
    merged_by_user_id: Optional[uuid.UUID] = None
    merge_reason: str
    confidence_score: Optional[float] = None
    created_at: datetime


class ConflictField(BaseModel):
    """Details a specific demographic attribute conflict between two patient records."""

    field_name: str
    target_value: Optional[str] = None
    source_value: Optional[str] = None


class DuplicateSuggestion(BaseModel):
    """A suggested duplicate patient pair with confidence score, classification, and conflicts."""

    model_config = ConfigDict(from_attributes=True)

    target_patient_id: uuid.UUID
    source_patient_id: uuid.UUID
    target_name: str
    source_name: str
    target_dob: date
    source_dob: date
    target_national_id: Optional[str] = None
    source_national_id: Optional[str] = None
    confidence_score: float = Field(..., ge=0.0, le=1.0)
    classification: MatchClassification
    score_breakdown: MatchScoreBreakdown
    conflicts: list[ConflictField] = Field(default_factory=list)
    recommendation: str


class DuplicateDetectionRequest(BaseModel):
    """Request payload for duplicate detection scan."""

    min_confidence: float = Field(0.50, ge=0.0, le=1.0, description="Minimum confidence threshold for suggestion")
    limit: int = Field(50, ge=1, le=200, description="Maximum duplicate pairs to return")


class DuplicateDetectionResponse(BaseModel):
    """Response payload containing detected duplicate patient pair suggestions."""

    total_duplicates_detected: int
    suggestions: list[DuplicateSuggestion]


class PatientUnmergeRequest(BaseModel):
    """Request payload for undoing a previous patient merge."""

    merge_history_id: uuid.UUID = Field(..., description="ID of the PatientMergeHistory record to undo")
    unmerge_reason: str = Field(..., min_length=3, description="Justification for reversing the merge")
    unmerged_by_user_id: Optional[uuid.UUID] = Field(None, description="User ID requesting the unmerge")


class PatientUnmergeResponse(BaseModel):
    """Response payload after undoing a patient merge."""

    model_config = ConfigDict(from_attributes=True)

    merge_history_id: uuid.UUID
    target_patient_id: uuid.UUID
    source_patient_id: uuid.UUID
    status: str = Field("unmerged", description="Updated merge history status")
    unmerged_by_user_id: Optional[uuid.UUID] = None
    unmerge_reason: str
    unmerged_at: datetime

