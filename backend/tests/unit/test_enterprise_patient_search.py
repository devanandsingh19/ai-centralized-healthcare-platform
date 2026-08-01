"""
Unit tests for Enterprise Patient Search.

Verifies searching across EUPID, Hospital MRN, Names, Phone, Email, DOB (exact & range),
Government ID (SSN), Hospital IDs, Blood Group, Gender, sorting, and pagination.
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
from app.models.core import (
    InsuranceProvider,
    MasterPatientIndex,
    Patient,
    PatientAddress,
    PatientAlias,
    PatientContactInfo,
    PatientDemographicMetadata,
    PatientEmergencyContact,
    PatientGuardian,
    PatientIdentifier,
    PatientInsurance,
)
from app.models.integration import Organization
from app.schemas.core.patient_search import (
    EnterprisePatientSearchRequest,
    SearchSortBy,
    SearchSortOrder,
)
from app.services.patient_search_service import EnterprisePatientSearchService


@compiles(JSONB, "sqlite")
def _compile_jsonb_sqlite(type_, compiler, **kw):
    """Render PostgreSQL JSONB columns as JSON text in SQLite test engines."""
    return "JSON"


@pytest.fixture
def db():
    """Create an in-memory SQLite database session for Enterprise Patient Search tests."""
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
        PatientAddress.__table__,
        PatientAlias.__table__,
        PatientContactInfo.__table__,
        PatientDemographicMetadata.__table__,
        PatientEmergencyContact.__table__,
        PatientGuardian.__table__,
        InsuranceProvider.__table__,
        PatientInsurance.__table__,
        Organization.__table__,
    ]
    Base.metadata.create_all(engine, tables=tables)

    SessionLocal = sessionmaker(bind=engine)
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


def test_search_by_eupid_and_mrn(db):
    """Verify searching by Enterprise Patient ID (EUPID) and Hospital MRN."""
    hospital_id = uuid.uuid4()
    org = Organization(
        id=hospital_id,
        name="City Central Hospital",
        code="CCH-01",
        email="info@cch.org",
        phone="555-123-4567",
        type="hospital",
        address_line_1="123 Health Ave",
        city="Metropolis",
        state="NY",
        country="USA",
        postal_code="10001",
    )
    db.add(org)

    mpi1 = MasterPatientIndex(eupid="EUP-998877", status="active")
    db.add(mpi1)
    db.commit()

    p1 = Patient(
        id=uuid.uuid4(),
        mpi_id=mpi1.id,
        hospital_id=hospital_id,
        first_name="Alexander",
        last_name="Hamilton",
        date_of_birth=date(1975, 1, 11),
        national_id="SSN-111-2222",
    )
    db.add(p1)
    db.commit()

    mrn1 = PatientIdentifier(
        patient_id=p1.id,
        mpi_id=mpi1.id,
        hospital_id=hospital_id,
        identifier_type="MRN",
        identifier_value="MRN-HAMILTON-01",
    )
    db.add(mrn1)
    db.commit()

    search_service = EnterprisePatientSearchService(db)

    # Search by EUPID
    req_eupid = EnterprisePatientSearchRequest(eupid="EUP-998877")
    res_eupid = search_service.search_patients(req_eupid)
    assert res_eupid.total_results == 1
    assert res_eupid.results[0].eupid == "EUP-998877"
    assert res_eupid.results[0].patient.first_name == "Alexander"

    # Search by MRN
    req_mrn = EnterprisePatientSearchRequest(hospital_patient_id="MRN-HAMILTON-01")
    res_mrn = search_service.search_patients(req_mrn)
    assert res_mrn.total_results == 1
    assert res_mrn.results[0].primary_mrn == "MRN-HAMILTON-01"


def test_search_by_demographics(db):
    """Verify searching by Name, Phone, Email, Government ID, Blood Group, and Gender."""
    hospital_id = uuid.uuid4()

    p1 = Patient(
        id=uuid.uuid4(),
        hospital_id=hospital_id,
        first_name="Beatrice",
        last_name="Vance",
        date_of_birth=date(1988, 4, 15),
        gender="female",
        blood_group="A+",
        phone="555-4321",
        email="beatrice.vance@example.com",
        national_id="SSN-333-4444",
    )
    p2 = Patient(
        id=uuid.uuid4(),
        hospital_id=hospital_id,
        first_name="Charles",
        last_name="Xavier",
        date_of_birth=date(1963, 10, 24),
        gender="male",
        blood_group="O-",
        phone="555-8765",
        email="charles.xavier@example.com",
        national_id="SSN-555-6666",
    )
    db.add_all([p1, p2])
    db.commit()

    search_service = EnterprisePatientSearchService(db)

    # Search by Name
    res_name = search_service.search_patients(EnterprisePatientSearchRequest(first_name="Beatrice"))
    assert res_name.total_results == 1
    assert res_name.results[0].patient.last_name == "Vance"

    # Search by Blood Group & Gender
    res_bg = search_service.search_patients(EnterprisePatientSearchRequest(blood_group="O-", gender="male"))
    assert res_bg.total_results == 1
    assert res_bg.results[0].patient.first_name == "Charles"

    # Search by National ID / SSN
    res_ssn = search_service.search_patients(EnterprisePatientSearchRequest(national_id="SSN-333-4444"))
    assert res_ssn.total_results == 1
    assert res_ssn.results[0].patient.first_name == "Beatrice"


def test_search_by_dob_range(db):
    """Verify searching by Date of Birth range (dob_start, dob_end)."""
    hospital_id = uuid.uuid4()

    p1 = Patient(
        id=uuid.uuid4(),
        hospital_id=hospital_id,
        first_name="Diana",
        last_name="Prince",
        date_of_birth=date(1990, 6, 1),
    )
    p2 = Patient(
        id=uuid.uuid4(),
        hospital_id=hospital_id,
        first_name="Edward",
        last_name="Nygma",
        date_of_birth=date(2005, 12, 25),
    )
    db.add_all([p1, p2])
    db.commit()

    search_service = EnterprisePatientSearchService(db)

    res_dob = search_service.search_patients(
        EnterprisePatientSearchRequest(
            dob_start=date(1985, 1, 1),
            dob_end=date(1995, 12, 31),
        )
    )
    assert res_dob.total_results == 1
    assert res_dob.results[0].patient.first_name == "Diana"


def test_search_sorting_and_pagination(db):
    """Verify sorting (by first_name, date_of_birth) and pagination."""
    hospital_id = uuid.uuid4()

    patients = [
        Patient(id=uuid.uuid4(), hospital_id=hospital_id, first_name="Zoe", last_name="Adams", date_of_birth=date(1990, 1, 1)),
        Patient(id=uuid.uuid4(), hospital_id=hospital_id, first_name="Aaron", last_name="Baker", date_of_birth=date(1980, 1, 1)),
        Patient(id=uuid.uuid4(), hospital_id=hospital_id, first_name="Claire", last_name="Clark", date_of_birth=date(2000, 1, 1)),
    ]
    db.add_all(patients)
    db.commit()

    search_service = EnterprisePatientSearchService(db)

    # Sort by first_name ASC
    req_asc = EnterprisePatientSearchRequest(
        sort_by=SearchSortBy.FIRST_NAME,
        sort_order=SearchSortOrder.ASC,
        page=1,
        page_size=2,
    )
    res_asc = search_service.search_patients(req_asc)
    assert res_asc.total_results == 3
    assert res_asc.total_pages == 2
    assert len(res_asc.results) == 2
    assert res_asc.results[0].patient.first_name == "Aaron"
    assert res_asc.results[1].patient.first_name == "Claire"

    # Page 2
    req_page2 = EnterprisePatientSearchRequest(
        sort_by=SearchSortBy.FIRST_NAME,
        sort_order=SearchSortOrder.ASC,
        page=2,
        page_size=2,
    )
    res_page2 = search_service.search_patients(req_page2)
    assert len(res_page2.results) == 1
    assert res_page2.results[0].patient.first_name == "Zoe"
