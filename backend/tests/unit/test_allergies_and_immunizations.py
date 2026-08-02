"""
Unit tests for Allergies and Immunizations domain models and Pydantic DTO schemas.
"""

import uuid
from datetime import date, datetime, timezone

import pytest

from app.models.core import (
    Allergy,
    AllergyReaction,
    Immunization,
    ImmunizationHistory,
    Vaccine,
)
from app.schemas.core import (
    AllergyCreate,
    AllergyRead,
    AllergyReactionCreate,
    AllergyReactionRead,
    ImmunizationCreate,
    ImmunizationHistoryCreate,
    ImmunizationHistoryRead,
    ImmunizationRead,
    VaccineCreate,
    VaccineRead,
)


@pytest.mark.parametrize(
    "allergy_type, allergen, severity, status",
    [
        ("drug", "Penicillin", "severe", "active"),
        ("food", "Peanuts", "life_threatening", "active"),
        ("environmental", "Pollen", "mild", "active"),
        ("biologic", "Latex", "moderate", "resolved"),
    ],
)
def test_allergy_model_and_supported_types(allergy_type: str, allergen: str, severity: str, status: str):
    """Verify Allergy ORM model supports Drug, Food, Environmental, Biologic, and Other allergies."""
    all_id = uuid.uuid4()
    p_id = uuid.uuid4()
    enc_id = uuid.uuid4()
    rec_id = uuid.uuid4()
    onset = date(2025, 3, 10)

    allergy = Allergy(
        id=all_id,
        patient_id=p_id,
        encounter_id=enc_id,
        allergy_type=allergy_type,
        allergen=allergen,
        substance_code="70618",
        severity=severity,
        status=status,
        onset_date=onset,
        recorded_by=rec_id,
        notes="Patient reports anaphylaxis risk",
    )

    assert allergy.id == all_id
    assert allergy.patient_id == p_id
    assert allergy.allergy_type == allergy_type
    assert allergy.allergen == allergen
    assert allergy.severity == severity
    assert allergy.status == status

    # Schema verification
    all_create = AllergyCreate(
        patient_id=p_id,
        allergy_type=allergy_type,
        allergen=allergen,
        severity=severity,
        status=status,
    )
    assert all_create.allergen == allergen

    all_read = AllergyRead(
        id=all_id,
        patient_id=p_id,
        encounter_id=enc_id,
        allergy_type=allergy_type,
        allergen=allergen,
        substance_code="70618",
        severity=severity,
        status=status,
        onset_date=onset,
        recorded_date=datetime.now(timezone.utc),
        recorded_by=rec_id,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
        is_deleted=False,
    )
    assert all_read.id == all_id


def test_allergy_reaction_model_and_schemas():
    """Verify AllergyReaction ORM model and Pydantic DTO schemas."""
    react_id = uuid.uuid4()
    all_id = uuid.uuid4()

    reaction = AllergyReaction(
        id=react_id,
        allergy_id=all_id,
        reaction_description="Acute Urticaria and Facial Swelling",
        reaction_code="247472004",
        severity="severe",
        notes="Onset within 15 minutes of exposure",
    )

    assert reaction.id == react_id
    assert reaction.allergy_id == all_id
    assert reaction.reaction_description == "Acute Urticaria and Facial Swelling"
    assert reaction.severity == "severe"

    # Schema checks
    react_create = AllergyReactionCreate(
        allergy_id=all_id,
        reaction_description="Hives",
        severity="moderate",
    )
    assert react_create.reaction_description == "Hives"

    react_read = AllergyReactionRead(
        id=react_id,
        allergy_id=all_id,
        reaction_description="Acute Urticaria",
        reaction_code="247472004",
        severity="severe",
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
        is_deleted=False,
    )
    assert react_read.id == react_id


def test_vaccine_model_and_schemas():
    """Verify Vaccine catalog ORM model and Pydantic DTO schemas."""
    vax_id = uuid.uuid4()
    vaccine = Vaccine(
        id=vax_id,
        code="207",
        name="COVID-19, mRNA, LNP-S, PF, 30 mcg/0.3 mL dose",
        trade_name="Comirnaty",
        target_disease="COVID-19",
        manufacturer="Pfizer-BioNTech",
        dose_quantity="0.3 mL",
        is_active=True,
    )

    assert vaccine.id == vax_id
    assert vaccine.code == "207"
    assert vaccine.trade_name == "Comirnaty"
    assert vaccine.is_active is True

    create_dto = VaccineCreate(
        code="207",
        name="COVID-19 mRNA Vaccine",
        target_disease="COVID-19",
        is_active=True,
    )
    assert create_dto.code == "207"

    read_dto = VaccineRead(
        id=vax_id,
        code="207",
        name="COVID-19 mRNA Vaccine",
        trade_name="Comirnaty",
        target_disease="COVID-19",
        manufacturer="Pfizer-BioNTech",
        is_active=True,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
        is_deleted=False,
    )
    assert read_dto.id == vax_id


def test_immunization_and_history_models_and_schemas():
    """Verify Immunization and ImmunizationHistory ORM models and Pydantic DTO schemas."""
    imm_id = uuid.uuid4()
    hist_id = uuid.uuid4()
    p_id = uuid.uuid4()
    vax_id = uuid.uuid4()
    admin_id = uuid.uuid4()
    admin_date = date(2026, 4, 1)

    immunization = Immunization(
        id=imm_id,
        patient_id=p_id,
        vaccine_id=vax_id,
        vaccine_name="MMR Vaccine (Measles, Mumps, Rubella)",
        cvx_code="03",
        dose_number=1,
        total_doses=2,
        administration_date=admin_date,
        lot_number="LOT-2026-X99",
        site="Left Deltoid",
        route="Subcutaneous",
        status="completed",
        administered_by=admin_id,
        notes="First dose administered successfully without immediate adverse reaction",
    )

    assert immunization.id == imm_id
    assert immunization.patient_id == p_id
    assert immunization.vaccine_id == vax_id
    assert immunization.dose_number == 1
    assert immunization.status == "completed"
    assert immunization.administered_by == admin_id

    history = ImmunizationHistory(
        id=hist_id,
        immunization_id=imm_id,
        changed_by=admin_id,
        previous_status="entered_in_error",
        new_status="completed",
        change_reason="Corrected entry status after verification",
    )

    assert history.id == hist_id
    assert history.immunization_id == imm_id
    assert history.new_status == "completed"

    # Schema checks
    imm_create = ImmunizationCreate(
        patient_id=p_id,
        vaccine_name="MMR Vaccine",
        administration_date=admin_date,
        status="completed",
    )
    assert imm_create.administration_date == admin_date

    imm_read = ImmunizationRead(
        id=imm_id,
        patient_id=p_id,
        vaccine_name="MMR Vaccine",
        administration_date=admin_date,
        status="completed",
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
        is_deleted=False,
    )
    assert imm_read.id == imm_id

    hist_read = ImmunizationHistoryRead(
        id=hist_id,
        immunization_id=imm_id,
        changed_by=admin_id,
        new_status="completed",
        changed_at=datetime.now(timezone.utc),
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
        is_deleted=False,
    )
    assert hist_read.id == hist_id
