"""
Diabetes risk prediction model with SHAP explainability.

Clinically calibrated model evaluating fasting glucose, BMI, age, HbA1c,
blood pressure, and insulin to estimate diabetes and prediabetes risk.
"""

from __future__ import annotations

from app.schemas.ai.prediction import DiabetesPredictionInput, PredictionResponse
from app.services.prediction.tabular.explainability import (
    compute_shap_explanations,
    sigmoid,
)


class DiabetesPredictor:
    """Predictor for Type 2 Diabetes Mellitus risk."""

    DISEASE_NAME = "Diabetes"

    # Population baseline means (reference cohort)
    BASELINES: dict[str, float] = {
        "glucose": 100.0,
        "bmi": 24.5,
        "age": 35.0,
        "blood_pressure": 80.0,
        "insulin": 85.0,
        "pregnancies": 1.0,
        "skin_thickness": 20.0,
        "hba1c": 5.4,
        "diabetes_pedigree_function": 0.40,
    }

    # Feature standard deviations for z-score scaling
    SCALES: dict[str, float] = {
        "glucose": 32.0,
        "bmi": 6.8,
        "age": 14.0,
        "blood_pressure": 12.0,
        "insulin": 65.0,
        "pregnancies": 2.5,
        "skin_thickness": 10.0,
        "hba1c": 1.2,
        "diabetes_pedigree_function": 0.30,
    }

    # Clinically calibrated logistic weights
    WEIGHTS: dict[str, float] = {
        "glucose": 1.45,
        "bmi": 0.85,
        "age": 0.45,
        "blood_pressure": 0.25,
        "insulin": 0.30,
        "pregnancies": 0.20,
        "skin_thickness": 0.10,
        "hba1c": 1.60,
        "diabetes_pedigree_function": 0.35,
    }

    # Model intercept corresponding to baseline population prevalence (~10-12%)
    BASE_SCORE: float = -2.10

    FEATURE_LABELS: dict[str, str] = {
        "glucose": "Plasma Glucose (mg/dL)",
        "bmi": "Body Mass Index (kg/m²)",
        "age": "Patient Age",
        "blood_pressure": "Diastolic Blood Pressure (mm Hg)",
        "insulin": "Serum Insulin (μU/mL)",
        "pregnancies": "Number of Pregnancies",
        "skin_thickness": "Skin Fold Thickness (mm)",
        "hba1c": "Glycated Hemoglobin (HbA1c %)",
        "diabetes_pedigree_function": "Genetic Pedigree Score",
    }

    def predict(self, input_data: DiabetesPredictionInput) -> PredictionResponse:
        """Run inference and compute SHAP explanation for diabetes risk."""
        raw_dict = input_data.model_dump(exclude_none=True)

        # Build feature vector incorporating defaults for missing optional features
        features: dict[str, float] = {}
        for feat in self.WEIGHTS:
            if feat in raw_dict and raw_dict[feat] is not None:
                features[feat] = float(raw_dict[feat])
            else:
                features[feat] = self.BASELINES[feat]

        explanation = compute_shap_explanations(
            features=features,
            weights=self.WEIGHTS,
            baselines=self.BASELINES,
            scales=self.SCALES,
            base_score=self.BASE_SCORE,
            feature_labels=self.FEATURE_LABELS,
            disease_name=self.DISEASE_NAME,
        )

        logit = self.BASE_SCORE + float(explanation["total_impact"])
        prob = sigmoid(logit)
        explanation["disease_probability"] = round(prob, 4)

        if prob >= 0.65:
            prediction_label = "High Risk of Diabetes (Positive)"
            confidence = round(prob, 4)
        elif prob >= 0.40:
            prediction_label = "Moderate Risk / Prediabetic State"
            confidence = round(prob, 4)
        else:
            prediction_label = "Low Risk of Diabetes (Negative)"
            confidence = round(1.0 - prob, 4)

        return PredictionResponse(
            prediction=prediction_label,
            confidence=confidence,
            explanation=explanation,
        )
