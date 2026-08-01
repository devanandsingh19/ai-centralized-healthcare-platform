"""
Unit tests for Duplicate Resolution (Duplicate Detection, Merge Suggestions, Conflict Detection, Merge Approval, Undo Merge, and Traceability).
"""

import uuid
from datetime import date

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.ext.compiler import compiles
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import sessionmaker

import app.models.core  # noqa: F401
import app.models.integration  # noqa: F401
import app.models.security  # noqa: F401
from app.database import Base
from app.models.core import MasterPatientIndex, Patient, PatientIdentifier, PatientMergeHistory
from app.schemas.core.patient_matching import (
    DuplicateDetectionRequest,
    PatientMergeRequest,
    PatientUnmergeRequest,
)
from app.services.mpi.patient_matching_service import (
    PatientMatchingService,
    detect_patient_conflicts,
)


@compiles(JSONB, "sqlite")
def _compile_jsonb_sqlite(type_, compiler, **kw):
    """Render PostgreSQL JSONB columns as JSON text in SQLite test engines."""
    return "JSON"


@pytest.fixture
def db():
    """Create an in-memory SQLite database session for Patient and MPI models."""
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
        PatientMergeHistory.__table__,
    ]
    Base.metadata.create_all(engine, tables=tables)

    SessionLocal = sessionmaker(bind=engine)
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


def test_detect_patient_conflicts():
    """Verify detection of demographic field mismatches between target and source profiles."""
    p_target = Patient(
        id=uuid.uuid4(),
        hospital_id=uuid.uuid4(),
        first_name="John",
        last_name="Doe",
        date_of_birth=date(1985, 5, 20),
        gender="male",
        phone="555-0100",
        email="john.doe@example.com",
        national_id="SSN-12345",
        blood_group="A+",
    )

    p_source = Patient(
        id=uuid.uuid4(),
        hospital_id=uuid.uuid4(),
        first_name="Johnathan",
        last_name="Doe",
        date_of_birth=date(1985, 5, 20),
        gender="male",
        phone="555-9999",  # Conflict
        email="john.doe@example.com",
        national_id="SSN-12345",
        blood_group="O+",   # Conflict
    )

    conflicts = detect_patient_conflicts(p_target, p_source)
    conflict_fields = {c.field_name for c in conflicts}

    assert "first_name" in conflict_fields
    assert "phone" in conflict_fields
    assert "blood_group" in conflict_fields
    assert "last_name" not in conflict_fields
    assert "date_of_birth" not in conflict_fields


def test_duplicate_detection_and_suggestions(db):
    """Verify scanning for duplicate patient records and generating merge suggestions with conflict reports."""
    hospital_id = uuid.uuid4()

    p1 = Patient(
        id=uuid.uuid4(),
        hospital_id=hospital_id,
        first_name="Alice",
        last_name="Smith",
        date_of_birth=date(1990, 1, 15),
        phone="555-1111",
        email="alice.smith@example.com",
        national_id="999-00-1111",
    )

    p2 = Patient(
        id=uuid.uuid4(),
        hospital_id=hospital_id,
        first_name="Alice",
        last_name="Smyth",  # Fuzzy match
        date_of_birth=date(1990, 1, 15),
        phone="555-2222",  # Conflict
        email="alice.smith@example.com",
        national_id="999-00-1111",  # SSN match
    )

    p3 = Patient(
        id=uuid.uuid4(),
        hospital_id=hospital_id,
        first_name="Bob",
        last_name="Jones",
        date_of_birth=date(1975, 8, 10),
        phone="555-3333",
        email="bob.jones@example.com",
        national_id="888-00-2222",
    )

    db.add_all([p1, p2, p3])
    db.commit()

    service = PatientMatchingService(db)
    result = service.detect_duplicates(min_confidence=0.50)

    assert result.total_duplicates_detected >= 1
    top_suggestion = result.suggestions[0]
    assert top_suggestion.confidence_score >= 0.70
    assert len(top_suggestion.conflicts) >= 1
    conflict_names = [c.field_name for c in top_suggestion.conflicts]
    assert "phone" in conflict_names or "last_name" in conflict_names


def test_merge_approval_and_traceability(db):
    """Verify executing human-approved patient merge preserves records and records audit history."""
    hospital_id = uuid.uuid4()

    p_target = Patient(
        id=uuid.uuid4(),
        hospital_id=hospital_id,
        first_name="Charlie",
        last_name="Brown",
        date_of_birth=date(1992, 4, 12),
        phone="555-4444",
    )

    p_source = Patient(
        id=uuid.uuid4(),
        hospital_id=hospital_id,
        first_name="Charlie",
        last_name="Brown",
        date_of_birth=date(1992, 4, 12),
        phone="555-5555",
    )

    db.add_all([p_target, p_source])
    db.commit()

    service = PatientMatchingService(db)
    merge_req = PatientMergeRequest(
        target_patient_id=p_target.id,
        source_patient_id=p_source.id,
        merge_reason="Confirmed duplicate profile during intake",
        confidence_score=0.95,
    )

    merge_history = service.execute_patient_merge(merge_req)

    assert merge_history.id is not None
    assert merge_history.status == "merged"
    assert merge_history.target_patient_id == p_target.id
    assert merge_history.source_patient_id == p_source.id

    # Verify source patient is NOT deleted and is re-linked to target MPI
    db.refresh(p_target)
    db.refresh(p_source)

    assert p_target.is_deleted is False
    assert p_source.is_deleted is False
    assert p_source.mpi_id == p_target.mpi_id
    assert p_target.mpi_id is not None

    # Snapshot data must be preserved in merge history
    assert merge_history.snapshot_data is not None
    assert merge_history.snapshot_data["first_name"] == "Charlie"
    assert merge_history.snapshot_data["phone"] == "555-5555"


def test_undo_patient_merge(db):
    """Verify undoing a previous patient merge restores source patient MPI status and updates audit log."""
    hospital_id = uuid.uuid4()

    p_target = Patient(
        id=uuid.uuid4(),
        hospital_id=hospital_id,
        first_name="David",
        last_name="Miller",
        date_of_birth=date(1980, 11, 30),
    )

    p_source = Patient(
        id=uuid.uuid4(),
        hospital_id=hospital_id,
        first_name="David",
        last_name="Miller",
        date_of_birth=date(1980, 11, 30),
    )

    db.add_all([p_target, p_source])
    db.commit()

    service = PatientMatchingService(db)

    # 1. Execute Merge
    merge_req = PatientMergeRequest(
        target_patient_id=p_target.id,
        source_patient_id=p_source.id,
        merge_reason="Initial merge request",
    )
    merge_history = service.execute_patient_merge(merge_req)
    original_target_mpi_id = p_target.mpi_id

    # 2. Undo Merge
    unmerge_req = PatientUnmergeRequest(
        merge_history_id=merge_history.id,
        unmerge_reason="Incorrect patient merged by operator error",
    )
    unmerge_res = service.undo_patient_merge(unmerge_req)

    assert unmerge_res.status == "unmerged"
    assert unmerge_res.merge_history_id == merge_history.id

    db.refresh(p_target)
    db.refresh(p_source)
    db.refresh(merge_history)

    assert merge_history.status == "unmerged"
    assert p_source.mpi_id is not None
    assert p_source.mpi_id != original_target_mpi_id
    assert p_target.mpi_id == original_target_mpi_id


def test_undo_merge_validation_errors(db):
    """Verify error handling when attempting to unmerge invalid or non-merged history records."""
    service = PatientMatchingService(db)

    invalid_req = PatientUnmergeRequest(
        merge_history_id=uuid.uuid4(),
        unmerge_reason="Testing non-existent ID",
    )

    with pytest.raises(ValueError, match="not found"):
        service.undo_patient_merge(invalid_req)
