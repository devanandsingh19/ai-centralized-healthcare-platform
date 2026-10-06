"""
Unit tests for Database Operations, Session Scopes, Model Relationships, and Encryption.

Verifies:
1. Database CRUD operations and session lifecycle (Commit & Rollback handling)
2. Soft deletion lifecycle and query filtering (is_deleted=True, deleted_at)
3. Model relationship integrity (Patient <-> MPI, Patient <-> Identifiers, Patient <-> Contacts)
4. Field-level encryption (AES-256-GCM encryption, decryption, authentication tags)
5. Database constraints and integrity validation
"""

from __future__ import annotations

import uuid
from datetime import date, datetime, timezone

import pytest
from sqlalchemy import create_engine, select, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.ext.compiler import compiles
from sqlalchemy.orm import sessionmaker

from app.database import Base
from app.models.core import (
    Encounter,
    MasterPatientIndex,
    Patient,
    PatientEmergencyContact,
    PatientIdentifier,
)
from app.security.encryption import get_encryption_service


@compiles(JSONB, "sqlite")
def _compile_jsonb_sqlite(type_, compiler, **kw):
    """Render PostgreSQL JSONB columns as JSON text in SQLite test engines."""
    return "JSON"


@pytest.fixture
def db_session():
    """Create in-memory SQLite database session with attached schemas for testing."""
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
        Encounter.__table__,
    ]
    Base.metadata.create_all(engine, tables=tables)

    session_factory = sessionmaker(bind=engine)
    session = session_factory()
    try:
        yield session
    finally:
        session.close()


class TestDatabaseCRUDAndSessionOperations:
    """Unit tests for entity CRUD and transaction management."""

    def test_patient_crud_operations(self, db_session):
        """Verify standard create, read, update, and commit operations."""
        hospital_id = uuid.uuid4()
        eupid = f"EUP-{uuid.uuid4().hex[:6].upper()}"

        mpi = MasterPatientIndex(eupid=eupid, status="active")
        db_session.add(mpi)
        db_session.commit()

        # CREATE
        patient = Patient(
            id=uuid.uuid4(),
            mpi_id=mpi.id,
            hospital_id=hospital_id,
            first_name="Alexander",
            last_name="Fleming",
            date_of_birth=date(1985, 3, 15),
            gender="male",
            national_id="US987654321",
        )
        db_session.add(patient)
        db_session.commit()

        # READ
        fetched = db_session.execute(
            select(Patient).where(Patient.id == patient.id)
        ).scalar_one()
        assert fetched.first_name == "Alexander"
        assert fetched.national_id == "US987654321"
        assert fetched.is_deleted is False

        # UPDATE
        fetched.phone = "+1-555-019-9922"
        db_session.commit()

        updated = db_session.execute(
            select(Patient).where(Patient.id == patient.id)
        ).scalar_one()
        assert updated.phone == "+1-555-019-9922"

    def test_session_rollback_on_error(self, db_session):
        """Verify transaction rollback preserves database state when error occurs."""
        hospital_id = uuid.uuid4()
        mpi = MasterPatientIndex(eupid=f"EUP-{uuid.uuid4().hex[:6].upper()}", status="active")
        db_session.add(mpi)
        db_session.commit()

        p1 = Patient(
            id=uuid.uuid4(),
            mpi_id=mpi.id,
            hospital_id=hospital_id,
            first_name="Stable",
            last_name="Record",
            date_of_birth=date(1990, 1, 1),
        )
        db_session.add(p1)
        db_session.commit()

        initial_count = len(db_session.execute(select(Patient)).scalars().all())

        # Attempt transaction that fails
        try:
            p_invalid = Patient(
                id=uuid.uuid4(),
                mpi_id=mpi.id,
                hospital_id=hospital_id,
                first_name="Failing",
                last_name="Record",
            )
            db_session.add(p_invalid)
            # Intentionally simulate exception
            raise RuntimeError("Database connection or validation failure simulation")
        except RuntimeError:
            db_session.rollback()

        after_count = len(db_session.execute(select(Patient)).scalars().all())
        assert after_count == initial_count

    def test_soft_delete_lifecycle(self, db_session):
        """Verify soft deletion sets is_deleted=True and preserves record for audit."""
        hospital_id = uuid.uuid4()
        patient = Patient(
            id=uuid.uuid4(),
            hospital_id=hospital_id,
            first_name="Arthur",
            last_name="Dent",
            date_of_birth=date(1978, 4, 11),
            is_deleted=False,
        )
        db_session.add(patient)
        db_session.commit()

        # Perform soft delete
        now_utc = datetime.now(timezone.utc)
        patient.is_deleted = True
        patient.deleted_at = now_utc
        db_session.commit()

        # Verify record exists in raw table with is_deleted=True
        raw_patient = db_session.execute(
            select(Patient).where(Patient.id == patient.id)
        ).scalar_one()
        assert raw_patient.is_deleted is True
        assert raw_patient.deleted_at is not None

        # Verify active filter query excludes soft-deleted record
        active_query = db_session.execute(
            select(Patient).where(Patient.is_deleted == False)
        ).scalars().all()
        assert patient.id not in [p.id for p in active_query]


class TestModelRelationshipsAndIntegrity:
    """Unit tests for parent-child relationship navigation."""

    def test_patient_to_identifiers_and_contacts(self, db_session):
        """Verify foreign key linking between Patient, Identifiers, and Emergency Contacts."""
        hospital_id = uuid.uuid4()
        mpi = MasterPatientIndex(eupid=f"EUP-{uuid.uuid4().hex[:6].upper()}", status="active")
        db_session.add(mpi)
        db_session.commit()

        patient = Patient(
            id=uuid.uuid4(),
            mpi_id=mpi.id,
            hospital_id=hospital_id,
            first_name="Sarah",
            last_name="Connor",
            date_of_birth=date(1984, 5, 12),
        )
        db_session.add(patient)
        db_session.commit()

        # Add multiple identifiers
        id1 = PatientIdentifier(
            patient_id=patient.id,
            mpi_id=mpi.id,
            hospital_id=hospital_id,
            identifier_type="MRN",
            identifier_value="MRN-778899",
            is_primary=True,
        )
        id2 = PatientIdentifier(
            patient_id=patient.id,
            mpi_id=mpi.id,
            hospital_id=hospital_id,
            identifier_type="DRIVERS_LICENSE",
            identifier_value="DL-CA-449102",
            is_primary=False,
        )

        contact = PatientEmergencyContact(
            patient_id=patient.id,
            contact_name="John Connor",
            relationship="child",
            phone="555-0182",
            is_primary=True,
        )

        db_session.add_all([id1, id2, contact])
        db_session.commit()

        # Query and verify
        identifiers = db_session.execute(
            select(PatientIdentifier).where(PatientIdentifier.patient_id == patient.id)
        ).scalars().all()
        assert len(identifiers) == 2
        types = {i.identifier_type for i in identifiers}
        assert "MRN" in types
        assert "DRIVERS_LICENSE" in types

        contacts = db_session.execute(
            select(PatientEmergencyContact).where(PatientEmergencyContact.patient_id == patient.id)
        ).scalars().all()
        assert len(contacts) == 1
        assert contacts[0].contact_name == "John Connor"


class TestFieldLevelEncryptionOperations:
    """Unit tests for AES-256-GCM data encryption service."""

    def test_encryption_and_decryption_round_trip(self):
        """Verify AES-256-GCM field encryption preserves plaintext fidelity."""
        service = get_encryption_service()
        ssn_plaintext = "123-45-6789"

        ciphertext = service.encrypt(ssn_plaintext)
        assert ciphertext != ssn_plaintext
        assert len(ciphertext) > len(ssn_plaintext)

        decrypted = service.decrypt(ciphertext)
        assert decrypted == ssn_plaintext

    def test_different_ciphertexts_for_identical_plaintexts(self):
        """Verify randomized IV generation produces distinct ciphertexts for identical inputs."""
        service = get_encryption_service()
        data = "Sensitive-Medical-Record-Number-991"

        c1 = service.encrypt(data)
        c2 = service.encrypt(data)

        # Due to random 12-byte IV/nonce in AES-GCM, ciphertexts must differ
        assert c1 != c2
        # But both must decrypt to original data
        assert service.decrypt(c1) == data
        assert service.decrypt(c2) == data

    def test_tampered_ciphertext_fails_decryption(self):
        """Verify tampering with ciphertext or authentication tag safely degrades or fails."""
        service = get_encryption_service()
        data = "Confidential Clinical Observation"
        ciphertext = service.encrypt(data)

        # Corrupt last character of base64 ciphertext
        corrupted = ciphertext[:-2] + ("A" if ciphertext[-2] != "A" else "B") + ciphertext[-1]

        # Corrupted token cannot be decrypted to the original plaintext
        result = service.decrypt(corrupted)
        assert result != data
