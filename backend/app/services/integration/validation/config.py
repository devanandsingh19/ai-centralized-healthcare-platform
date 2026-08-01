"""
Validation Engine Configuration Schemas and Severity Enums.
"""

from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field


class ValidationSeverity(str, Enum):
    """Validation issue severity levels."""

    ERROR = "ERROR"
    WARNING = "WARNING"
    INFO = "INFO"


class FieldValidationRule(BaseModel):
    """Rule definition for single-field data validation."""

    field_name: str = Field(..., description="Target field name to validate")
    rule_name: Optional[str] = Field(None, description="Human readable rule name")
    required: bool = Field(False, description="Whether field must be non-null and non-empty")
    data_type: Optional[str] = Field(None, description="Expected data type: string, integer, float, boolean, datetime, email, uuid")
    regex_pattern: Optional[str] = Field(None, description="Regex pattern string for value matching")
    min_length: Optional[int] = Field(None, ge=0, description="Minimum string length")
    max_length: Optional[int] = Field(None, ge=0, description="Maximum string length")
    min_value: Optional[float] = Field(None, description="Minimum numeric value")
    max_value: Optional[float] = Field(None, description="Maximum numeric value")
    allowed_values: Optional[list[Any]] = Field(None, description="Enumerated allowed values list")
    severity: ValidationSeverity = Field(ValidationSeverity.ERROR, description="Issue severity if validation fails")
    error_message: Optional[str] = Field(None, description="Custom diagnostic error message")


class CrossFieldValidationRule(BaseModel):
    """Rule definition for multi-field or cross-field validation logic."""

    rule_name: str = Field(..., description="Unique name of cross-field rule")
    primary_field: str = Field(..., description="First comparison field name")
    secondary_field: str = Field(..., description="Second comparison field name")
    operator: str = Field("==", description="Operator: <=, >=, ==, !=, >, <")
    condition_field: Optional[str] = Field(None, description="Optional conditional requirement field")
    condition_value: Optional[Any] = Field(None, description="Value of condition_field triggering requirement")
    severity: ValidationSeverity = Field(ValidationSeverity.ERROR, description="Issue severity if rule fails")
    error_message: Optional[str] = Field(None, description="Diagnostic error message")


class BusinessRuleConfig(BaseModel):
    """Rule definition for business logic and clinical domain validation."""

    rule_name: str = Field(..., description="Name of business rule")
    description: Optional[str] = Field(None, description="Description of business rule")
    expression_type: str = Field("range_check", description="Rule type: range_check, custom_expression, dependency")
    target_fields: list[str] = Field(default_factory=list, description="Fields involved in business rule")
    params: dict[str, Any] = Field(default_factory=dict, description="Rule specific parameters")
    severity: ValidationSeverity = Field(ValidationSeverity.WARNING, description="Severity: ERROR, WARNING, INFO")
    error_message: Optional[str] = Field(None, description="Diagnostic message")


class SchemaValidationConfig(BaseModel):
    """Rule definition for schema completeness and column presence."""

    expected_fields: list[str] = Field(default_factory=list, description="Required column/field names")
    strict_columns: bool = Field(False, description="Disallow unlisted extra fields if True")
    severity: ValidationSeverity = Field(ValidationSeverity.ERROR, description="Issue severity if schema invalid")


class ValidationEngineConfig(BaseModel):
    """Configuration payload for the ValidationEngine orchestrator."""

    engine_name: str = Field("default_validator", description="Validation engine identifier")
    reject_on_error: bool = Field(
        False,
        description="Whether to mark records as rejected when ERROR severity issues occur. Default False as requested."
    )
    field_rules: list[FieldValidationRule] = Field(default_factory=list)
    cross_field_rules: list[CrossFieldValidationRule] = Field(default_factory=list)
    business_rules: list[BusinessRuleConfig] = Field(default_factory=list)
    schema_rule: Optional[SchemaValidationConfig] = Field(None)
