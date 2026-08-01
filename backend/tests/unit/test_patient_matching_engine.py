"""
Unit tests for Patient Matching Engine, rule configurations, scoring algorithms, non-auto-merge assertions, and human-approved patient record merge operations.
"""

import uuid
from datetime import date, datetime, timezone

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.ext.compiler import compiles
from sqlalchemy.orm import sessionmaker

import app.models  # noqa: F401
from app.database import Base
from app.models.core import MasterPatientIndex, Patient, PatientIdentifier, PatientMergeHistory
from app.schemas.core.patient_matching import (
    CandidateMatch,
    DemographicQuery,
    MatchClassification,
    MatchingRuleConfig,
    PatientMatchRequest,
    PatientMergeRequest,
)
from app.services.mpi.patient_matching_service import (
    PatientMatchingEngine,
    PatientMatchingService,
    _normalize_digits,
    _normalize_string,
    _soundex,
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


def test_normalizers_and_soundex():
    """Verify string, digit, and Soundex phonetic normalization functions."""
    assert _normalize_string("  John   ") == "john"
    assert _normalize_digits(" (555) 019-2834 ") == "5550192834"

    # Soundex phonetic equivalence
    assert _soundex("Robert") == _soundex("Rupert")
    assert _soundex("Smith") == _soundex("Smyth")
    assert _soundex("Jon") != _soundex("Alexander")


def test_matching_engine_name_comparison():
    """Verify name comparison algorithm (exact, fuzzy, and phonetic)."""
    engine = PatientMatchingEngine()

    query = DemographicQuery(first_name="Robert", last_name="Smith")
    cand_exact = Patient(
        id=uuid.uuid4(),
        hospital_id=uuid.uuid4(),
        first_name="Robert",
        last_name="Smith",
        date_of_birth=date(1990, 1, 1),
    )

    score_exact = engine.compare_names(query, cand_exact)
    assert score_exact == 1.0

    # Phonetic/Fuzzy match (Rupert Smyth vs Robert Smith)
    cand_fuzzy = Patient(
        id=uuid.uuid4(),
        hospital_id=uuid.uuid4(),
        first_name="Rupert",
        last_name="Smyth",
        date_of_birth=date(1990, 1, 1),
    )
    score_fuzzy = engine.compare_names(query, cand_fuzzy)
    assert score_fuzzy >= 0.80

    # Completely different name
    cand_different = Patient(
        id=uuid.uuid4(),
        hospital_id=uuid.uuid4(),
        first_name="Elizabeth",
        last_name="Taylor",
        date_of_birth=date(1990, 1, 1),
    )
    score_diff = engine.compare_names(query, cand_different)
    assert score_diff < 0.30


def test_matching_engine_dob_comparison():
    """Verify Date of Birth comparison (exact, transposed day, swapped month/day)."""
    engine = PatientMatchingEngine()

    dob1 = date(1985, 5, 12)
    assert engine.compare_dob(dob1, date(1985, 5, 12)) == 1.0
    assert engine.compare_dob(dob1, date(1985, 5, 14)) == 0.85  # Near date
    assert engine.compare_dob(dob1, date(1985, 12, 5)) == 0.80  # Swapped month/day
    assert engine.compare_dob(dob1, date(1985, 9, 20)) == 0.40  # Same birth year
    assert engine.compare_dob(dob1, date(1999, 1, 1)) == 0.0


def test_matching_engine_government_id_and_hospital_id():
    """Verify SSN / Government ID and Hospital MRN identifier matching."""
    engine = PatientMatchingEngine()

    query = DemographicQuery(
        national_id="999-12-3456",
        hospital_patient_id="MRN-7890",
    )

    ident = PatientIdentifier(
        id=uuid.uuid4(),
        patient_id=uuid.uuid4(),
        mpi_id=uuid.uuid4(),
        hospital_id=uuid.uuid4(),
        identifier_type="MRN",
        identifier_value="MRN-7890",
    )

    cand = Patient(
        id=uuid.uuid4(),
        hospital_id=uuid.uuid4(),
        first_name="Jane",
        last_name="Doe",
        date_of_birth=date(1992, 4, 15),
        national_id="999123456",
        identifiers=[ident],
    )

    gov_score = engine.compare_government_ids(query.national_id, cand)
    assert gov_score == 1.0

    mrn_score = engine.compare_hospital_patient_ids(query.hospital_id, query.hospital_patient_id, cand)
    assert mrn_score == 0.90


def test_matching_engine_classification_exact_and_possible():
    """Verify match classification outcome calculation (EXACT_MATCH, POSSIBLE_MATCH, NO_MATCH)."""
    engine = PatientMatchingEngine()

    # Exact Match Scenario
    query = DemographicQuery(
        first_name="Alice",
        last_name="Johnson",
        date_of_birth=date(1975, 10, 20),
        phone="555-123-4567",
        email="alice.j@example.com",
        national_id="123-45-6789",
    )

    cand_exact = Patient(
        id=uuid.uuid4(),
        hospital_id=uuid.uuid4(),
        first_name="Alice",
        last_name="Johnson",
        date_of_birth=date(1975, 10, 20),
        phone="5551234567",
        email="alice.j@example.com",
        national_id="123456789",
    )

    result_exact = engine.evaluate_match(query, cand_exact)
    assert result_exact.classification == MatchClassification.EXACT_MATCH
    assert result_exact.confidence_score >= 0.85

    # Possible Match Scenario (slight typo in name & phone)
    cand_possible = Patient(
        id=uuid.uuid4(),
        hospital_id=uuid.uuid4(),
        first_name="Alyce",
        last_name="Johnsen",
        date_of_birth=date(1975, 10, 20),
        phone="555-123-9999",
        email="alice.other@example.com",
    )

    query_partial = DemographicQuery(
        first_name="Alice",
        last_name="Johnson",
        date_of_birth=date(1975, 10, 20),
    )

    result_possible = engine.evaluate_match(query_partial, cand_possible)
    assert result_possible.classification in (MatchClassification.EXACT_MATCH, MatchClassification.POSSIBLE_MATCH)
    assert result_possible.confidence_score >= 0.50


def test_configurable_matching_rule_weights():
    """Verify custom matching rule weight configurations."""
    custom_config = MatchingRuleConfig(
        weight_name=0.80,
        weight_dob=0.20,
        exact_match_threshold=0.90,
    )
    engine = PatientMatchingEngine(custom_config)

    query = DemographicQuery(
        first_name="Michael",
        last_name="Brown",
        date_of_birth=date(1980, 2, 14),
    )

    cand = Patient(
        id=uuid.uuid4(),
        hospital_id=uuid.uuid4(),
        first_name="Michael",
        last_name="Brown",
        date_of_birth=date(1980, 2, 14),
    )

    match_res = engine.evaluate_match(query, cand)
    assert match_res.confidence_score == 1.0
    assert match_res.classification == MatchClassification.EXACT_MATCH


def test_service_find_matches_does_not_auto_merge(db):
    """
    CRITICAL: Verify that calling find_matches returns candidate evaluation results
    WITHOUT mutating patient records or performing automatic merges.
    """
    h_id = uuid.uuid4()
    p1 = Patient(
        id=uuid.uuid4(),
        hospital_id=h_id,
        first_name="David",
        last_name="Miller",
        date_of_birth=date(1991, 6, 30),
        email="david.m@example.com",
        phone="555-888-1111",
        national_id="111-22-3333",
    )
    p2 = Patient(
        id=uuid.uuid4(),
        hospital_id=h_id,
        first_name="David",
        last_name="Miller",
        date_of_birth=date(1991, 6, 30),
        email="david.m@example.com",
        phone="555-888-1111",
        national_id="111-22-3333",
    )
    db.add_all([p1, p2])
    db.commit()

    service = PatientMatchingService(db)

    query = DemographicQuery(
        first_name="David",
        last_name="Miller",
        date_of_birth=date(1991, 6, 30),
        email="david.m@example.com",
        phone="555-888-1111",
        national_id="111-22-3333",
    )

    response = service.find_matches(query)

    assert len(response.matches) >= 2
    # Verify both records are classified as EXACT_MATCH candidate options
    for m in response.matches:
        assert m.classification == MatchClassification.EXACT_MATCH

    # Verify database state was NOT mutated and records were NOT auto-merged
    db.refresh(p1)
    db.refresh(p2)
    assert p1.mpi_id is None or p1.mpi_id != p2.mpi_id
    assert p1.is_deleted is False
    assert p2.is_deleted is False


def test_human_approved_patient_merge_workflow(db):
    """
    Verify manual patient merge execution with human operator approval parameters.
    """
    h_id = uuid.uuid4()

    # Target patient (canonical profile)
    target_p = Patient(
        id=uuid.uuid4(),
        hospital_id=h_id,
        first_name="Christopher",
        last_name="Nolan",
        date_of_birth=date(1970, 7, 30),
        email="cnolan@example.com",
    )

    # Source patient (duplicate profile)
    source_p = Patient(
        id=uuid.uuid4(),
        hospital_id=h_id,
        first_name="Chris",
        last_name="Nolan",
        date_of_birth=date(1970, 7, 30),
        email="chris.n@example.com",
    )

    db.add_all([target_p, source_p])
    db.commit()

    service = PatientMatchingService(db)

    merge_req = PatientMergeRequest(
        target_patient_id=target_p.id,
        source_patient_id=source_p.id,
        merge_reason="Duplicate patient profile ingested from Hospital System B confirmed by HIM operator.",
        confidence_score=0.95,
    )

    merge_history = service.execute_patient_merge(merge_req)

    assert merge_history.id is not None
    assert merge_history.target_patient_id == target_p.id
    assert merge_history.source_patient_id == source_p.id
    assert merge_history.status == "merged"

    db.refresh(target_p)
    db.refresh(source_p)

    # Both patients now share the same canonical target MPI ID
    assert target_p.mpi_id is not None
    assert source_p.mpi_id == target_p.mpi_id

    # Verify audit snapshot saved source patient's demographics
    assert merge_history.snapshot_data["first_name"] == "Chris"
    assert merge_history.snapshot_data["last_name"] == "Nolan"
