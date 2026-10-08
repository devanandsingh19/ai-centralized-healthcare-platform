"""
Diabetes risk prediction model with trained Scikit-Learn pipeline and SHAP explainability.

Trained on the Pima Indians Diabetes Dataset (NIDDK) with 80/20 train/test evaluation.
Uses authentic trained RandomForestClassifier and real TreeSHAP explanations.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Optional

import joblib
import pandas as pd
import shap

from app.schemas.ai.prediction import DiabetesPredictionInput, PredictionResponse
from app.services.prediction.tabular.explainability import (
    compute_tree_shap_explanations,
)

logger = logging.getLogger(__name__)
MODEL_PATH = Path(__file__).resolve().parents[4] / "models" / "diabetes" / "model.joblib"


class DiabetesPredictor:
    """Predictor for Type 2 Diabetes Mellitus risk using trained Scikit-Learn RandomForest and TreeSHAP."""

    DISEASE_NAME = "Diabetes"

    FEATURE_COLS = [
        "glucose",
        "bmi",
        "age",
        "blood_pressure",
        "insulin",
        "pregnancies",
        "skin_thickness",
        "diabetes_pedigree_function",
    ]

    BASELINES: dict[str, float] = {
        "glucose": 100.0,
        "bmi": 24.5,
        "age": 35.0,
        "blood_pressure": 80.0,
        "insulin": 85.0,
        "pregnancies": 1.0,
        "skin_thickness": 20.0,
        "diabetes_pedigree_function": 0.40,
    }

    FEATURE_LABELS: dict[str, str] = {
        "glucose": "Plasma Glucose (mg/dL)",
        "bmi": "Body Mass Index (kg/m²)",
        "age": "Patient Age (years)",
        "blood_pressure": "Diastolic Blood Pressure (mm Hg)",
        "insulin": "Serum Insulin (μU/mL)",
        "pregnancies": "Number of Pregnancies",
        "skin_thickness": "Skin Fold Thickness (mm)",
        "diabetes_pedigree_function": "Genetic Pedigree Score",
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
                logger.info("Loaded trained Diabetes model and initialized TreeExplainer from %s", MODEL_PATH)
            except Exception as exc:
                logger.warning("Failed to load Diabetes model: %s", exc)

    def predict(self, input_data: DiabetesPredictionInput) -> PredictionResponse:
        """Run real inference on trained Scikit-Learn model and compute TreeSHAP explanation."""
        raw_dict = input_data.model_dump(exclude_none=True)

        features: dict[str, float] = {}
        for feat in self.FEATURE_COLS:
            if feat in raw_dict and raw_dict[feat] is not None:
                features[feat] = float(raw_dict[feat])
            else:
                features[feat] = self.BASELINES.get(feat, 0.0)

        if self.model is None:
            raise RuntimeError("Diabetes prediction model artifact is not loaded.")

        # Build DataFrame with exact feature columns in trained order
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
            prediction_label = "High Risk of Diabetes (Positive)"
            confidence = round(prob, 4)
        else:
            prediction_label = "Low Risk of Diabetes (Negative)"
            confidence = round(1.0 - prob, 4)

        return PredictionResponse(
            prediction=prediction_label,
            confidence=confidence,
            explanation=explanation,
        )
