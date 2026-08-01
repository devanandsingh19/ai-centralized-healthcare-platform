"""
Unit tests for Patient Management domain models and Pydantic DTO schemas.
"""

import uuid
from datetime import date, datetime, timezone

import pytest

from app.models.core import (
    Patient,
    PatientAddress,
    PatientContactInfo,
    PatientDemographicMetadata,
    PatientGuardian,
)
from app.schemas.core import (
    PatientAddressCreate,
    PatientAddressRead,
    PatientContactInfoCreate,
    PatientContactInfoRead,
    PatientCreate,
    PatientDemographicMetadataCreate,
    PatientDemographicMetadataRead,
    PatientGuardianCreate,
    PatientGuardianRead,
    PatientRead,
)


def test_patient_demographics_model_extended_fields():
    """Verify Patient model extended demographic attributes (gender, blood_group, nationality, preferred_language)."""
    p_id = uuid.uuid4()
    h_id = uuid.uuid4()
    dob = date(1988, 3, 20)

    patient = Patient(
        id=p_id,
        hospital_id=h_id,
        first_name="Robert",
        last_name="Johnson",
        date_of_birth=dob,
        gender="male",
        blood_group="O+",
        marital_status="married",
        nationality="American",
        preferred_language="Spanish",
        religion="Christianity",
        ethnicity="Hispanic/Latino",
    )

    assert patient.gender == "male"
    assert patient.blood_group == "O+"
    assert patient.nationality == "American"
    assert patient.preferred_language == "Spanish"
    assert patient.religion == "Christianity"
    assert patient.ethnicity == "Hispanic/Latino"


def test_patient_address_contact_guardian_models():
    """Verify PatientAddress, PatientContactInfo, PatientGuardian, and PatientDemographicMetadata ORM models."""
    p_id = uuid.uuid4()

    # Address
    address = PatientAddress(
        id=uuid.uuid4(),
        patient_id=p_id,
        address_type="home",
        address_line_1="742 Evergreen Terrace",
        city="Springfield",
        state="OR",
        country="USA",
        postal_code="97477",
        is_primary=True,
    )
    assert address.address_type == "home"
    assert address.city == "Springfield"
    assert address.is_primary is True

    # Contact Info
    contact = PatientContactInfo(
        id=uuid.uuid4(),
        patient_id=p_id,
        contact_type="phone",
        contact_value="555-0147",
        use_code="mobile",
        is_primary=True,
    )
    assert contact.contact_type == "phone"
    assert contact.contact_value == "555-0147"

    # Guardian
    guardian = PatientGuardian(
        id=uuid.uuid4(),
        patient_id=p_id,
        guardian_type="parent",
        first_name="Mary",
        last_name="Johnson",
        relationship="mother",
        phone="555-0188",
        email="mary.johnson@example.com",
        is_primary=True,
    )
    assert guardian.relationship == "mother"
    assert guardian.first_name == "Mary"

    # Demographic Metadata
    meta = PatientDemographicMetadata(
        id=uuid.uuid4(),
        patient_id=p_id,
        ethnicity="Hispanic",
        race="White",
        religion="Christianity",
        occupation="Software Engineer",
        employment_status="employed",
        education_level="Bachelor",
        extra_metadata={"preferred_clinic": "North Wing"},
    )
    assert meta.occupation == "Software Engineer"
    assert meta.extra_metadata["preferred_clinic"] == "North Wing"


def test_patient_management_pydantic_schemas():
    """Verify Pydantic DTO schemas for Patient Address, Contact Info, Guardian, Metadata, and PatientRead."""
    p_id = uuid.uuid4()
    h_id = uuid.uuid4()
    dob = date(1992, 11, 5)

    addr_in = PatientAddressCreate(
        patient_id=p_id,
        address_type="home",
        address_line_1="100 Oak St",
        city="Seattle",
        state="WA",
        postal_code="98101",
        is_primary=True,
    )
    assert addr_in.city == "Seattle"

    contact_in = PatientContactInfoCreate(
        patient_id=p_id,
        contact_type="email",
        contact_value="robert.j@example.com",
        is_primary=True,
    )
    assert contact_in.contact_value == "robert.j@example.com"

    guardian_in = PatientGuardianCreate(
        patient_id=p_id,
        guardian_type="legal_guardian",
        first_name="David",
        last_name="Smith",
        relationship="uncle",
        is_primary=True,
    )
    assert guardian_in.relationship == "uncle"

    meta_in = PatientDemographicMetadataCreate(
        patient_id=p_id,
        occupation="Teacher",
    )
    assert meta_in.occupation == "Teacher"

    now = datetime.now(timezone.utc)
    patient_read = PatientRead(
        id=p_id,
        hospital_id=h_id,
        first_name="Robert",
        last_name="Johnson",
        date_of_birth=dob,
        gender="male",
        blood_group="O+",
        nationality="American",
        preferred_language="Spanish",
        created_at=now,
        updated_at=now,
        is_deleted=False,
    )
    assert patient_read.nationality == "American"
    assert patient_read.preferred_language == "Spanish"
    assert patient_read.blood_group == "O+"
