"""Pydantic DTO schemas for MedicationDispense management."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


ALLOWED_DISPENSE_STATUSES = {
    "pending",
    "in_progress",
    "dispensed",
    "cancelled",
    "on_hold",
    "entered_in_error",
}


class MedicationDispenseBase(BaseModel):
    """Base attributes for MedicationDispense DTO."""

    dispense_number: str = Field(..., max_length=50, description="Unique dispense tracking number")
    pharmacy_id: uuid.UUID = Field(..., description="Pharmacy ID")
    patient_id: uuid.UUID = Field(..., description="Target Patient ID")
    medication_id: uuid.UUID = Field(..., description="Dispensed Medication ID")
    prescription_id: Optional[uuid.UUID] = Field(None, description="Associated Prescription ID")
    prescription_item_id: Optional[uuid.UUID] = Field(None, description="Associated Prescription Item ID")
    encounter_id: Optional[uuid.UUID] = Field(None, description="Associated Encounter ID")
    inventory_reference_id: Optional[uuid.UUID] = Field(None, description="Associated InventoryReference ID")
    dispenser_id: Optional[uuid.UUID] = Field(None, description="Dispensing User / Pharmacist ID")
    status: str = Field(
        "pending",
        max_length=30,
        description="Status: pending, in_progress, dispensed, cancelled, on_hold",
    )
    quantity_dispensed: float = Field(1.0, ge=0.0, description="Amount of medication dispensed")
    unit_of_measure: Optional[str] = Field(None, max_length=50, description="Unit e.g. tablets, mL, capsules")
    days_supply: Optional[int] = Field(None, gt=0, description="Days supply")
    dispensed_date: Optional[datetime] = Field(None, description="Completion timestamp")
    dosage_instruction: Optional[str] = Field(None, description="Patient dosage instructions")
    substitution_made: bool = Field(False, description="Whether drug substitution was made")
    substitution_reason: Optional[str] = Field(None, description="Reason for drug substitution")
    notes: Optional[str] = Field(None, description="Clinical/dispensing notes")
    cancellation_reason: Optional[str] = Field(None, description="Reason if cancelled")

    @field_validator("status")
    @classmethod
    def validate_status(cls, v: str) -> str:
        s = v.lower().strip()
        if s not in ALLOWED_DISPENSE_STATUSES:
            raise ValueError(
                f"Invalid status '{v}'. Allowed statuses: {', '.join(sorted(ALLOWED_DISPENSE_STATUSES))}"
            )
        return s


class MedicationDispenseCreate(MedicationDispenseBase):
    """Schema for creating a new MedicationDispense record."""

    pass


class MedicationDispenseUpdate(BaseModel):
    """Schema for updating a MedicationDispense record."""

    status: Optional[str] = Field(None, max_length=30)
    dispenser_id: Optional[uuid.UUID] = None
    quantity_dispensed: Optional[float] = Field(None, ge=0.0)
    unit_of_measure: Optional[str] = Field(None, max_length=50)
    days_supply: Optional[int] = Field(None, gt=0)
    dispensed_date: Optional[datetime] = None
    dosage_instruction: Optional[str] = None
    substitution_made: Optional[bool] = None
    substitution_reason: Optional[str] = None
    notes: Optional[str] = None
    cancellation_reason: Optional[str] = None

    @field_validator("status")
    @classmethod
    def validate_status(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        s = v.lower().strip()
        if s not in ALLOWED_DISPENSE_STATUSES:
            raise ValueError(
                f"Invalid status '{v}'. Allowed statuses: {', '.join(sorted(ALLOWED_DISPENSE_STATUSES))}"
            )
        return s


class MedicationDispenseStatusUpdate(BaseModel):
    """Schema for updating the status of a dispense order with reason."""

    status: str = Field(..., max_length=30, description="New status (e.g. dispensed, cancelled)")
    change_reason: Optional[str] = Field(None, description="Reason for status update")
    notes: Optional[str] = Field(None, description="Additional notes")

    @field_validator("status")
    @classmethod
    def validate_status(cls, v: str) -> str:
        s = v.lower().strip()
        if s not in ALLOWED_DISPENSE_STATUSES:
            raise ValueError(
                f"Invalid status '{v}'. Allowed statuses: {', '.join(sorted(ALLOWED_DISPENSE_STATUSES))}"
            )
        return s


class MedicationDispenseRead(MedicationDispenseBase):
    """Schema for reading MedicationDispense details."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    created_by: Optional[uuid.UUID] = None
    updated_by: Optional[uuid.UUID] = None
    is_deleted: bool = False


class MedicationDispensePaginatedResponse(BaseModel):
    """Paginated response for MedicationDispense list."""

    items: list[MedicationDispenseRead]
    total: int = Field(..., description="Total matching records")
    page: int = Field(..., description="Current page number")
    page_size: int = Field(..., description="Items per page")
    total_pages: int = Field(..., description="Total pages count")
