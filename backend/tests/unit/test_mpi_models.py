"""
Unit tests for Sprint 4 Master Patient Index (MPI) domain models and Pydantic DTO schemas.
"""

import uuid
from datetime import date, datetime, timezone

import pytest

from app.models.core import (
    MasterPatientIndex,
    Patient,
    PatientAlias,
    PatientIdentifier,
    PatientMergeHistory,
)
from app.schemas.core import (
    MasterPatientIndexCreate,
    MasterPatientIndexRead,
    PatientAliasCreate,
    PatientAliasRead,
    PatientCreate,
    PatientIdentifierCreate,
    PatientIdentifierRead,
    PatientMergeHistoryCreate,
    PatientMergeHistoryRead,
    PatientRead,
)


def test_master_patient_index_model_instantiation():
    """Verify MasterPatientIndex ORM model initialization and defaults."""
    mpi_id = uuid.uuid4()
    mpi = MasterPatientIndex(
        id=mpi_id,
        eupid="EUPID-2026-99001",
        status="active",
        confidence_score=1.0,
    )
    assert mpi.id == mpi_id
    assert mpi.eupid == "EUPID-2026-99001"
    assert mpi.status == "active"
    assert mpi.confidence_score == 1.0


def test_patient_model_instantiation():
    """Verify Patient ORM model initialization and relationships."""
    patient_id = uuid.uuid4()
    hospital_id = uuid.uuid4()
    mpi_id = uuid.uuid4()
    dob = date(1985, 6, 15)

    patient = Patient(
        id=patient_id,
        hospital_id=hospital_id,
        mpi_id=mpi_id,
        first_name="Jane",
        last_name="Doe",
        date_of_birth=dob,
        gender="female",
        email="jane.doe@example.com",
        phone="555-0199",
    )

    assert patient.id == patient_id
    assert patient.hospital_id == hospital_id
    assert patient.mpi_id == mpi_id
    assert patient.first_name == "Jane"
    assert patient.last_name == "Doe"
    assert patient.date_of_birth == dob
    assert patient.gender == "female"


def test_multi_hospital_patient_identifiers_mapping():
    """
    Verify multi-hospital patient identifier mappings.

    Hospital A -> PAT12345
    Hospital B -> MRN98765
    Hospital C -> ABC456
    All map to a single Enterprise Patient ID (MPI).
    """
    mpi_id = uuid.uuid4()
    patient_id = uuid.uuid4()
    hosp_a_id = uuid.uuid4()
    hosp_b_id = uuid.uuid4()
    hosp_c_id = uuid.uuid4()

    id_a = PatientIdentifier(
        id=uuid.uuid4(),
        patient_id=patient_id,
        mpi_id=mpi_id,
        hospital_id=hosp_a_id,
        identifier_type="MRN",
        identifier_value="PAT12345",
        is_primary=True,
    )

    id_b = PatientIdentifier(
        id=uuid.uuid4(),
        patient_id=patient_id,
        mpi_id=mpi_id,
        hospital_id=hosp_b_id,
        identifier_type="MRN",
        identifier_value="MRN98765",
        is_primary=False,
    )

    id_c = PatientIdentifier(
        id=uuid.uuid4(),
        patient_id=patient_id,
        mpi_id=mpi_id,
        hospital_id=hosp_c_id,
        identifier_type="MRN",
        identifier_value="ABC456",
        is_primary=False,
    )

    assert id_a.mpi_id == mpi_id
    assert id_b.mpi_id == mpi_id
    assert id_c.mpi_id == mpi_id

    assert id_a.identifier_value == "PAT12345"
    assert id_b.identifier_value == "MRN98765"
    assert id_c.identifier_value == "ABC456"


def test_patient_alias_and_merge_history_models():
    """Verify PatientAlias and PatientMergeHistory model instantiations."""
    patient_id = uuid.uuid4()
    mpi_id = uuid.uuid4()

    alias = PatientAlias(
        id=uuid.uuid4(),
        patient_id=patient_id,
        mpi_id=mpi_id,
        alias_first_name="Janet",
        alias_last_name="Doe",
        alias_type="maiden_name",
    )
    assert alias.alias_first_name == "Janet"
    assert alias.alias_type == "maiden_name"

    target_mpi = uuid.uuid4()
    source_mpi = uuid.uuid4()

    merge_history = PatientMergeHistory(
        id=uuid.uuid4(),
        target_mpi_id=target_mpi,
        source_mpi_id=source_mpi,
        target_patient_id=patient_id,
        source_patient_id=uuid.uuid4(),
        merge_reason="Duplicate registration resolved by MPI match algorithm",
        confidence_score=0.98,
        status="merged",
    )

    assert merge_history.target_mpi_id == target_mpi
    assert merge_history.confidence_score == 0.98
    assert merge_history.status == "merged"


def test_mpi_and_patient_pydantic_schemas():
    """Verify MasterPatientIndex and Patient Pydantic DTO schema serialization and validation."""
    h_id = uuid.uuid4()
    dob = date(1990, 1, 1)

    patient_in = PatientCreate(
        hospital_id=h_id,
        first_name="John",
        last_name="Smith",
        date_of_birth=dob,
        gender="male",
        email="john.smith@example.com",
    )
    assert patient_in.first_name == "John"
    assert patient_in.email == "john.smith@example.com"

    mpi_in = MasterPatientIndexCreate(
        eupid="EUPID-2026-00100",
        status="active",
        confidence_score=1.0,
    )
    assert mpi_in.eupid == "EUPID-2026-00100"

    now = datetime.now(timezone.utc)
    p_id = uuid.uuid4()
    m_id = uuid.uuid4()

    patient_read = PatientRead(
        id=p_id,
        mpi_id=m_id,
        hospital_id=h_id,
        first_name="John",
        last_name="Smith",
        date_of_birth=dob,
        gender="male",
        email="john.smith@example.com",
        created_at=now,
        updated_at=now,
        is_deleted=False,
    )
    assert patient_read.id == p_id
    assert patient_read.mpi_id == m_id
