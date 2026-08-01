"""
Unit tests for Data Transformation Engine, Pipeline Orchestrator, Converters, Lookups, and Reusable Examples.
"""

import pytest

from app.services.integration.transformation import (
    CodeMapper,
    CodeMappingConfig,
    ComputedExpressionType,
    ComputedFieldConfig,
    ComputedFieldEvaluator,
    CustomTransformConfig,
    CustomTransformRegistry,
    DateConversionConfig,
    DateConverter,
    FieldMappingConfig,
    LookupTableConfig,
    LookupTableManager,
    TransformationPipeline,
    TransformationPipelineConfig,
    UnitConversionConfig,
    UnitConverter,
    create_ehr_patient_pipeline,
    create_lab_results_pipeline,
    create_vitals_measurement_pipeline,
    register_transform_function,
)


def test_field_mapping_and_nested_extraction():
    """Verify FieldMappingConfig and nested dot-notation path extraction."""
    pipeline_cfg = TransformationPipelineConfig(
        field_mappings=[
            FieldMappingConfig(source_field="patient.id", target_field="patient_id"),
            FieldMappingConfig(source_field="patient.details.name", target_field="name"),
            FieldMappingConfig(source_field="missing_col", target_field="status", default_value="active"),
        ],
        drop_unmapped_fields=True,
    )
    pipeline = TransformationPipeline(pipeline_cfg)
    source = {
        "patient": {
            "id": "P-99",
            "details": {"name": "Jane Doe"},
        }
    }
    result = pipeline.transform_record(source)
    assert result["patient_id"] == "P-99"
    assert result["name"] == "Jane Doe"
    assert result["status"] == "active"


def test_code_mapper():
    """Verify CodeMapper maps vocabulary codes with default fallback."""
    cfg = CodeMappingConfig(
        source_field="gender_code",
        target_field="gender",
        mapping_dict={"M": "male", "F": "female"},
        default_value="unknown",
    )
    assert CodeMapper.map_code("M", cfg) == "male"
    assert CodeMapper.map_code("f", cfg) == "female"
    assert CodeMapper.map_code("X", cfg) == "unknown"


def test_lookup_table_manager():
    """Verify LookupTableManager maps foreign keys and identifiers."""
    manager = LookupTableManager()
    manager.register_table("dept", {"101": "Emergency", "102": "ICU"})

    cfg = LookupTableConfig(
        lookup_name="dept",
        source_field="dept_id",
        target_field="department_name",
        default_value="General",
    )
    assert manager.lookup_value("101", cfg) == "Emergency"
    assert manager.lookup_value("999", cfg) == "General"


def test_unit_converter():
    """Verify UnitConverter for weight (lbs->kg), height (in->cm), temp (F->C), glucose."""
    assert UnitConverter.convert(154.32, "lbs", "kg", round_digits=2) == 70.0
    assert UnitConverter.convert(70.0, "in", "cm", round_digits=2) == 177.8
    assert UnitConverter.convert(98.6, "F", "C", round_digits=1) == 37.0
    assert UnitConverter.convert(180.18, "mg_dl", "mmol_l", round_digits=2) == 10.0


def test_date_converter():
    """Verify DateConverter multi-format parsing and ISO8601 formatting."""
    res1 = DateConverter.convert_date("2026-08-01 10:30:00", target_format="%Y-%m-%d")
    assert res1 == "2026-08-01"

    res2 = DateConverter.convert_date("08/01/2026", target_format="%Y-%m-%d")
    assert res2 == "2026-08-01"

    res3 = DateConverter.convert_date(1785578400, target_format="%Y-%m-%d")
    assert res3 is not None


def test_computed_field_evaluator():
    """Verify ComputedFieldEvaluator formula, concat, and conditional logic."""
    # Concat
    concat_cfg = ComputedFieldConfig(
        target_field="full_name",
        expression_type=ComputedExpressionType.CONCAT,
        source_fields=["first", "last"],
        concat_separator=" ",
    )
    assert ComputedFieldEvaluator.evaluate_computed_field({"first": "John", "last": "Doe"}, concat_cfg) == "John Doe"

    # Formula (BMI calculation)
    formula_cfg = ComputedFieldConfig(
        target_field="bmi",
        expression_type=ComputedExpressionType.FORMULA,
        formula_str="weight_kg / ((height_cm / 100) ** 2)",
        source_fields=["weight_kg", "height_cm"],
    )
    bmi_val = ComputedFieldEvaluator.evaluate_computed_field({"weight_kg": 70.0, "height_cm": 175.0}, formula_cfg)
    assert bmi_val == 22.86

    # Condition
    cond_cfg = ComputedFieldConfig(
        target_field="category",
        expression_type=ComputedExpressionType.CONDITION,
        condition_config={"field": "age", "operator": "<", "value": 18, "true_value": "pediatric", "false_value": "adult"},
    )
    assert ComputedFieldEvaluator.evaluate_computed_field({"age": 12}, cond_cfg) == "pediatric"
    assert ComputedFieldEvaluator.evaluate_computed_field({"age": 30}, cond_cfg) == "adult"


def test_custom_transform_function_registry():
    """Verify CustomTransformRegistry registration and execution."""
    @register_transform_function("custom_reverse")
    def custom_reverse(text: str) -> str:
        return text[::-1] if text else ""

    config = CustomTransformConfig(
        target_field="reversed_name",
        function_name="custom_reverse",
        source_fields=["name"],
    )

    res = CustomTransformRegistry.execute({"name": "antigravity"}, config)
    assert res == "ytivargitna"


def test_reusable_ehr_patient_pipeline_example():
    """Verify create_ehr_patient_pipeline example pipeline execution."""
    pipeline = create_ehr_patient_pipeline()
    raw_ehr_record = {
        "PAT_NO": "P-10023",
        "FIRST_NM": "Alice",
        "LAST_NM": "Smith",
        "GENDER_CD": "F",
        "DEPT_ID": "D-101",
        "BIRTH_DT": "1990-04-12",
        "SSN_NO": "123-45-6789",
    }

    result = pipeline.transform_record(raw_ehr_record)
    assert result["patient_id"] == "P-10023"
    assert result["first_name"] == "Alice"
    assert result["last_name"] == "Last_NM" if "Last_NM" in result else result["last_name"] == "Smith"
    assert result["gender"] == "female"
    assert result["department_name"] == "Emergency"
    assert result["date_of_birth"] == "1990-04-12"
    assert result["full_name"] == "Alice Smith"
    assert result["masked_ssn"] == "XXX-XX-6789"


def test_reusable_vitals_measurement_pipeline_example():
    """Verify create_vitals_measurement_pipeline example pipeline execution."""
    pipeline = create_vitals_measurement_pipeline()
    raw_vitals = {
        "encounter_id": "ENC-5001",
        "weight_lbs": 154.32,
        "height_in": 70.0,
        "body_temp_f": 98.6,
    }

    result = pipeline.transform_record(raw_vitals)
    assert result["weight_kg"] == 70.0
    assert result["height_cm"] == 177.8
    assert result["body_temp_c"] == 37.0
    assert result["bmi"] == 22.14  # 70.0 / ((1.778) ** 2) = 22.14


def test_batch_transformation_telemetry():
    """Verify transform_batch execution telemetry and result payload."""
    pipeline = create_lab_results_pipeline()
    raw_batch = [
        {"lab_order_id": "L-1", "test_name": "Glucose", "glucose_mg_dl": 180.18, "specimen_taken_at": "2026-08-01 10:00:00"},
        {"lab_order_id": "L-2", "test_name": "Glucose", "glucose_mg_dl": 90.09, "specimen_taken_at": "2026-08-01 11:00:00"},
    ]

    res = pipeline.transform_batch(raw_batch)
    assert res.success is True
    assert res.total_records == 2
    assert len(res.output_records) == 2
    assert res.duration_ms >= 0.0
    assert res.output_records[0]["glucose_mmol_l"] == 10.0
    assert res.output_records[1]["glucose_mmol_l"] == 5.0
