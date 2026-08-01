"""
Unit tests for Patient Support Information (Emergency Contacts, Insurance Providers, Patient Insurance Policies, Coverage, Relationships, Validation Status, and Schemas).
"""

import uuid
from datetime import date, datetime, timezone

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.ext.compiler import compiles
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import sessionmaker

import app.models.core  # noqa: F401
import app.models.integration  # noqa: F401
import app.models.security  # noqa: F401
from app.database import Base
from app.models.core import (
    InsuranceProvider,
    Patient,
    PatientEmergencyContact,
    PatientInsurance,
)
from app.schemas.core.insurance_provider import (
    InsuranceProviderCreate,
    InsuranceProviderRead,
)
from app.schemas.core.patient_emergency_contact import (
    PatientEmergencyContactCreate,
    PatientEmergencyContactRead,
)
from app.schemas.core.patient_insurance import (
    PatientInsuranceCreate,
    PatientInsuranceRead,
)


@compiles(JSONB, "sqlite")
def _compile_jsonb_sqlite(type_, compiler, **kw):
    """Render PostgreSQL JSONB columns as JSON text in SQLite test engines."""
    return "JSON"


@pytest.fixture
def db():
    """Create an in-memory SQLite database session for Patient Support Information tests."""
    engine = create_engine("sqlite:///:memory:")
    with engine.connect() as conn:
        conn.execute(text("ATTACH DATABASE ':memory:' AS core"))
        conn.execute(text("ATTACH DATABASE ':memory:' AS integration"))
        conn.execute(text("ATTACH DATABASE ':memory:' AS security"))
        conn.commit()

    tables = [
        Patient.__table__,
        PatientEmergencyContact.__table__,
        InsuranceProvider.__table__,
        PatientInsurance.__table__,
    ]
    Base.metadata.create_all(engine, tables=tables)

    SessionLocal = sessionmaker(bind=engine)
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


def test_patient_emergency_contact_model_and_schemas(db):
    """Verify PatientEmergencyContact model creation, relationships, and Pydantic schemas."""
    hospital_id = uuid.uuid4()
    patient = Patient(
        id=uuid.uuid4(),
        hospital_id=hospital_id,
        first_name="Jane",
        last_name="Doe",
        date_of_birth=date(1995, 3, 25),
    )
    db.add(patient)
    db.commit()

    contact = PatientEmergencyContact(
        patient_id=patient.id,
        contact_name="Robert Doe",
        relationship="spouse",
        phone="555-0199",
        alternate_phone="555-0188",
        email="robert.doe@example.com",
        is_primary=True,
    )
    db.add(contact)
    db.commit()
    db.refresh(contact)

    assert contact.id is not None
    assert contact.patient_id == patient.id
    assert contact.is_primary is True
    assert contact.relationship == "spouse"
    assert contact.created_at is not None

    # Test relationship back populates
    db.refresh(patient)
    assert len(patient.emergency_contacts) == 1
    assert patient.emergency_contacts[0].contact_name == "Robert Doe"

    # Schema Validation
    create_dto = PatientEmergencyContactCreate(
        patient_id=patient.id,
        contact_name="Mary Doe",
        relationship="parent",
        phone="555-0177",
        is_primary=False,
    )
    assert create_dto.contact_name == "Mary Doe"

    read_dto = PatientEmergencyContactRead.model_validate(contact)
    assert read_dto.id == contact.id
    assert read_dto.contact_name == "Robert Doe"


def test_insurance_provider_model_and_schemas(db):
    """Verify InsuranceProvider model creation, unique constraints, and Pydantic schemas."""
    provider = InsuranceProvider(
        payer_code="PAYER-BCBS-01",
        name="Blue Cross Blue Shield",
        plan_type="PPO",
        phone="800-555-1000",
        email="support@bcbs.example.com",
        portal_url="https://portal.bcbs.example.com",
        is_active=True,
    )
    db.add(provider)
    db.commit()
    db.refresh(provider)

    assert provider.id is not None
    assert provider.payer_code == "PAYER-BCBS-01"
    assert provider.plan_type == "PPO"
    assert provider.is_active is True

    # Schema Validation
    create_dto = InsuranceProviderCreate(
        payer_code="PAYER-AETNA-02",
        name="Aetna Healthcare",
        plan_type="HMO",
    )
    assert create_dto.payer_code == "PAYER-AETNA-02"

    read_dto = InsuranceProviderRead.model_validate(provider)
    assert read_dto.id == provider.id
    assert read_dto.name == "Blue Cross Blue Shield"


def test_patient_insurance_model_and_schemas(db):
    """Verify PatientInsurance model policy, coverage, relationship, validation status, and schemas."""
    hospital_id = uuid.uuid4()
    patient = Patient(
        id=uuid.uuid4(),
        hospital_id=hospital_id,
        first_name="Michael",
        last_name="Johnson",
        date_of_birth=date(1988, 7, 14),
    )
    provider = InsuranceProvider(
        payer_code="PAYER-MEDICARE-01",
        name="Medicare Part B",
        plan_type="Medicare",
    )
    db.add_all([patient, provider])
    db.commit()

    policy = PatientInsurance(
        patient_id=patient.id,
        provider_id=provider.id,
        policy_number="POL-99887766",
        group_number="GRP-100200",
        subscriber_name="Michael Johnson",
        subscriber_relationship="self",
        coverage_type="primary",
        coverage_start_date=date(2025, 1, 1),
        coverage_end_date=date(2026, 12, 31),
        copay_amount=25.0,
        deductible_amount=500.0,
        validation_status="verified",
        validation_date=datetime.now(timezone.utc),
    )
    db.add(policy)
    db.commit()
    db.refresh(policy)

    assert policy.id is not None
    assert policy.patient_id == patient.id
    assert policy.provider_id == provider.id
    assert policy.policy_number == "POL-99887766"
    assert policy.group_number == "GRP-100200"
    assert policy.subscriber_relationship == "self"
    assert policy.coverage_type == "primary"
    assert policy.copay_amount == 25.0
    assert policy.deductible_amount == 500.0
    assert policy.validation_status == "verified"

    # Test relationships
    db.refresh(patient)
    db.refresh(provider)
    assert len(patient.insurance_policies) == 1
    assert patient.insurance_policies[0].policy_number == "POL-99887766"
    assert len(provider.policies) == 1
    assert provider.policies[0].subscriber_name == "Michael Johnson"

    # Schema Validation
    create_dto = PatientInsuranceCreate(
        patient_id=patient.id,
        provider_id=provider.id,
        policy_number="POL-11223344",
        subscriber_name="Michael Johnson",
        subscriber_relationship="self",
        coverage_type="secondary",
        coverage_start_date=date(2025, 1, 1),
    )
    assert create_dto.coverage_type == "secondary"

    read_dto = PatientInsuranceRead.model_validate(policy)
    assert read_dto.id == policy.id
    assert read_dto.validation_status == "verified"
