"""
Validation Rule Execution Engines for Field, Cross-Field, Business, and Schema Validation.
"""

import re
import uuid
from datetime import datetime
from typing import Any, Optional

from app.services.integration.validation.config import (
    BusinessRuleConfig,
    CrossFieldValidationRule,
    FieldValidationRule,
    SchemaValidationConfig,
)
from app.services.integration.validation.report import ValidationErrorIssue

EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class FieldValidator:
    """Validates individual record fields against FieldValidationRule constraints."""

    @classmethod
    def validate_field(cls, record: dict[str, Any], rule: FieldValidationRule, record_index: int = 0) -> list[ValidationErrorIssue]:
        issues: list[ValidationErrorIssue] = []
        val = record.get(rule.field_name)

        # 1. Required Check
        if rule.required and (val is None or str(val).strip() == ""):
            msg = rule.error_message or f"Field '{rule.field_name}' is required but missing or empty."
            issues.append(
                ValidationErrorIssue(
                    field_name=rule.field_name,
                    rule_name=rule.rule_name or f"required_{rule.field_name}",
                    severity=rule.severity,
                    message=msg,
                    actual_value=val,
                    record_index=record_index,
                )
            )
            return issues

        if val is None or str(val).strip() == "":
            return issues

        val_str = str(val).strip()

        # 2. Data Type Check
        if rule.data_type:
            type_err = False
            dt_type = rule.data_type.lower()
            if dt_type == "integer":
                try:
                    int(val_str)
                except ValueError:
                    type_err = True
            elif dt_type == "float":
                try:
                    float(val_str)
                except ValueError:
                    type_err = True
            elif dt_type == "boolean":
                if val_str.lower() not in ("true", "false", "1", "0", "yes", "no"):
                    type_err = True
            elif dt_type == "email":
                if not EMAIL_REGEX.match(val_str):
                    type_err = True
            elif dt_type == "uuid":
                try:
                    uuid.UUID(val_str)
                except ValueError:
                    type_err = True

            if type_err:
                msg = rule.error_message or f"Field '{rule.field_name}' expects data type '{rule.data_type}' but received '{val}'."
                issues.append(
                    ValidationErrorIssue(
                        field_name=rule.field_name,
                        rule_name=rule.rule_name or f"datatype_{rule.field_name}",
                        severity=rule.severity,
                        message=msg,
                        actual_value=val,
                        record_index=record_index,
                    )
                )

        # 3. String Length Checks
        if rule.min_length is not None and len(val_str) < rule.min_length:
            msg = rule.error_message or f"Field '{rule.field_name}' length ({len(val_str)}) is below minimum of {rule.min_length} characters."
            issues.append(
                ValidationErrorIssue(
                    field_name=rule.field_name,
                    rule_name=rule.rule_name or f"min_length_{rule.field_name}",
                    severity=rule.severity,
                    message=msg,
                    actual_value=val,
                    record_index=record_index,
                )
            )

        if rule.max_length is not None and len(val_str) > rule.max_length:
            msg = rule.error_message or f"Field '{rule.field_name}' length ({len(val_str)}) exceeds maximum of {rule.max_length} characters."
            issues.append(
                ValidationErrorIssue(
                    field_name=rule.field_name,
                    rule_name=rule.rule_name or f"max_length_{rule.field_name}",
                    severity=rule.severity,
                    message=msg,
                    actual_value=val,
                    record_index=record_index,
                )
            )

        # 4. Regex Pattern Check
        if rule.regex_pattern:
            if not re.search(rule.regex_pattern, val_str):
                msg = rule.error_message or f"Field '{rule.field_name}' value '{val}' does not match pattern '{rule.regex_pattern}'."
                issues.append(
                    ValidationErrorIssue(
                        field_name=rule.field_name,
                        rule_name=rule.rule_name or f"regex_{rule.field_name}",
                        severity=rule.severity,
                        message=msg,
                        actual_value=val,
                        record_index=record_index,
                    )
                )

        # 5. Numeric Range Checks
        if rule.min_value is not None or rule.max_value is not None:
            try:
                num_val = float(val)
                if rule.min_value is not None and num_val < rule.min_value:
                    msg = rule.error_message or f"Field '{rule.field_name}' value ({num_val}) is below minimum allowed value of {rule.min_value}."
                    issues.append(
                        ValidationErrorIssue(
                            field_name=rule.field_name,
                            rule_name=rule.rule_name or f"min_val_{rule.field_name}",
                            severity=rule.severity,
                            message=msg,
                            actual_value=val,
                            record_index=record_index,
                        )
                    )
                if rule.max_value is not None and num_val > rule.max_value:
                    msg = rule.error_message or f"Field '{rule.field_name}' value ({num_val}) exceeds maximum allowed value of {rule.max_value}."
                    issues.append(
                        ValidationErrorIssue(
                            field_name=rule.field_name,
                            rule_name=rule.rule_name or f"max_val_{rule.field_name}",
                            severity=rule.severity,
                            message=msg,
                            actual_value=val,
                            record_index=record_index,
                        )
                    )
            except ValueError:
                pass

        # 6. Allowed Values Check
        if rule.allowed_values is not None:
            str_allowed = [str(x).lower() for x in rule.allowed_values]
            if val_str.lower() not in str_allowed:
                allowed_str = ", ".join(str(x) for x in rule.allowed_values)
                msg = rule.error_message or f"Field '{rule.field_name}' value '{val}' is not in allowed list [{allowed_str}]."
                issues.append(
                    ValidationErrorIssue(
                        field_name=rule.field_name,
                        rule_name=rule.rule_name or f"allowed_{rule.field_name}",
                        severity=rule.severity,
                        message=msg,
                        actual_value=val,
                        record_index=record_index,
                    )
                )

        return issues


class CrossFieldValidator:
    """Validates multi-field comparison and conditional requirement rules."""

    @classmethod
    def validate_cross_field(cls, record: dict[str, Any], rule: CrossFieldValidationRule, record_index: int = 0) -> Optional[ValidationErrorIssue]:
        # Conditional requirement check
        if rule.condition_field:
            cond_val = record.get(rule.condition_field)
            if str(cond_val).lower() == str(rule.condition_value).lower():
                sec_val = record.get(rule.secondary_field)
                if sec_val is None or str(sec_val).strip() == "":
                    msg = rule.error_message or f"Field '{rule.secondary_field}' is required when '{rule.condition_field}' is '{rule.condition_value}'."
                    return ValidationErrorIssue(
                        field_name=rule.secondary_field,
                        rule_name=rule.rule_name,
                        severity=rule.severity,
                        message=msg,
                        actual_value=sec_val,
                        record_index=record_index,
                    )
            return None

        val1 = record.get(rule.primary_field)
        val2 = record.get(rule.secondary_field)

        if val1 is None or val2 is None:
            return None

        # Compare values
        op = rule.operator
        failed = False

        try:
            num1, num2 = float(val1), float(val2)
            if op == ">" and not (num1 > num2):
                failed = True
            elif op == ">=" and not (num1 >= num2):
                failed = True
            elif op == "<" and not (num1 < num2):
                failed = True
            elif op == "<=" and not (num1 <= num2):
                failed = True
            elif op == "==" and not (num1 == num2):
                failed = True
            elif op == "!=" and not (num1 != num2):
                failed = True
        except ValueError:
            str1, str2 = str(val1), str(val2)
            if op == "==" and not (str1 == str2):
                failed = True
            elif op == "!=" and not (str1 != str2):
                failed = True
            elif op == "<=" and not (str1 <= str2):
                failed = True
            elif op == ">=" and not (str1 >= str2):
                failed = True

        if failed:
            msg = rule.error_message or f"Cross-field check failed: '{rule.primary_field}' ({val1}) {op} '{rule.secondary_field}' ({val2})."
            return ValidationErrorIssue(
                field_name=f"{rule.primary_field},{rule.secondary_field}",
                rule_name=rule.rule_name,
                severity=rule.severity,
                message=msg,
                actual_value=f"{val1} vs {val2}",
                record_index=record_index,
            )

        return None


class BusinessRuleValidator:
    """Validates domain business logic and physiological safety range rules."""

    @classmethod
    def validate_business_rule(cls, record: dict[str, Any], rule: BusinessRuleConfig, record_index: int = 0) -> Optional[ValidationErrorIssue]:
        if rule.expression_type == "range_check" and rule.target_fields:
            field_name = rule.target_fields[0]
            val = record.get(field_name)
            if val is not None:
                try:
                    num = float(val)
                    min_val = rule.params.get("min")
                    max_val = rule.params.get("max")
                    if (min_val is not None and num < min_val) or (max_val is not None and num > max_val):
                        msg = rule.error_message or f"Business rule '{rule.rule_name}' warning: Field '{field_name}' value {num} is outside normal physiological range [{min_val}, {max_val}]."
                        return ValidationErrorIssue(
                            field_name=field_name,
                            rule_name=rule.rule_name,
                            severity=rule.severity,
                            message=msg,
                            actual_value=val,
                            record_index=record_index,
                        )
                except ValueError:
                    pass

        return None


class SchemaValidator:
    """Validates schema completeness and column existence."""

    @classmethod
    def validate_schema(cls, record: dict[str, Any], rule: SchemaValidationConfig, record_index: int = 0) -> list[ValidationErrorIssue]:
        issues: list[ValidationErrorIssue] = []

        # Check required fields exist in record keys
        for field in rule.expected_fields:
            if field not in record:
                msg = f"Schema error: Missing expected field '{field}' in record."
                issues.append(
                    ValidationErrorIssue(
                        field_name=field,
                        rule_name="schema_expected_field",
                        severity=rule.severity,
                        message=msg,
                        actual_value=None,
                        record_index=record_index,
                    )
                )

        # Check for unlisted extra fields if strict_columns is enabled
        if rule.strict_columns:
            for key in record.keys():
                if key not in rule.expected_fields:
                    msg = f"Schema error: Unexpected unlisted field '{key}' found in strict schema mode."
                    issues.append(
                        ValidationErrorIssue(
                            field_name=key,
                            rule_name="schema_strict_extra_field",
                            severity=rule.severity,
                            message=msg,
                            actual_value=record[key],
                            record_index=record_index,
                        )
                    )

        return issues
