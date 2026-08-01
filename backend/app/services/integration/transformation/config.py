"""
Data Transformation Engine Configuration Schemas and Models.
"""

from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field


class ComputedExpressionType(str, Enum):
    """Type of computed field expression."""

    FORMULA = "formula"
    CONCAT = "concat"
    CONDITION = "condition"


class FieldMappingConfig(BaseModel):
    """Configuration for mapping source field to target field."""

    source_field: str = Field(..., description="Source field name or dot-notation path (e.g. patient.name)")
    target_field: str = Field(..., description="Target output field name")
    default_value: Optional[Any] = Field(None, description="Default value if source field is missing or None")
    required: bool = Field(False, description="Whether field must be present")


class CodeMappingConfig(BaseModel):
    """Configuration for mapping code vocabularies (e.g. local gender codes to FHIR)."""

    source_field: str = Field(..., description="Source code field name")
    target_field: str = Field(..., description="Target mapped code field name")
    mapping_dict: dict[str, Any] = Field(..., description="Dictionary mapping source code values to target code values")
    default_value: Optional[Any] = Field(None, description="Fallback value if source code is unmapped")


class LookupTableConfig(BaseModel):
    """Configuration for dynamic table or dictionary lookups."""

    lookup_name: str = Field(..., description="Name of lookup table")
    source_field: str = Field(..., description="Source field name containing key")
    target_field: str = Field(..., description="Target field name for looked up value")
    table_dict: dict[str, Any] = Field(default_factory=dict, description="Pre-loaded lookup dictionary")
    default_value: Optional[Any] = Field(None, description="Fallback value if key not found in lookup")


class UnitConversionConfig(BaseModel):
    """Configuration for clinical unit conversions."""

    source_field: str = Field(..., description="Source measurement field name")
    target_field: str = Field(..., description="Target measurement field name")
    source_unit: str = Field(..., description="Source unit (lbs, inches, F, mg_dl)")
    target_unit: str = Field(..., description="Target unit (kg, cm, C, mmol_l)")
    round_digits: Optional[int] = Field(2, ge=0, le=6, description="Decimal places rounding")


class DateConversionConfig(BaseModel):
    """Configuration for date/timestamp formatting and timezone conversion."""

    source_field: str = Field(..., description="Source date field name")
    target_field: str = Field(..., description="Target date field name")
    source_format: Optional[str] = Field(None, description="Source date format if known (e.g. %Y-%m-%d)")
    target_format: str = Field("%Y-%m-%dT%H:%M:%SZ", description="Target datetime output format")
    source_timezone: str = Field("UTC", description="Source timezone string")
    target_timezone: str = Field("UTC", description="Target timezone string")


class ComputedFieldConfig(BaseModel):
    """Configuration for computed/calculated fields."""

    target_field: str = Field(..., description="Target field name for calculated result")
    expression_type: ComputedExpressionType = Field(..., description="Formula, concat, or condition")
    formula_str: Optional[str] = Field(None, description="Math formula (e.g. weight_kg / ((height_cm / 100) ** 2))")
    source_fields: list[str] = Field(default_factory=list, description="Fields required for calculation")
    concat_separator: str = Field(" ", description="Separator string for concat expressions")
    condition_config: Optional[dict[str, Any]] = Field(None, description="Conditional evaluation config")


class CustomTransformConfig(BaseModel):
    """Configuration for custom python transformation functions."""

    target_field: str = Field(..., description="Target field name for output of custom function")
    function_name: str = Field(..., description="Registered custom function identifier")
    source_fields: list[str] = Field(default_factory=list, description="Input fields passed to custom function")
    params: dict[str, Any] = Field(default_factory=dict, description="Additional parameters for function")


class TransformationPipelineConfig(BaseModel):
    """Configuration schema for a complete data transformation pipeline."""

    pipeline_name: str = Field("default_pipeline", description="Human-readable pipeline identifier")
    description: Optional[str] = Field(None, description="Pipeline functional description")
    field_mappings: list[FieldMappingConfig] = Field(default_factory=list)
    code_mappings: list[CodeMappingConfig] = Field(default_factory=list)
    lookup_tables: list[LookupTableConfig] = Field(default_factory=list)
    unit_conversions: list[UnitConversionConfig] = Field(default_factory=list)
    date_conversions: list[DateConversionConfig] = Field(default_factory=list)
    computed_fields: list[ComputedFieldConfig] = Field(default_factory=list)
    custom_transforms: list[CustomTransformConfig] = Field(default_factory=list)
    drop_unmapped_fields: bool = Field(False, description="Whether to drop source fields not explicitly mapped")
