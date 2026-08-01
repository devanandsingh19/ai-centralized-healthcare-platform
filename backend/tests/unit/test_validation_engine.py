"""
Unit tests for Validation Engine, Severity Levels, Rule Executors, Non-Rejection Policy, and Reports.
"""

import pytest

from app.services.integration.validation import (
    CrossFieldValidationRule,
    FieldValidationRule,
    SchemaValidationConfig,
    ValidationEngine,
    ValidationEngineConfig,
    ValidationSeverity,
    create_encounter_validation_engine,
    create_patient_validation_engine,
    create_vitals_validation_engine,
)


def test_field_validation_required_and_regex():
    """Verify FieldValidationRule required check and regex pattern matching."""
    rule_req = FieldValidationRule(field_name="patient_id", required=True, regex_pattern=r"^PAT-\d+$")
    config = ValidationEngineConfig(field_rules=[rule_req])
    engine = ValidationEngine(config)

    # Valid case
    rep_valid = engine.validate_record({"patient_id": "PAT-1001"})
    assert rep_valid.is_valid is True
    assert len(rep_valid.issues) == 0

    # Missing field case
    rep_missing = engine.validate_record({})
    assert rep_missing.is_valid is False
    assert len(rep_missing.issues) == 1
    assert rep_missing.issues[0].severity == ValidationSeverity.ERROR

    # Invalid regex case
    rep_regex = engine.validate_record({"patient_id": "INVALID-ID"})
    assert rep_regex.is_valid is False
    assert "PAT-\\d+" in rep_regex.issues[0].message or "PAT-" in rep_regex.issues[0].message


def test_field_validation_numeric_ranges_and_allowed_values():
    """Verify FieldValidationRule min/max numeric range and allowed enum list."""
    rule_age = FieldValidationRule(field_name="age", data_type="integer", min_value=0, max_value=120)
    rule_gender = FieldValidationRule(field_name="gender", allowed_values=["male", "female", "unknown"], severity=ValidationSeverity.WARNING)
    config = ValidationEngineConfig(field_rules=[rule_age, rule_gender])
    engine = ValidationEngine(config)

    # Valid
    rep1 = engine.validate_record({"age": 35, "gender": "male"})
    assert rep1.is_valid is True
    assert rep1.warnings_count == 0

    # Invalid age (exceeds max)
    rep2 = engine.validate_record({"age": 150, "gender": "female"})
    assert rep2.is_valid is False
    assert rep2.errors_count == 1

    # Warning gender (unmapped code)
    rep3 = engine.validate_record({"age": 25, "gender": "other_code"})
    assert rep3.is_valid is True  # Only WARNING, so is_valid remains True
    assert rep3.warnings_count == 1
    assert rep3.issues[0].severity == ValidationSeverity.WARNING


def test_cross_field_validation():
    """Verify CrossFieldValidationRule field comparison and conditional requirements."""
    cf_rule = CrossFieldValidationRule(
        rule_name="systolic_greater_than_diastolic",
        primary_field="systolic",
        secondary_field="diastolic",
        operator=">",
        severity=ValidationSeverity.ERROR,
    )
    config = ValidationEngineConfig(cross_field_rules=[cf_rule])
    engine = ValidationEngine(config)

    # Valid (120 > 80)
    rep1 = engine.validate_record({"systolic": 120, "diastolic": 80})
    assert rep1.is_valid is True

    # Invalid (80 is not > 120)
    rep2 = engine.validate_record({"systolic": 80, "diastolic": 120})
    assert rep2.is_valid is False
    assert rep2.errors_count == 1


def test_non_rejection_default_policy():
    """Verify records are NOT rejected automatically unless reject_on_error=True is set."""
    rule = FieldValidationRule(field_name="mrn", required=True, severity=ValidationSeverity.ERROR)

    # Default policy: reject_on_error = False
    engine_default = ValidationEngine(ValidationEngineConfig(field_rules=[rule], reject_on_error=False))
    rep_default = engine_default.validate_record({})
    assert rep_default.is_valid is False
    assert rep_default.is_rejected is False  # Preserved for audit, NOT rejected

    # Configured policy: reject_on_error = True
    engine_reject = ValidationEngine(ValidationEngineConfig(field_rules=[rule], reject_on_error=True))
    rep_reject = engine_reject.validate_record({})
    assert rep_reject.is_valid is False
    assert rep_reject.is_rejected is True  # Rejected when explicitly configured


def test_batch_validation_summary_report():
    """Verify BatchValidationReport calculates summary telemetry correctly."""
    engine = create_vitals_validation_engine(reject_on_error=False)
    batch = [
        {"encounter_id": "ENC-1", "systolic_bp": 120, "diastolic_bp": 80, "heart_rate": 72, "body_temp_c": 37.0},
        {"encounter_id": "ENC-2", "systolic_bp": 80, "diastolic_bp": 120, "heart_rate": 72, "body_temp_c": 37.0},  # ERROR: BP violation
        {"encounter_id": "ENC-3", "systolic_bp": 115, "diastolic_bp": 75, "heart_rate": 250, "body_temp_c": 37.0},  # WARNING: HR out of range
    ]

    report = engine.validate_batch(batch)
    assert report.total_records == 3
    assert report.valid_records == 2  # ENC-1 and ENC-3 are valid (warnings don't invalidate record)
    assert report.invalid_records == 1  # ENC-2 has ERROR
    assert report.rejected_records == 0  # reject_on_error is False
    assert report.records_with_warnings == 1  # ENC-3
    assert report.total_errors == 1
    assert report.total_warnings == 1


def test_reusable_patient_validation_engine_example():
    """Verify create_patient_validation_engine example ruleset."""
    engine = create_patient_validation_engine(reject_on_error=False)

    valid_patient = {
        "patient_id": "PAT-1001",
        "first_name": "Alice",
        "last_name": "Smith",
        "date_of_birth": "1990-04-12",
        "gender": "female",
        "email": "alice@hospital.org",
    }
    rep_valid = engine.validate_record(valid_patient)
    assert rep_valid.is_valid is True

    invalid_patient = {
        "patient_id": "INVALID-FORMAT",
        "first_name": "Alice",
        "last_name": "Smith",
        "date_of_birth": "1990-04-12",
    }
    rep_invalid = engine.validate_record(invalid_patient)
    assert rep_invalid.is_valid is False
    assert rep_invalid.errors_count == 1


def test_reusable_encounter_validation_engine_example():
    """Verify create_encounter_validation_engine example ruleset."""
    engine = create_encounter_validation_engine(reject_on_error=False)

    valid_encounter = {
        "encounter_id": "ENC-100",
        "start_time": "2026-08-01 10:00:00",
        "end_time": "2026-08-01 11:00:00",
        "status": "finished",
    }
    rep_valid = engine.validate_record(valid_encounter)
    assert rep_valid.is_valid is True

    invalid_encounter = {
        "encounter_id": "ENC-101",
        "start_time": "2026-08-01 12:00:00",
        "end_time": "2026-08-01 10:00:00",  # Error: start > end
    }
    rep_invalid = engine.validate_record(invalid_encounter)
    assert rep_invalid.is_valid is False
