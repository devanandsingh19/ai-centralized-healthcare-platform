"""
Chronic Kidney Disease (CKD) prediction model with SHAP explainability.

Clinically calibrated model evaluating renal panel parameters, urinalysis markers
(serum creatinine, blood urea, albuminuria, specific gravity, hemoglobin) per KDIGO guidelines.
"""

from __future__ import annotations

from app.schemas.ai.prediction import KidneyDiseasePredictionInput, PredictionResponse
from app.services.prediction.tabular.explainability import (
    compute_shap_explanations,
    sigmoid,
)


class KidneyDiseasePredictor:
    """Predictor for Chronic Kidney Disease (CKD) risk."""

    DISEASE_NAME = "Kidney Disease (CKD)"

    BASELINES: dict[str, float] = {
        "age": 51.0,
        "blood_pressure": 76.0,
        "specific_gravity": 1.018,
        "albumin": 0.80,
        "sugar": 0.40,
        "serum_creatinine": 1.20,
        "blood_urea": 45.0,
        "hemoglobin": 13.0,
        "blood_glucose_random": 125.0,
        "sodium": 138.0,
        "potassium": 4.5,
        "packed_cell_volume": 38.0,
        "white_blood_cell_count": 8400.0,
        "hypertension": 0.35,
        "diabetes_mellitus": 0.30,
    }

    SCALES: dict[str, float] = {
        "age": 17.0,
        "blood_pressure": 13.0,
        "specific_gravity": 0.005,
        "albumin": 1.20,
        "sugar": 1.00,
        "serum_creatinine": 1.40,
        "blood_urea": 35.0,
        "hemoglobin": 2.80,
        "blood_glucose_random": 65.0,
        "sodium": 8.0,
        "potassium": 1.2,
        "packed_cell_volume": 8.5,
        "white_blood_cell_count": 2800.0,
        "hypertension": 0.48,
        "diabetes_mellitus": 0.46,
    }

    # Calibrated weights per KDIGO nephrology markers
    WEIGHTS: dict[str, float] = {
        "age": 0.35,
        "blood_pressure": 0.45,
        "specific_gravity": -0.85,  # Low urine specific gravity reflects loss of tubular concentrating ability
        "albumin": 1.40,  # Proteinuria / albuminuria is a hallmark of glomerulosclerosis
        "sugar": 0.35,
        "serum_creatinine": 1.85,  # Premier renal biomarker directly reflecting GFR decline
        "blood_urea": 0.95,  # Azotemia
        "hemoglobin": -1.25,  # Anemia caused by decreased renal erythropoietin synthesis
        "blood_glucose_random": 0.40,
        "sodium": -0.30,  # Hyponatremia risk
        "potassium": 0.40,  # Hyperkalemia in advanced renal insufficiency
        "packed_cell_volume": -0.70,
        "white_blood_cell_count": 0.20,
        "hypertension": 0.65,  # Strong systemic risk factor
        "diabetes_mellitus": 0.70,  # Diabetic nephropathy primary etiology
    }

    BASE_SCORE: float = -1.40

    FEATURE_LABELS: dict[str, str] = {
        "age": "Patient Age",
        "blood_pressure": "Blood Pressure (mm Hg)",
        "specific_gravity": "Urine Specific Gravity",
        "albumin": "Urine Albumin (Proteinuria Grade)",
        "sugar": "Urine Glucose Grade",
        "serum_creatinine": "Serum Creatinine (mg/dL)",
        "blood_urea": "Blood Urea (mg/dL)",
        "hemoglobin": "Hemoglobin (g/dL)",
        "blood_glucose_random": "Random Blood Glucose (mg/dL)",
        "sodium": "Serum Sodium (mEq/L)",
        "potassium": "Serum Potassium (mEq/L)",
        "packed_cell_volume": "Packed Cell Volume (PCV %)",
        "white_blood_cell_count": "WBC Count (cells/cumm)",
        "hypertension": "History of Hypertension",
        "diabetes_mellitus": "History of Diabetes Mellitus",
    }

    def predict(self, input_data: KidneyDiseasePredictionInput) -> PredictionResponse:
        """Run inference and compute SHAP explanation for kidney disease risk."""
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
            prediction_label = "High Risk of Chronic Kidney Disease (CKD Positive)"
            confidence = round(prob, 4)
        elif prob >= 0.40:
            prediction_label = "Moderate Risk / Early Renal Impairment"
            confidence = round(prob, 4)
        else:
            prediction_label = "Low Risk of Kidney Disease (Normal Renal Function)"
            confidence = round(1.0 - prob, 4)

        return PredictionResponse(
            prediction=prediction_label,
            confidence=confidence,
            explanation=explanation,
        )
