"""
Validation Reporting and Telemetry Models.
"""

from typing import Any, Optional

from pydantic import BaseModel, Field

from app.services.integration.validation.config import ValidationSeverity


class ValidationErrorIssue(BaseModel):
    """Value object describing a single validation issue or warning."""

    field_name: str = Field(..., description="Target field name or rule scope")
    rule_name: str = Field(..., description="Name of validation rule triggered")
    severity: ValidationSeverity = Field(..., description="Severity level: ERROR, WARNING, INFO")
    message: str = Field(..., description="Human-readable diagnostic description")
    actual_value: Optional[Any] = Field(None, description="Actual field value that failed validation")
    record_index: int = Field(0, ge=0, description="Zero-based record index in batch")


class RecordValidationReport(BaseModel):
    """Value object holding complete validation results for a single record."""

    record_index: int = Field(0, ge=0)
    is_valid: bool = Field(True, description="True if no ERROR severity issues were found")
    is_rejected: bool = Field(False, description="True only if reject_on_error=True and ERROR severity issues exist")
    issues: list[ValidationErrorIssue] = Field(default_factory=list)
    errors_count: int = Field(0, ge=0)
    warnings_count: int = Field(0, ge=0)
    info_count: int = Field(0, ge=0)


class BatchValidationReport(BaseModel):
    """Value object holding summary statistics and record reports for a batch validation run."""

    total_records: int = Field(0, ge=0)
    valid_records: int = Field(0, ge=0)
    invalid_records: int = Field(0, ge=0)
    rejected_records: int = Field(0, ge=0)
    records_with_warnings: int = Field(0, ge=0)
    records_with_info: int = Field(0, ge=0)
    total_errors: int = Field(0, ge=0)
    total_warnings: int = Field(0, ge=0)
    total_info: int = Field(0, ge=0)
    duration_ms: float = Field(0.0, ge=0.0)
    record_reports: list[RecordValidationReport] = Field(default_factory=list)

    @property
    def summary(self) -> dict[str, Any]:
        """Return high-level summary metrics dictionary."""
        return {
            "total_records": self.total_records,
            "valid_records": self.valid_records,
            "invalid_records": self.invalid_records,
            "rejected_records": self.rejected_records,
            "records_with_warnings": self.records_with_warnings,
            "total_errors": self.total_errors,
            "total_warnings": self.total_warnings,
            "total_info": self.total_info,
            "duration_ms": self.duration_ms,
        }
