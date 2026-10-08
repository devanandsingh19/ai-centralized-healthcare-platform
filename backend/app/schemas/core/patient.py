"""Pydantic DTO schemas for Patient management."""

from __future__ import annotations

import uuid
from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field, computed_field, field_validator

from app.schemas.core.master_patient_index import MasterPatientIndexRead
from app.schemas.core.patient_address import PatientAddressRead
from app.schemas.core.patient_alias import PatientAliasRead
from app.schemas.core.patient_contact_info import PatientContactInfoRead
from app.schemas.core.patient_demographic_metadata import PatientDemographicMetadataRead
from app.schemas.core.patient_emergency_contact import PatientEmergencyContactRead
from app.schemas.core.patient_guardian import PatientGuardianRead
from app.schemas.core.patient_identifier import PatientIdentifierRead
from app.schemas.core.patient_insurance import PatientInsuranceRead


class PatientBase(BaseModel):
    """Base attributes for Patient DTO with strict healthcare validation."""

    hospital_id: uuid.UUID = Field(..., description="Hospital Organization ID")
    first_name: str = Field(..., min_length=1, max_length=100, description="Patient first name")
    middle_name: Optional[str] = Field(None, max_length=100)
    last_name: str = Field(..., min_length=1, max_length=100, description="Patient last name")
    date_of_birth: date = Field(..., description="Date of birth")
    gender: str = Field("unknown", max_length=20, description="Gender: male, female, other, unknown")
    blood_group: Optional[str] = Field(None, max_length=10, description="Blood group: A+, A-, B+, B-, AB+, AB-, O+, O-, unknown")
    marital_status: Optional[str] = Field(None, max_length=20)
    nationality: Optional[str] = Field("American", max_length=100)
    preferred_language: Optional[str] = Field("English", max_length=50)
    religion: Optional[str] = Field(None, max_length=100)
    ethnicity: Optional[str] = Field(None, max_length=100)
    email: Optional[str] = Field(None, max_length=255)
    phone: Optional[str] = Field(None, max_length=20)
    national_id: Optional[str] = Field(None, max_length=50)
    address_line_1: Optional[str] = None
    address_line_2: Optional[str] = None
    city: Optional[str] = Field(None, max_length=100)
    state: Optional[str] = Field(None, max_length=100)
    country: Optional[str] = Field("USA", max_length=100)
    postal_code: Optional[str] = Field(None, max_length=20)
    emergency_contact_name: Optional[str] = Field(None, max_length=200)
    emergency_contact_phone: Optional[str] = Field(None, max_length=20)
    emergency_contact_relationship: Optional[str] = Field(None, max_length=50)

    @field_validator("date_of_birth")
    @classmethod
    def validate_dob(cls, v: date) -> date:
        if v > date.today():
            raise ValueError("Date of birth cannot be in the future")
        if v.year < 1880:
            raise ValueError("Date of birth is outside valid historical range (must be after 1880)")
        return v

    @field_validator("first_name", "last_name")
    @classmethod
    def sanitize_names(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Name cannot be empty or whitespace only")
        if any(bad in cleaned.lower() for bad in ("<script", "</script", "javascript:", "<html")):
            raise ValueError("Invalid characters or potential script tag detected in name field")
        return cleaned

    @field_validator("national_id")
    @classmethod
    def validate_national_id(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        cleaned = v.strip()
        if not cleaned:
            return None
        if any(bad in cleaned.lower() for bad in ("<script", "</script", "javascript:", "<html", ";", "--")):
            raise ValueError("Invalid characters or potential injection string detected in national ID")
        return cleaned


class PatientCreate(PatientBase):
    """Schema for creating a new Patient record."""

    mpi_id: Optional[uuid.UUID] = Field(None, description="Optional associated Master Patient Index ID")


class PatientUpdate(BaseModel):
    """Schema for updating an existing Patient record."""

    first_name: Optional[str] = Field(None, max_length=100)
    middle_name: Optional[str] = Field(None, max_length=100)
    last_name: Optional[str] = Field(None, max_length=100)
    date_of_birth: Optional[date] = None
    gender: Optional[str] = Field(None, max_length=20)
    blood_group: Optional[str] = Field(None, max_length=10)
    marital_status: Optional[str] = Field(None, max_length=20)
    nationality: Optional[str] = Field(None, max_length=100)
    preferred_language: Optional[str] = Field(None, max_length=50)
    religion: Optional[str] = Field(None, max_length=100)
    ethnicity: Optional[str] = Field(None, max_length=100)
    email: Optional[str] = Field(None, max_length=255)
    phone: Optional[str] = Field(None, max_length=20)
    national_id: Optional[str] = Field(None, max_length=50)
    address_line_1: Optional[str] = None
    address_line_2: Optional[str] = None
    city: Optional[str] = Field(None, max_length=100)
    state: Optional[str] = Field(None, max_length=100)
    country: Optional[str] = Field(None, max_length=100)
    postal_code: Optional[str] = Field(None, max_length=20)
    emergency_contact_name: Optional[str] = Field(None, max_length=200)
    emergency_contact_phone: Optional[str] = Field(None, max_length=20)
    emergency_contact_relationship: Optional[str] = Field(None, max_length=50)


class PatientRead(PatientBase):
    """Schema for reading Patient details."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    mpi_id: Optional[uuid.UUID] = None
    created_at: datetime
    updated_at: datetime
    created_by: Optional[uuid.UUID] = None
    updated_by: Optional[uuid.UUID] = None
    is_deleted: bool = False

    mpi: Optional[MasterPatientIndexRead] = None
    identifiers: list[PatientIdentifierRead] = Field(default_factory=list)
    aliases: list[PatientAliasRead] = Field(default_factory=list)
    addresses: list[PatientAddressRead] = Field(default_factory=list)
    contacts: list[PatientContactInfoRead] = Field(default_factory=list)
    guardians: list[PatientGuardianRead] = Field(default_factory=list)
    emergency_contacts: list[PatientEmergencyContactRead] = Field(default_factory=list)
    insurance_policies: list[PatientInsuranceRead] = Field(default_factory=list)
    demographic_metadata: Optional[PatientDemographicMetadataRead] = None

    @computed_field
    @property
    def masked_national_id(self) -> Optional[str]:
        """HIPAA Minimum Necessary standard: Masked national ID for privacy-compliant display."""
        if not self.national_id:
            return None
        from app.security.encryption import DataEncryptionService
        return DataEncryptionService.mask_sensitive(self.national_id)

    @computed_field
    @property
    def masked_email(self) -> Optional[str]:
        """HIPAA Minimum Necessary standard: Masked email."""
        if not self.email:
            return None
        from app.security.encryption import DataEncryptionService
        return DataEncryptionService.mask_email(str(self.email))

    @computed_field
    @property
    def masked_phone(self) -> Optional[str]:
        """HIPAA Minimum Necessary standard: Masked phone."""
        if not self.phone:
            return None
        from app.security.encryption import DataEncryptionService
        return DataEncryptionService.mask_phone(self.phone)



class PatientPaginatedResponse(BaseModel):
    """Paginated list response for Patient search/listing."""

    items: list[PatientRead]
    total: int = Field(..., ge=0, description="Total patient count")
    page: int = Field(..., ge=1, description="Current page number")
    limit: int = Field(..., ge=1, description="Page size limit")
    total_pages: int = Field(..., ge=0, description="Total available pages")
