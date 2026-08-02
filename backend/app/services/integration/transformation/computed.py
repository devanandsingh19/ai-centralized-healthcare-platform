"""
Computed Fields and Expression Evaluation Engine.
"""

import logging
from typing import Any

from app.services.integration.transformation.config import (
    ComputedExpressionType,
    ComputedFieldConfig,
)

logger = logging.getLogger(__name__)


class ComputedFieldEvaluator:
    """
    Evaluates formulas, string concatenations, and conditional rules to produce calculated target fields.
    """

    @classmethod
    def evaluate_computed_field(cls, record: dict[str, Any], config: ComputedFieldConfig) -> Any:
        """
        Evaluate computed field rule against a record dictionary.

        :param record: Current in-flight record dictionary.
        :param config: ComputedFieldConfig payload.
        :return: Calculated value.
        """
        if config.expression_type == ComputedExpressionType.CONCAT:
            return cls._evaluate_concat(record, config)
        elif config.expression_type == ComputedExpressionType.FORMULA:
            return cls._evaluate_formula(record, config)
        elif config.expression_type == ComputedExpressionType.CONDITION:
            return cls._evaluate_condition(record, config)
        return None

    @classmethod
    def _evaluate_concat(cls, record: dict[str, Any], config: ComputedFieldConfig) -> str:
        parts = []
        for field in config.source_fields:
            val = record.get(field)
            if val is not None and str(val).strip():
                parts.append(str(val).strip())
        return config.concat_separator.join(parts)

    @classmethod
    def _evaluate_formula(cls, record: dict[str, Any], config: ComputedFieldConfig) -> Any:
        if not config.formula_str:
            return None

        # Build safe local variable dict for math formula evaluation
        context: dict[str, Any] = {}
        for f in config.source_fields:
            val = record.get(f)
            try:
                context[f] = float(val) if val is not None else 0.0
            except (ValueError, TypeError):
                context[f] = 0.0

        try:
            # Evaluate formula using simple math environment
            allowed_globals = {"__builtins__": None, "abs": abs, "min": min, "max": max, "round": round}
            res = eval(config.formula_str, allowed_globals, context)
            return round(res, 2) if isinstance(res, float) else res
        except Exception as exc:
            logger.warning("Formula evaluation error for field '%s': %s", config.target_field, exc)
            return None

    @classmethod
    def _evaluate_condition(cls, record: dict[str, Any], config: ComputedFieldConfig) -> Any:
        cond = config.condition_config or {}
        field = cond.get("field")
        operator = cond.get("operator", "==")
        value = cond.get("value")
        true_val = cond.get("true_value")
        false_val = cond.get("false_value")

        actual = record.get(field)
        matched = False

        if operator == "==":
            matched = (str(actual) == str(value))
        elif operator == "!=":
            matched = (str(actual) != str(value))
        elif operator == "<":
            matched = (float(actual or 0) < float(value or 0))
        elif operator == ">":
            matched = (float(actual or 0) > float(value or 0))
        elif operator == "<=":
            matched = (float(actual or 0) <= float(value or 0))
        elif operator == ">=":
            matched = (float(actual or 0) >= float(value or 0))

        return true_val if matched else false_val
