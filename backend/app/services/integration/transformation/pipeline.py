"""
Transformation Pipeline Orchestrator.
"""

import logging
import time
from typing import Any, Optional

from pydantic import BaseModel, Field

from app.services.integration.transformation.computed import ComputedFieldEvaluator
from app.services.integration.transformation.config import TransformationPipelineConfig
from app.services.integration.transformation.custom import CustomTransformRegistry
from app.services.integration.transformation.dates import DateConverter
from app.services.integration.transformation.lookup import CodeMapper, LookupTableManager
from app.services.integration.transformation.units import UnitConverter

logger = logging.getLogger(__name__)


class TransformationResult(BaseModel):
    """Value object capturing transformation pipeline execution telemetry."""

    success: bool = True
    output_records: list[dict[str, Any]] = Field(default_factory=list)
    total_records: int = 0
    duration_ms: float = 0.0
    field_count: int = 0
    error_messages: list[str] = Field(default_factory=list)


class TransformationPipeline:
    """
    Configuration-driven Data Transformation Pipeline orchestrator.

    Executes field mappings, code translations, table lookups, unit conversions,
    date formatting, computed fields, and custom transform functions in composed order.
    """

    def __init__(self, config: TransformationPipelineConfig) -> None:
        self.config = config
        self.lookup_manager = LookupTableManager()

    def _get_nested_value(self, record: dict[str, Any], path: str) -> Any:
        """Extract value from dictionary supporting dot-notation nested paths."""
        parts = path.split(".")
        current = record
        for part in parts:
            if isinstance(current, dict) and part in current:
                current = current[part]
            else:
                return None
        return current

    def transform_record(self, source: dict[str, Any]) -> dict[str, Any]:
        """
        Transform a single source record according to pipeline configuration.

        :param source: Raw input record dictionary.
        :return: Transformed target record dictionary.
        """
        output: dict[str, Any] = {} if self.config.drop_unmapped_fields else dict(source)

        # Step 1: Direct Field Mappings
        for mapping in self.config.field_mappings:
            val = self._get_nested_value(source, mapping.source_field)
            if val is None:
                val = mapping.default_value
            output[mapping.target_field] = val

        # Step 2: Vocabulary Code Mappings
        for code_cfg in self.config.code_mappings:
            val = output.get(code_cfg.source_field) or source.get(code_cfg.source_field)
            mapped_val = CodeMapper.map_code(val, code_cfg)
            output[code_cfg.target_field] = mapped_val

        # Step 3: Lookup Tables
        for lookup_cfg in self.config.lookup_tables:
            val = output.get(lookup_cfg.source_field) or source.get(lookup_cfg.source_field)
            output[lookup_cfg.target_field] = self.lookup_manager.lookup_value(val, lookup_cfg)

        # Step 4: Unit Conversions
        for unit_cfg in self.config.unit_conversions:
            val = output.get(unit_cfg.source_field) or source.get(unit_cfg.source_field)
            if val is not None:
                try:
                    converted = UnitConverter.convert(
                        value=float(val),
                        source_unit=unit_cfg.source_unit,
                        target_unit=unit_cfg.target_unit,
                        round_digits=unit_cfg.round_digits,
                    )
                    output[unit_cfg.target_field] = converted
                except Exception as exc:
                    logger.warning("Unit conversion error for field '%s': %s", unit_cfg.target_field, exc)

        # Step 5: Date Conversions
        for date_cfg in self.config.date_conversions:
            val = output.get(date_cfg.source_field) or source.get(date_cfg.source_field)
            if val is not None:
                formatted = DateConverter.convert_date(
                    value=val,
                    source_format=date_cfg.source_format,
                    target_format=date_cfg.target_format,
                )
                output[date_cfg.target_field] = formatted

        # Step 6: Computed Fields
        for computed_cfg in self.config.computed_fields:
            calc_val = ComputedFieldEvaluator.evaluate_computed_field(output, computed_cfg)
            output[computed_cfg.target_field] = calc_val

        # Step 7: Custom Transform Functions
        eval_context = {**source, **output}
        for custom_cfg in self.config.custom_transforms:
            try:
                res = CustomTransformRegistry.execute(eval_context, custom_cfg)
                output[custom_cfg.target_field] = res
            except Exception as exc:
                logger.warning("Custom transform error for function '%s': %s", custom_cfg.function_name, exc)

        return output

    def transform_batch(self, sources: list[dict[str, Any]]) -> TransformationResult:
        """
        Transform a batch list of records and return telemetry results.

        :param sources: List of raw input record dictionaries.
        :return: TransformationResult instance.
        """
        start = time.perf_counter()
        transformed: list[dict[str, Any]] = []
        errors: list[str] = []

        for idx, rec in enumerate(sources):
            try:
                res = self.transform_record(rec)
                transformed.append(res)
            except Exception as exc:
                msg = f"Record [{idx}] transformation error: {str(exc)}"
                logger.error(msg)
                errors.append(msg)

        duration_ms = (time.perf_counter() - start) * 1000.0
        field_count = len(transformed[0]) if transformed else 0

        return TransformationResult(
            success=len(errors) == 0,
            output_records=transformed,
            total_records=len(sources),
            duration_ms=round(duration_ms, 2),
            field_count=field_count,
            error_messages=errors,
        )
