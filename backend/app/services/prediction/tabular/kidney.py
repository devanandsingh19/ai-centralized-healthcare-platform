"""
Chronic Kidney Disease (CKD) prediction model with trained Scikit-Learn pipeline and SHAP explainability.

Trained on the UCI Chronic Kidney Disease Dataset (OpenML #42972) with 80/20 train/test evaluation.
Uses authentic trained RandomForestClassifier and real TreeSHAP explanations.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Optional

import joblib
import pandas as pd
import shap

from app.schemas.ai.prediction import KidneyDiseasePredictionInput, PredictionResponse
from app.services.prediction.tabular.explainability import (
    compute_tree_shap_explanations,
)

logger = logging.getLogger(__name__)
MODEL_PATH = Path(__file__).resolve().parents[4] / "models" / "kidney" / "model.joblib"


class KidneyDiseasePredictor:
    """Predictor for Chronic Kidney Disease (CKD) risk using trained RandomForestClassifier and TreeSHAP."""

    DISEASE_NAME = "Kidney Disease (CKD)"

    FEATURE_COLS = [
        "age",
        "blood_pressure",
        "specific_gravity",
        "albumin",
        "sugar",
        "serum_creatinine",
        "blood_urea",
        "hemoglobin",
        "blood_glucose_random",
        "sodium",
        "potassium",
        "packed_cell_volume",
        "hypertension",
        "diabetes_mellitus",
    ]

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
        "hypertension": 0.37,
        "diabetes_mellitus": 0.46,
    }

    FEATURE_LABELS: dict[str, str] = {
        "age": "Patient Age (years)",
        "blood_pressure": "Blood Pressure (mm Hg)",
        "specific_gravity": "Urine Specific Gravity",
        "albumin": "Urine Albumin (Proteinuria Grade 0-5)",
        "sugar": "Urine Glucose Grade (0-5)",
        "serum_creatinine": "Serum Creatinine (mg/dL)",
        "blood_urea": "Blood Urea Nitrogen (mg/dL)",
        "hemoglobin": "Hemoglobin (g/dL)",
        "blood_glucose_random": "Random Blood Glucose (mg/dL)",
        "sodium": "Serum Sodium (mEq/L)",
        "potassium": "Serum Potassium (mEq/L)",
        "packed_cell_volume": "Packed Cell Volume (PCV %)",
        "hypertension": "History of Hypertension (1=Yes, 0=No)",
        "diabetes_mellitus": "History of Diabetes Mellitus (1=Yes, 0=No)",
    }

    def __init__(self) -> None:
        self.model = None
        self.clf = None
        self.imputer = None
        self.scaler = None
        self.explainer: Optional[shap.TreeExplainer] = None

        if MODEL_PATH.exists():
            try:
                self.model = joblib.load(MODEL_PATH)
                self.clf = self.model.named_steps.get("classifier")
                self.imputer = self.model.named_steps.get("imputer")
                self.scaler = self.model.named_steps.get("scaler")
                if self.clf is not None:
                    self.explainer = shap.TreeExplainer(self.clf)
                logger.info("Loaded trained Kidney Disease model and initialized TreeExplainer from %s", MODEL_PATH)
            except Exception as exc:
                logger.warning("Failed to load Kidney model: %s", exc)

    def predict(self, input_data: KidneyDiseasePredictionInput) -> PredictionResponse:
        """Run real inference on trained Scikit-Learn model and compute TreeSHAP explanation."""
        raw_dict = input_data.model_dump(exclude_none=True)

        features: dict[str, float] = {}
        for feat in self.FEATURE_COLS:
            if feat in raw_dict and raw_dict[feat] is not None:
                features[feat] = float(raw_dict[feat])
            else:
                features[feat] = self.BASELINES.get(feat, 0.0)

        if self.model is None:
            raise RuntimeError("Kidney Disease prediction model artifact is not loaded.")

        df = pd.DataFrame([{col: features[col] for col in self.FEATURE_COLS}])

        # Real model inference
        prob = float(self.model.predict_proba(df[self.FEATURE_COLS])[0, 1])

        # Preprocess features for TreeSHAP
        X_imp = self.imputer.transform(df[self.FEATURE_COLS]) if self.imputer else df[self.FEATURE_COLS].values
        X_trans = self.scaler.transform(X_imp) if self.scaler else X_imp

        # Compute authentic TreeSHAP feature attributions
        explanation = compute_tree_shap_explanations(
            explainer=self.explainer,
            X_transformed=X_trans,
            features=features,
            feature_cols=self.FEATURE_COLS,
            feature_labels=self.FEATURE_LABELS,
            disease_name=self.DISEASE_NAME,
            disease_probability=prob,
        )

        if prob >= 0.50:
            prediction_label = "High Risk of Chronic Kidney Disease (CKD Positive)"
            confidence = round(prob, 4)
        else:
            prediction_label = "Low Risk of Chronic Kidney Disease (CKD Negative)"
            confidence = round(1.0 - prob, 4)

        return PredictionResponse(
            prediction=prediction_label,
            confidence=confidence,
            explanation=explanation,
        )
