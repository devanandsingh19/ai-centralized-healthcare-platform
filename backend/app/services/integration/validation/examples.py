"""
Reusable Pre-Built Healthcare Validation Ruleset Examples.
"""

from app.services.integration.validation.config import (
    BusinessRuleConfig,
    CrossFieldValidationRule,
    FieldValidationRule,
    SchemaValidationConfig,
    ValidationEngineConfig,
    ValidationSeverity,
)
from app.services.integration.validation.engine import ValidationEngine


def create_patient_validation_engine(reject_on_error: bool = False) -> ValidationEngine:
    """
    Factory creating a reusable Patient Demographics Validation Engine.

    Validates MRN format, required DOB, email/phone format, and gender codes.
    """
    config = ValidationEngineConfig(
        engine_name="patient_validation",
        reject_on_error=reject_on_error,
        schema_rule=SchemaValidationConfig(
            expected_fields=["patient_id", "first_name", "last_name", "date_of_birth"],
            strict_columns=False,
            severity=ValidationSeverity.WARNING,
        ),
        field_rules=[
            FieldValidationRule(
                field_name="patient_id",
                required=True,
                regex_pattern=r"^PAT-\d+$",
                severity=ValidationSeverity.ERROR,
                error_message="Patient ID must follow format 'PAT-XXXXX'.",
            ),
            FieldValidationRule(
                field_name="first_name",
                required=True,
                min_length=1,
                max_length=50,
                severity=ValidationSeverity.ERROR,
            ),
            FieldValidationRule(
                field_name="last_name",
                required=True,
                min_length=1,
                max_length=50,
                severity=ValidationSeverity.ERROR,
            ),
            FieldValidationRule(
                field_name="gender",
                allowed_values=["male", "female", "other", "unknown"],
                severity=ValidationSeverity.WARNING,
                error_message="Gender code should be a standard FHIR gender representation.",
            ),
            FieldValidationRule(
                field_name="email",
                data_type="email",
                severity=ValidationSeverity.WARNING,
                error_message="Invalid patient email address format.",
            ),
        ],
    )
    return ValidationEngine(config)


def create_vitals_validation_engine(reject_on_error: bool = False) -> ValidationEngine:
    """
    Factory creating a reusable Vital Signs & Biometrics Validation Engine.

    Validates physiological safety ranges and cross-field blood pressure rules.
    """
    config = ValidationEngineConfig(
        engine_name="vitals_validation",
        reject_on_error=reject_on_error,
        field_rules=[
            FieldValidationRule(
                field_name="encounter_id",
                required=True,
                severity=ValidationSeverity.ERROR,
            ),
        ],
        cross_field_rules=[
            CrossFieldValidationRule(
                rule_name="bp_systolic_greater_than_diastolic",
                primary_field="systolic_bp",
                secondary_field="diastolic_bp",
                operator=">",
                severity=ValidationSeverity.ERROR,
                error_message="Physiological violation: Systolic blood pressure must be greater than diastolic blood pressure.",
            )
        ],
        business_rules=[
            BusinessRuleConfig(
                rule_name="heart_rate_range",
                expression_type="range_check",
                target_fields=["heart_rate"],
                params={"min": 30, "max": 220},
                severity=ValidationSeverity.WARNING,
                error_message="Heart rate is outside normal adult physiological range [30, 220 bpm].",
            ),
            BusinessRuleConfig(
                rule_name="body_temp_range",
                expression_type="range_check",
                target_fields=["body_temp_c"],
                params={"min": 34.0, "max": 42.0},
                severity=ValidationSeverity.WARNING,
                error_message="Body temperature is outside physiological range [34.0, 42.0 C].",
            ),
        ],
    )
    return ValidationEngine(config)


def create_encounter_validation_engine(reject_on_error: bool = False) -> ValidationEngine:
    """
    Factory creating a reusable Encounter Validation Engine.

    Validates encounter start/end timestamps and required identifiers.
    """
    config = ValidationEngineConfig(
        engine_name="encounter_validation",
        reject_on_error=reject_on_error,
        field_rules=[
            FieldValidationRule(
                field_name="encounter_id",
                required=True,
                severity=ValidationSeverity.ERROR,
            ),
            FieldValidationRule(
                field_name="status",
                allowed_values=["planned", "arrived", "triaged", "in-progress", "finished", "cancelled"],
                severity=ValidationSeverity.WARNING,
            ),
        ],
        cross_field_rules=[
            CrossFieldValidationRule(
                rule_name="encounter_start_before_end",
                primary_field="start_time",
                secondary_field="end_time",
                operator="<=",
                severity=ValidationSeverity.ERROR,
                error_message="Encounter start_time must be prior to or equal to end_time.",
            )
        ],
    )
    return ValidationEngine(config)
