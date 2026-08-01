"""
Validation Engine Orchestrator and Telemetry Reporter.
"""

import logging
import time
from typing import Any, Optional

from app.services.integration.validation.config import ValidationEngineConfig, ValidationSeverity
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

logger = logging.getLogger(__name__)


class ValidationEngine:
    """
    Configuration-driven Validation Engine.

    Executes schema validation, field validation, cross-field rules, and business rules.
    Supports severity classification (ERROR, WARNING, INFO) and detailed telemetry reporting.
    Does NOT reject records automatically unless explicitly configured with reject_on_error=True.
    """

    def __init__(self, config: ValidationEngineConfig) -> None:
        self.config = config

    def validate_record(self, record: dict[str, Any], record_index: int = 0) -> RecordValidationReport:
        """
        Validate a single record against all configured validation rules.

        :param record: Raw or transformed record dictionary.
        :param record_index: Zero-based index of record in batch run.
        :return: RecordValidationReport instance.
        """
        issues: list[ValidationErrorIssue] = []

        # 1. Schema Rules
        if self.config.schema_rule:
            issues.extend(SchemaValidator.validate_schema(record, self.config.schema_rule, record_index))

        # 2. Field Validation Rules
        for f_rule in self.config.field_rules:
            issues.extend(FieldValidator.validate_field(record, f_rule, record_index))

        # 3. Cross-Field Validation Rules
        for cf_rule in self.config.cross_field_rules:
            cf_issue = CrossFieldValidator.validate_cross_field(record, cf_rule, record_index)
            if cf_issue:
                issues.append(cf_issue)

        # 4. Business Rules
        for b_rule in self.config.business_rules:
            b_issue = BusinessRuleValidator.validate_business_rule(record, b_rule, record_index)
            if b_issue:
                issues.append(b_issue)

        errors_count = sum(1 for i in issues if i.severity == ValidationSeverity.ERROR)
        warnings_count = sum(1 for i in issues if i.severity == ValidationSeverity.WARNING)
        info_count = sum(1 for i in issues if i.severity == ValidationSeverity.INFO)

        is_valid = (errors_count == 0)

        # Do NOT reject records automatically unless explicitly configured
        is_rejected = (errors_count > 0 and self.config.reject_on_error is True)

        return RecordValidationReport(
            record_index=record_index,
            is_valid=is_valid,
            is_rejected=is_rejected,
            issues=issues,
            errors_count=errors_count,
            warnings_count=warnings_count,
            info_count=info_count,
        )

    def validate_batch(self, records: list[dict[str, Any]]) -> BatchValidationReport:
        """
        Validate a batch of records and return complete telemetry and summary reports.

        :param records: List of record dictionary objects.
        :return: BatchValidationReport instance.
        """
        start = time.perf_counter()
        reports: list[RecordValidationReport] = []

        total_records = len(records)
        valid_records = 0
        invalid_records = 0
        rejected_records = 0
        records_with_warnings = 0
        records_with_info = 0
        total_errors = 0
        total_warnings = 0
        total_info = 0

        for idx, rec in enumerate(records):
            rep = self.validate_record(rec, record_index=idx)
            reports.append(rep)

            if rep.is_valid:
                valid_records += 1
            else:
                invalid_records += 1

            if rep.is_rejected:
                rejected_records += 1

            if rep.warnings_count > 0:
                records_with_warnings += 1

            if rep.info_count > 0:
                records_with_info += 1

            total_errors += rep.errors_count
            total_warnings += rep.warnings_count
            total_info += rep.info_count

        duration_ms = (time.perf_counter() - start) * 1000.0

        return BatchValidationReport(
            total_records=total_records,
            valid_records=valid_records,
            invalid_records=invalid_records,
            rejected_records=rejected_records,
            records_with_warnings=records_with_warnings,
            records_with_info=records_with_info,
            total_errors=total_errors,
            total_warnings=total_warnings,
            total_info=total_info,
            duration_ms=round(duration_ms, 2),
            record_reports=reports,
        )
