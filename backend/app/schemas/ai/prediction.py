"""
Schemas for AI Disease and Medical Imaging Predictions.

Defines input validation models for tabular diseases (Diabetes, Heart Disease,
Liver Disease, Kidney Disease) and standardized prediction responses with
explainability payloads (SHAP feature attribution and Grad-CAM activation maps).
"""

from __future__ import annotations

from enum import Enum
from typing import Any, Optional, Union

from pydantic import BaseModel, Field, field_validator


class SupportedDisease(str, Enum):  # noqa: UP042
    """Supported tabular disease prediction targets."""

    DIABETES = "diabetes"
    HEART = "heart"
    LIVER = "liver"
    KIDNEY = "kidney"


# ── Tabular Input Models ────────────────────────────────────────────────────────


class DiabetesPredictionInput(BaseModel):
    """Input features for Diabetes risk prediction."""

    glucose: float = Field(
        ...,
        ge=20.0,
        le=600.0,
        description="Fasting or plasma blood glucose level in mg/dL (Normal: 70-140)",
    )
    bmi: float = Field(
        ...,
        ge=10.0,
        le=90.0,
        description="Body Mass Index (BMI) in kg/m^2 (Normal: 18.5-24.9)",
    )
    age: float = Field(
        ...,
        ge=1.0,
        le=125.0,
        description="Patient age in years",
    )
    blood_pressure: Optional[float] = Field(
        80.0,
        ge=30.0,
        le=260.0,
        description="Diastolic blood pressure in mm Hg (Normal: 60-85)",
    )
    insulin: Optional[float] = Field(
        None,
        ge=0.0,
        le=900.0,
        description="2-Hour serum insulin in mu U/ml",
    )
    pregnancies: Optional[int] = Field(
        0,
        ge=0,
        le=25,
        description="Number of pregnancies",
    )
    skin_thickness: Optional[float] = Field(
        None,
        ge=0.0,
        le=100.0,
        description="Triceps skin fold thickness in mm",
    )
    hba1c: Optional[float] = Field(
        None,
        ge=3.0,
        le=18.0,
        description="Glycated hemoglobin percentage (HbA1c %) (Normal: < 5.7%)",
    )
    diabetes_pedigree_function: Optional[float] = Field(
        None,
        ge=0.0,
        le=3.5,
        description="Diabetes pedigree genetic score",
    )


class HeartDiseasePredictionInput(BaseModel):
    """Input features for Cardiovascular / Heart disease risk prediction."""

    age: float = Field(
        ...,
        ge=1.0,
        le=125.0,
        description="Patient age in years",
    )
    sex: Union[int, str] = Field(
        ...,
        description="Sex: 1 or 'M' for Male, 0 or 'F' for Female",
    )
    chest_pain_type: Union[int, str] = Field(
        ...,
        description="Chest pain type (0=Typical Angina, 1=Atypical Angina, 2=Non-anginal pain, 3=Asymptomatic)",
    )
    resting_bp: float = Field(
        ...,
        ge=50.0,
        le=280.0,
        description="Resting systolic blood pressure in mm Hg (Normal: 90-120)",
    )
    cholesterol: float = Field(
        ...,
        ge=50.0,
        le=600.0,
        description="Serum cholesterol in mg/dL (Normal: < 200)",
    )
    fasting_bs: Optional[int] = Field(
        0,
        ge=0,
        le=1,
        description="Fasting blood sugar > 120 mg/dL (1=True, 0=False)",
    )
    resting_ecg: Optional[int] = Field(
        0,
        ge=0,
        le=2,
        description="Resting ECG (0=Normal, 1=ST-T abnormality, 2=Left ventricular hypertrophy)",
    )
    max_hr: float = Field(
        ...,
        ge=40.0,
        le=250.0,
        description="Maximum heart rate achieved during exercise (Normal: 100-190)",
    )
    exercise_angina: Optional[int] = Field(
        0,
        ge=0,
        le=1,
        description="Exercise induced angina (1=Yes, 0=No)",
    )
    oldpeak: Optional[float] = Field(
        0.0,
        ge=0.0,
        le=10.0,
        description="ST depression induced by exercise relative to rest",
    )
    st_slope: Optional[int] = Field(
        1,
        ge=0,
        le=2,
        description="Slope of peak exercise ST segment (0=Upsloping, 1=Flat, 2=Downsloping)",
    )

    @field_validator("sex", mode="before")
    @classmethod
    def normalize_sex(cls, v: Any) -> int:
        if isinstance(v, str):
            v_clean = v.strip().lower()
            if v_clean in ("m", "male", "1"):
                return 1
            if v_clean in ("f", "female", "0"):
                return 0
        return int(v)

    @field_validator("chest_pain_type", mode="before")
    @classmethod
    def normalize_cp(cls, v: Any) -> int:
        if isinstance(v, str):
            v_clean = v.strip().lower()
            mapping = {
                "typical": 0,
                "typical angina": 0,
                "atypical": 1,
                "atypical angina": 1,
                "non-anginal": 2,
                "non-anginal pain": 2,
                "asymptomatic": 3,
            }
            if v_clean in mapping:
                return mapping[v_clean]
        return int(v)


class LiverDiseasePredictionInput(BaseModel):
    """Input features for Hepatic / Liver disease risk prediction."""

    age: float = Field(
        ...,
        ge=1.0,
        le=125.0,
        description="Patient age in years",
    )
    gender: Optional[Union[int, str]] = Field(
        "Male",
        description="Patient gender (Male/Female or 1/0)",
    )
    total_bilirubin: float = Field(
        ...,
        ge=0.1,
        le=60.0,
        description="Total Bilirubin in mg/dL (Normal: 0.2-1.2)",
    )
    direct_bilirubin: Optional[float] = Field(
        None,
        ge=0.0,
        le=30.0,
        description="Direct / Conjugated Bilirubin in mg/dL (Normal: 0.0-0.3)",
    )
    alkaline_phosphotase: float = Field(
        ...,
        ge=10.0,
        le=2500.0,
        description="Alkaline Phosphatase (ALP) in IU/L (Normal: 30-120)",
    )
    alamine_aminotransferase: float = Field(
        ...,
        ge=5.0,
        le=2500.0,
        description="Alanine Aminotransferase (ALT / SGPT) in IU/L (Normal: 7-56)",
    )
    aspartate_aminotransferase: float = Field(
        ...,
        ge=5.0,
        le=2500.0,
        description="Aspartate Aminotransferase (AST / SGOT) in IU/L (Normal: 10-40)",
    )
    total_proteins: Optional[float] = Field(
        6.5,
        ge=1.0,
        le=15.0,
        description="Total Proteins in g/dL (Normal: 6.0-8.3)",
    )
    albumin: Optional[float] = Field(
        3.5,
        ge=0.5,
        le=8.0,
        description="Serum Albumin in g/dL (Normal: 3.5-5.0)",
    )
    albumin_and_globulin_ratio: Optional[float] = Field(
        1.0,
        ge=0.1,
        le=5.0,
        description="Albumin and Globulin ratio (A/G Ratio) (Normal: 0.8-2.0)",
    )


class KidneyDiseasePredictionInput(BaseModel):
    """Input features for Chronic Kidney Disease (CKD) prediction."""

    age: float = Field(
        ...,
        ge=1.0,
        le=125.0,
        description="Patient age in years",
    )
    blood_pressure: float = Field(
        ...,
        ge=40.0,
        le=260.0,
        description="Blood pressure in mm Hg (Normal: 70-90)",
    )
    specific_gravity: Optional[float] = Field(
        1.020,
        ge=1.000,
        le=1.040,
        description="Urine specific gravity (Normal: 1.010-1.025)",
    )
    albumin: Optional[float] = Field(
        0.0,
        ge=0.0,
        le=5.0,
        description="Urine albumin level (0 to 5 dipstick grade)",
    )
    sugar: Optional[float] = Field(
        0.0,
        ge=0.0,
        le=5.0,
        description="Urine glucose/sugar (0 to 5 dipstick grade)",
    )
    serum_creatinine: float = Field(
        ...,
        ge=0.1,
        le=25.0,
        description="Serum Creatinine in mg/dL (Normal: 0.6-1.2)",
    )
    blood_urea: Optional[float] = Field(
        30.0,
        ge=5.0,
        le=400.0,
        description="Blood Urea in mg/dL (Normal: 15-45)",
    )
    hemoglobin: Optional[float] = Field(
        13.5,
        ge=2.0,
        le=22.0,
        description="Hemoglobin in g/dL (Normal: 12.0-17.5)",
    )
    blood_glucose_random: Optional[float] = Field(
        100.0,
        ge=30.0,
        le=600.0,
        description="Random blood glucose in mg/dL",
    )
    sodium: Optional[float] = Field(
        140.0,
        ge=90.0,
        le=180.0,
        description="Serum Sodium in mEq/L (Normal: 135-145)",
    )
    potassium: Optional[float] = Field(
        4.2,
        ge=1.5,
        le=10.0,
        description="Serum Potassium in mEq/L (Normal: 3.5-5.0)",
    )
    packed_cell_volume: Optional[float] = Field(
        42.0,
        ge=10.0,
        le=65.0,
        description="Packed Cell Volume (PCV %) (Normal: 36-50)",
    )
    white_blood_cell_count: Optional[float] = Field(
        8000.0,
        ge=1000.0,
        le=35000.0,
        description="White Blood Cell count (cells/cumm) (Normal: 4000-11000)",
    )
    hypertension: Optional[int] = Field(
        0,
        ge=0,
        le=1,
        description="History of Hypertension (1=Yes, 0=No)",
    )
    diabetes_mellitus: Optional[int] = Field(
        0,
        ge=0,
        le=1,
        description="History of Diabetes Mellitus (1=Yes, 0=No)",
    )


# ── Standardized Output Model ───────────────────────────────────────────────────


class PredictionResponse(BaseModel):
    """
    Standardized Clinical AI Prediction Response.

    Conforms strictly to the required schema:
    {
      "prediction": "...",
      "confidence": ...,
      "explanation": ...
    }
    """

    prediction: str = Field(
        ...,
        description="Clinical diagnostic or risk prediction label (e.g. 'High Risk of Diabetes', 'Normal / No Finding')",
    )
    confidence: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Model confidence or calibrated probability score between 0.0 and 1.0",
    )
    explanation: dict[str, Any] = Field(
        ...,
        description="Explainability payload (SHAP feature attributions for tabular models, Grad-CAM activation heatmap for images)",
    )


class SupportedDiseasesResponse(BaseModel):
    """Information on supported disease models."""

    supported_diseases: list[str] = Field(
        ...,
        description="List of canonical disease identifiers",
    )
    endpoints: dict[str, str] = Field(
        ...,
        description="Path templates for prediction queries",
    )
    description: str = Field(
        ...,
        description="Service capabilities summary",
    )
