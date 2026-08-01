"""
Reusable Pre-Built Healthcare Data Transformation Pipeline Examples.
"""

from app.services.integration.transformation.config import (
    CodeMappingConfig,
    ComputedExpressionType,
    ComputedFieldConfig,
    CustomTransformConfig,
    DateConversionConfig,
    FieldMappingConfig,
    LookupTableConfig,
    TransformationPipelineConfig,
    UnitConversionConfig,
)
from app.services.integration.transformation.pipeline import TransformationPipeline


def create_ehr_patient_pipeline() -> TransformationPipeline:
    """
    Factory creating a reusable EHR Patient Demographics Transformation Pipeline.

    Transforms legacy EHR fields (e.g. PAT_NO, FIRST_NM, LAST_NM, GENDER_CD, BIRTH_DT)
    into standardized Platform Patient DTO fields.
    """
    config = TransformationPipelineConfig(
        pipeline_name="ehr_patient_demographics",
        description="Standardizes legacy EHR patient demographics to platform Patient DTO",
        field_mappings=[
            FieldMappingConfig(source_field="PAT_NO", target_field="patient_id", required=True),
            FieldMappingConfig(source_field="FIRST_NM", target_field="first_name"),
            FieldMappingConfig(source_field="LAST_NM", target_field="last_name"),
            FieldMappingConfig(source_field="PHONE_NO", target_field="phone_number", default_value="N/A"),
        ],
        code_mappings=[
            CodeMappingConfig(
                source_field="GENDER_CD",
                target_field="gender",
                mapping_dict={"M": "male", "F": "female", "U": "unknown", "1": "male", "2": "female"},
                default_value="unknown",
            )
        ],
        lookup_tables=[
            LookupTableConfig(
                lookup_name="department_lookup",
                source_field="DEPT_ID",
                target_field="department_name",
                table_dict={"D-101": "Emergency", "D-102": "Cardiology", "D-103": "Pediatrics"},
                default_value="General Practice",
            )
        ],
        date_conversions=[
            DateConversionConfig(
                source_field="BIRTH_DT",
                target_field="date_of_birth",
                target_format="%Y-%m-%d",
            )
        ],
        computed_fields=[
            ComputedFieldConfig(
                target_field="full_name",
                expression_type=ComputedExpressionType.CONCAT,
                source_fields=["first_name", "last_name"],
                concat_separator=" ",
            )
        ],
        custom_transforms=[
            CustomTransformConfig(
                target_field="masked_ssn",
                function_name="mask_ssn",
                source_fields=["SSN_NO"],
            )
        ],
        drop_unmapped_fields=True,
    )
    return TransformationPipeline(config)


def create_vitals_measurement_pipeline() -> TransformationPipeline:
    """
    Factory creating a reusable Vital Signs & Biometrics Transformation Pipeline.

    Converts weight (lbs -> kg), height (inches -> cm), body temp (F -> C),
    and computes BMI formula.
    """
    config = TransformationPipelineConfig(
        pipeline_name="vital_signs_standardizer",
        description="Converts raw vital signs measurements to SI metric units and calculates BMI",
        field_mappings=[
            FieldMappingConfig(source_field="encounter_id", target_field="encounter_id", required=True),
        ],
        unit_conversions=[
            UnitConversionConfig(source_field="weight_lbs", target_field="weight_kg", source_unit="lbs", target_unit="kg", round_digits=2),
            UnitConversionConfig(source_field="height_in", target_field="height_cm", source_unit="in", target_unit="cm", round_digits=2),
            UnitConversionConfig(source_field="body_temp_f", target_field="body_temp_c", source_unit="F", target_unit="C", round_digits=1),
        ],
        computed_fields=[
            ComputedFieldConfig(
                target_field="bmi",
                expression_type=ComputedExpressionType.FORMULA,
                formula_str="weight_kg / ((height_cm / 100) ** 2)",
                source_fields=["weight_kg", "height_cm"],
            )
        ],
        drop_unmapped_fields=False,
    )
    return TransformationPipeline(config)


def create_lab_results_pipeline() -> TransformationPipeline:
    """
    Factory creating a reusable Lab Results Standardization Pipeline.

    Standardizes blood glucose measurements (mg/dL -> mmol/L) and timestamps.
    """
    config = TransformationPipelineConfig(
        pipeline_name="lab_results_standardizer",
        description="Standardizes lab measurements and timestamp formats",
        field_mappings=[
            FieldMappingConfig(source_field="lab_order_id", target_field="lab_order_id"),
            FieldMappingConfig(source_field="test_name", target_field="test_name"),
        ],
        unit_conversions=[
            UnitConversionConfig(source_field="glucose_mg_dl", target_field="glucose_mmol_l", source_unit="mg_dl", target_unit="mmol_l", round_digits=2),
        ],
        date_conversions=[
            DateConversionConfig(
                source_field="specimen_taken_at",
                target_field="specimen_timestamp_iso",
                target_format="%Y-%m-%dT%H:%M:%SZ",
            )
        ],
        drop_unmapped_fields=False,
    )
    return TransformationPipeline(config)
