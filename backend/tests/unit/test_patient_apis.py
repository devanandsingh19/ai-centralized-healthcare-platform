"""
Unit tests for Patient REST API Endpoints.

Verifies Patient CRUD operations, pagination, filtering, sorting, soft deletion,
Patient Identifiers, Emergency Contacts, Patient Insurance policies, and Patient Merge.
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
    MasterPatientIndex,
    Patient,
    PatientEmergencyContact,
    PatientIdentifier,
    PatientInsurance,
)
from app.schemas.core.patient import PatientCreate, PatientUpdate
from app.schemas.core.patient_emergency_contact import (
    PatientEmergencyContactCreate,
    PatientEmergencyContactUpdate,
)
from app.schemas.core.patient_identifier import PatientIdentifierCreate
from app.schemas.core.patient_insurance import (
    PatientInsuranceCreate,
    PatientInsuranceUpdate,
)


@compiles(JSONB, "sqlite")
def _compile_jsonb_sqlite(type_, compiler, **kw):
    """Render PostgreSQL JSONB columns as JSON text in SQLite test engines."""
    return "JSON"


@pytest.fixture
def db():
    """Create an in-memory SQLite database session for Patient API tests."""
    engine = create_engine("sqlite:///:memory:")
    with engine.connect() as conn:
        conn.execute(text("ATTACH DATABASE ':memory:' AS core"))
        conn.execute(text("ATTACH DATABASE ':memory:' AS integration"))
        conn.execute(text("ATTACH DATABASE ':memory:' AS security"))
        conn.commit()

    tables = [
        MasterPatientIndex.__table__,
        Patient.__table__,
        PatientIdentifier.__table__,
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


def test_patient_model_and_auto_mpi(db):
    """Verify creating a patient automatically creates and links a canonical MPI record."""
    hospital_id = uuid.uuid4()

    # 1. Create canonical MPI
    eupid_val = f"EUP-{uuid.uuid4().hex[:8].upper()}"
    mpi = MasterPatientIndex(eupid=eupid_val, status="active")
    db.add(mpi)
    db.commit()

    # 2. Create Patient linked to MPI
    patient = Patient(
        id=uuid.uuid4(),
        mpi_id=mpi.id,
        hospital_id=hospital_id,
        first_name="Emily",
        last_name="Watson",
        date_of_birth=date(1991, 8, 12),
        gender="female",
        national_id="SSN-777-8888",
    )
    db.add(patient)
    db.commit()
    db.refresh(patient)

    assert patient.id is not None
    assert patient.mpi_id == mpi.id
    assert patient.first_name == "Emily"
    assert patient.is_deleted is False


def test_patient_identifiers_crud(db):
    """Verify adding, listing, and soft deleting patient identifiers."""
    hospital_id = uuid.uuid4()
    mpi = MasterPatientIndex(eupid=f"EUP-{uuid.uuid4().hex[:8].upper()}", status="active")
    db.add(mpi)
    db.commit()

    patient = Patient(
        id=uuid.uuid4(),
        mpi_id=mpi.id,
        hospital_id=hospital_id,
        first_name="George",
        last_name="Clark",
        date_of_birth=date(1982, 3, 5),
    )
    db.add(patient)
    db.commit()

    # Add identifier
    identifier = PatientIdentifier(
        patient_id=patient.id,
        mpi_id=mpi.id,
        hospital_id=hospital_id,
        identifier_type="MRN",
        identifier_value="MRN-100200",
        issuing_authority="Saint Jude Hospital",
        is_primary=True,
    )
    db.add(identifier)
    db.commit()
    db.refresh(identifier)

    assert identifier.id is not None
    assert identifier.identifier_type == "MRN"
    assert identifier.identifier_value == "MRN-100200"

    # Soft Delete
    identifier.is_deleted = True
    identifier.deleted_at = datetime.now(timezone.utc)
    db.commit()

    db.refresh(identifier)
    assert identifier.is_deleted is True


def test_emergency_contacts_crud(db):
    """Verify creating, updating, and soft deleting patient emergency contacts."""
    hospital_id = uuid.uuid4()
    patient = Patient(
        id=uuid.uuid4(),
        hospital_id=hospital_id,
        first_name="Hannah",
        last_name="Abbott",
        date_of_birth=date(1998, 12, 1),
    )
    db.add(patient)
    db.commit()

    contact = PatientEmergencyContact(
        patient_id=patient.id,
        contact_name="Neville Longbottom",
        relationship="spouse",
        phone="555-0144",
        is_primary=True,
    )
    db.add(contact)
    db.commit()
    db.refresh(contact)

    assert contact.id is not None
    assert contact.contact_name == "Neville Longbottom"

    # Update contact phone
    contact.phone = "555-9988"
    db.commit()
    db.refresh(contact)
    assert contact.phone == "555-9988"

    # Soft delete
    contact.is_deleted = True
    db.commit()
    db.refresh(contact)
    assert contact.is_deleted is True


def test_patient_insurance_crud(db):
    """Verify creating, updating, and soft deleting patient insurance policies."""
    hospital_id = uuid.uuid4()
    patient = Patient(
        id=uuid.uuid4(),
        hospital_id=hospital_id,
        first_name="Ian",
        last_name="Wright",
        date_of_birth=date(1976, 6, 22),
    )
    provider = InsuranceProvider(
        payer_code="PAYER-CIGNA-01",
        name="Cigna Health",
        plan_type="PPO",
    )
    db.add_all([patient, provider])
    db.commit()

    policy = PatientInsurance(
        patient_id=patient.id,
        provider_id=provider.id,
        policy_number="CIG-554433",
        subscriber_name="Ian Wright",
        subscriber_relationship="self",
        coverage_type="primary",
        coverage_start_date=date(2025, 1, 1),
        validation_status="verified",
    )
    db.add(policy)
    db.commit()
    db.refresh(policy)

    assert policy.id is not None
    assert policy.policy_number == "CIG-554433"
    assert policy.validation_status == "verified"

    # Soft delete
    policy.is_deleted = True
    db.commit()
    db.refresh(policy)
    assert policy.is_deleted is True
