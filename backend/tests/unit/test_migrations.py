"""Unit tests for Alembic migration configuration and environment."""

import os

from alembic.config import Config
from alembic.script import ScriptDirectory

from app.database.base import Base


def test_alembic_config_script_location():
    """Verify alembic.ini points to app/migrations."""
    ini_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../alembic.ini"))
    assert os.path.exists(ini_path)

    config = Config(ini_path)
    script_loc = config.get_main_option("script_location")
    assert script_loc == "app/migrations"


def test_alembic_target_metadata():
    """Verify target_metadata in env.py references Base.metadata."""
    from app.migrations.env import target_metadata

    assert target_metadata is Base.metadata


def test_alembic_revisions_exist():
    """Verify revision scripts exist in Alembic history."""
    ini_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../alembic.ini"))
    config = Config(ini_path)
    migrations_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../app/migrations"))
    config.set_main_option("script_location", migrations_dir)
    script_dir = ScriptDirectory.from_config(config)

    revisions = [rev.revision for rev in script_dir.walk_revisions()]
    assert "0001_initial_schema" in revisions
    assert "0002_organization_identity" in revisions
    assert "0003_user_profile_preferences" in revisions
    assert "0004_account_management" in revisions
    assert "0005_audit_logging" in revisions
    assert "0006_integration_foundation" in revisions
    assert "0007_master_patient_index" in revisions
    assert "0008_patient_management" in revisions
    assert "0009_patient_support_information" in revisions
    assert "0010_enterprise_patient_search_indexes" in revisions
    assert "0011_encounter_visit_management" in revisions
    assert "0012_medical_records_clinical_documentation" in revisions
    assert "0013_diagnosis_management" in revisions
    assert "0014_allergies_and_immunizations" in revisions
    assert "0015_clinical_observations" in revisions
    assert "0016_appointment_management" in revisions
    assert "0017_laboratory_management" in revisions
    assert "0018_laboratory_results" in revisions
    assert "0019_medication_management" in revisions
    assert "0020_pharmacy_module" in revisions
    assert "0021_medical_document_management" in revisions
    assert "0022_medical_imaging_metadata" in revisions
    assert "0023_ocr_infrastructure" in revisions
    assert "0024_document_classification" in revisions
    assert "0025_medical_entity_extraction" in revisions
    assert "0026_structured_medical_extraction" in revisions
    assert "0027_ai_assisted_validation" in revisions
    assert "0028_document_processing_pipeline" in revisions
    assert "0029_sprint8_performance_indexes" in revisions

    head_rev = script_dir.get_current_head()
    assert head_rev in (
        "0024_document_classification",
        "0025_medical_entity_extraction",
        "0026_structured_medical_extraction",
        "0027_ai_assisted_validation",
        "0028_document_processing_pipeline",
        "0029_sprint8_performance_indexes",
    )
