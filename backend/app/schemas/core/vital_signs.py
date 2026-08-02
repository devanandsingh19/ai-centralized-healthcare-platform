"""Pydantic DTO schemas for Vital Signs management."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class VitalSignsBase(BaseModel):
    """Base attributes for VitalSigns DTO."""

    patient_id: uuid.UUID = Field(..., description="Target Patient ID")
    encounter_id: Optional[uuid.UUID] = Field(None, description="Associated Encounter ID")
    recorded_by: Optional[uuid.UUID] = Field(None, description="User ID who recorded vitals")
    recorded_at: datetime = Field(default_factory=datetime.utcnow, description="Record timestamp")
    systolic_bp: Optional[int] = Field(None, description="Systolic Blood Pressure (mmHg)")
    diastolic_bp: Optional[int] = Field(None, description="Diastolic Blood Pressure (mmHg)")
    heart_rate: Optional[int] = Field(None, description="Heart Rate (bpm)")
    respiratory_rate: Optional[int] = Field(None, description="Respiratory Rate (breaths/min)")
    temperature: Optional[float] = Field(None, description="Temperature value")
    temperature_unit: Optional[str] = Field("C", max_length=10, description="Temperature unit: C, F")
    weight: Optional[float] = Field(None, description="Weight value")
    weight_unit: Optional[str] = Field("kg", max_length=10, description="Weight unit: kg, lbs")
    height: Optional[float] = Field(None, description="Height value")
    height_unit: Optional[str] = Field("cm", max_length=10, description="Height unit: cm, inches")
    bmi: Optional[float] = Field(None, description="Body Mass Index (kg/m2)")
    blood_sugar: Optional[float] = Field(None, description="Blood Glucose level")
    blood_sugar_context: Optional[str] = Field(None, max_length=30, description="Context: fasting, random, post_prandial")
    oxygen_saturation: Optional[float] = Field(None, description="SpO2 percentage")
    notes: Optional[str] = Field(None, description="Additional vital sign notes")


class VitalSignsCreate(VitalSignsBase):
    """Schema for creating a VitalSigns entry."""

    pass


class VitalSignsUpdate(BaseModel):
    """Schema for updating a VitalSigns entry."""

    systolic_bp: Optional[int] = None
    diastolic_bp: Optional[int] = None
    heart_rate: Optional[int] = None
    respiratory_rate: Optional[int] = None
    temperature: Optional[float] = None
    temperature_unit: Optional[str] = Field(None, max_length=10)
    weight: Optional[float] = None
    weight_unit: Optional[str] = Field(None, max_length=10)
    height: Optional[float] = None
    height_unit: Optional[str] = Field(None, max_length=10)
    bmi: Optional[float] = None
    blood_sugar: Optional[float] = None
    blood_sugar_context: Optional[str] = Field(None, max_length=30)
    oxygen_saturation: Optional[float] = None
    notes: Optional[str] = None


class VitalSignsRead(VitalSignsBase):
    """Schema for reading VitalSigns details."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    created_by: Optional[uuid.UUID] = None
    updated_by: Optional[uuid.UUID] = None
    is_deleted: bool = False


class VitalSignsPaginatedResponse(BaseModel):
    """Paginated list response for Vital Signs."""

    items: list[VitalSignsRead]
    total: int = Field(..., description="Total count of matching vital sign entries")
    page: int = Field(..., description="Current page number")
    page_size: int = Field(..., description="Page size limit")
    total_pages: int = Field(..., description="Total number of pages")
