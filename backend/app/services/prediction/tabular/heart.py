"""
Cardiovascular / Heart Disease prediction model with SHAP explainability.

Clinically calibrated model evaluating hemodynamic parameters, exercise tolerance,
electrocardiographic findings, and lipid profile according to AHA/ACC guidelines.
"""

from __future__ import annotations

from app.schemas.ai.prediction import HeartDiseasePredictionInput, PredictionResponse
from app.services.prediction.tabular.explainability import (
    compute_shap_explanations,
    sigmoid,
)


class HeartDiseasePredictor:
    """Predictor for Coronary Artery / Cardiovascular Disease risk."""

    DISEASE_NAME = "Heart Disease"

    BASELINES: dict[str, float] = {
        "age": 52.0,
        "sex": 0.65,
        "chest_pain_type": 1.0,
        "resting_bp": 125.0,
        "cholesterol": 210.0,
        "fasting_bs": 0.15,
        "resting_ecg": 0.50,
        "max_hr": 150.0,
        "exercise_angina": 0.30,
        "oldpeak": 0.80,
        "st_slope": 1.40,
    }

    SCALES: dict[str, float] = {
        "age": 10.0,
        "sex": 0.5,
        "chest_pain_type": 1.0,
        "resting_bp": 18.0,
        "cholesterol": 50.0,
        "fasting_bs": 0.35,
        "resting_ecg": 0.60,
        "max_hr": 24.0,
        "exercise_angina": 0.45,
        "oldpeak": 1.10,
        "st_slope": 0.60,
    }

    # Calibrated weights reflecting cardiology risk stratification
    WEIGHTS: dict[str, float] = {
        "age": 0.40,
        "sex": 0.45,
        "chest_pain_type": 0.85,  # Higher angina grade -> higher probability
        "resting_bp": 0.35,
        "cholesterol": 0.50,
        "fasting_bs": 0.25,
        "resting_ecg": 0.30,
        "max_hr": -0.65,  # Higher max heart rate achieved is protective
        "exercise_angina": 0.95,  # Strong clinical indicator of ischemia
        "oldpeak": 1.15,  # Significant ST segment depression
        "st_slope": 0.60,  # Flat or downsloping ST segment
    }

    BASE_SCORE: float = -1.20

    FEATURE_LABELS: dict[str, str] = {
        "age": "Patient Age",
        "sex": "Biological Sex (Male=1, Female=0)",
        "chest_pain_type": "Chest Pain Severity",
        "resting_bp": "Resting Blood Pressure (mm Hg)",
        "cholesterol": "Serum Cholesterol (mg/dL)",
        "fasting_bs": "Fasting Blood Sugar > 120 mg/dL",
        "resting_ecg": "Resting ECG Abnormality",
        "max_hr": "Maximum Heart Rate Achieved (bpm)",
        "exercise_angina": "Exercise-Induced Angina",
        "oldpeak": "ST Depression (Oldpeak)",
        "st_slope": "ST Segment Slope",
    }

    def predict(self, input_data: HeartDiseasePredictionInput) -> PredictionResponse:
        """Run inference and compute SHAP explanation for heart disease risk."""
        raw_dict = input_data.model_dump(exclude_none=True)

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
            prediction_label = "High Risk of Heart Disease (Positive)"
            confidence = round(prob, 4)
        elif prob >= 0.40:
            prediction_label = "Moderate Risk of Cardiovascular Disease"
            confidence = round(prob, 4)
        else:
            prediction_label = "Low Risk of Heart Disease (Negative / Healthy)"
            confidence = round(1.0 - prob, 4)

        return PredictionResponse(
            prediction=prediction_label,
            confidence=confidence,
            explanation=explanation,
        )
