"""Pydantic DTO schemas for MedicationAdministration (MAR) management."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


ALLOWED_MAR_STATUSES = {
    "given",
    "not_given",
    "refused",
    "self_administered",
    "partially_administered",
}


class MedicationAdministrationBase(BaseModel):
    """Base attributes for MedicationAdministration MAR DTO."""

    administration_number: str = Field(..., max_length=50, description="Unique MAR record identifier")
    patient_id: uuid.UUID = Field(..., description="Target Patient ID")
    medication_id: uuid.UUID = Field(..., description="Administered Medication ID")
    dispense_id: Optional[uuid.UUID] = Field(None, description="Associated MedicationDispense ID")
    prescription_id: Optional[uuid.UUID] = Field(None, description="Associated Prescription ID")
    encounter_id: Optional[uuid.UUID] = Field(None, description="Associated Encounter ID")
    administered_by_id: Optional[uuid.UUID] = Field(
        None, description="Practitioner/Nurse User ID who administered drug (Administered By)"
    )
    administered_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        description="Administration timestamp (Administration Time)",
    )
    dose_quantity: float = Field(..., gt=0.0, description="Numerical dose administered (Dose)")
    dose_unit: str = Field(..., max_length=50, description="Dose unit e.g. mg, mL, tablets (Dose Unit)")
    route: Optional[str] = Field(None, max_length=50, description="Route e.g. Oral, IV, Subcutaneous")
    site: Optional[str] = Field(None, max_length=100, description="Anatomical site e.g. Left Arm, Deltoid")
    status: str = Field(
        "given",
        max_length=30,
        description="Status: given, not_given, refused, self_administered, partially_administered",
    )
    reason_not_given: Optional[str] = Field(None, description="Reason if not given or refused")
    notes: Optional[str] = Field(None, description="Clinical administration notes")

    @field_validator("status")
    @classmethod
    def validate_status(cls, v: str) -> str:
        s = v.lower().strip()
        if s not in ALLOWED_MAR_STATUSES:
            raise ValueError(
                f"Invalid status '{v}'. Allowed statuses: {', '.join(sorted(ALLOWED_MAR_STATUSES))}"
            )
        return s


class MedicationAdministrationCreate(MedicationAdministrationBase):
    """Schema for creating a MedicationAdministration MAR record."""

    pass


class MedicationAdministrationUpdate(BaseModel):
    """Schema for updating a MedicationAdministration MAR record."""

    administered_by_id: Optional[uuid.UUID] = None
    administered_at: Optional[datetime] = None
    dose_quantity: Optional[float] = Field(None, gt=0.0)
    dose_unit: Optional[str] = Field(None, max_length=50)
    route: Optional[str] = Field(None, max_length=50)
    site: Optional[str] = Field(None, max_length=100)
    status: Optional[str] = Field(None, max_length=30)
    reason_not_given: Optional[str] = None
    notes: Optional[str] = None

    @field_validator("status")
    @classmethod
    def validate_status(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        s = v.lower().strip()
        if s not in ALLOWED_MAR_STATUSES:
            raise ValueError(
                f"Invalid status '{v}'. Allowed statuses: {', '.join(sorted(ALLOWED_MAR_STATUSES))}"
            )
        return s


class MedicationAdministrationRead(MedicationAdministrationBase):
    """Schema for reading MedicationAdministration details."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    created_by: Optional[uuid.UUID] = None
    updated_by: Optional[uuid.UUID] = None
    is_deleted: bool = False


class MedicationAdministrationPaginatedResponse(BaseModel):
    """Paginated response for MedicationAdministration list."""

    items: list[MedicationAdministrationRead]
    total: int = Field(..., description="Total matching records")
    page: int = Field(..., description="Current page number")
    page_size: int = Field(..., description="Items per page")
    total_pages: int = Field(..., description="Total pages count")
