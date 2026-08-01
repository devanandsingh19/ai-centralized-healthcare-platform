"""
Hospital Integration Engine Validation Package.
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
from app.services.integration.validation.examples import (
    create_encounter_validation_engine,
    create_patient_validation_engine,
    create_vitals_validation_engine,
)
from app.services.integration.validation.report import (
    BatchValidationReport,
    RecordValidationReport,
    ValidationErrorIssue,
)
from app.services.integration.validation.rules import (
    BusinessRuleValidator,
    CrossFieldValidator,
    FieldValidator,
    SchemaValidator,
)

__all__ = [
    "BatchValidationReport",
    "BusinessRuleConfig",
    "BusinessRuleValidator",
    "CrossFieldValidationRule",
    "CrossFieldValidator",
    "FieldValidationRule",
    "FieldValidator",
    "RecordValidationReport",
    "SchemaValidationConfig",
    "SchemaValidator",
    "ValidationErrorIssue",
    "ValidationEngine",
    "ValidationEngineConfig",
    "ValidationSeverity",
    "create_encounter_validation_engine",
    "create_patient_validation_engine",
    "create_vitals_validation_engine",
]
