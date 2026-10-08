"""
Cardiovascular / Heart Disease prediction model with trained Scikit-Learn pipeline and SHAP explainability.

Trained on the UCI Cleveland Heart Disease Dataset with 80/20 train/test evaluation.
Uses authentic trained GradientBoostingClassifier and real TreeSHAP explanations.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Optional

import joblib
import pandas as pd
import shap

from app.schemas.ai.prediction import HeartDiseasePredictionInput, PredictionResponse
from app.services.prediction.tabular.explainability import (
    compute_tree_shap_explanations,
)

logger = logging.getLogger(__name__)
MODEL_PATH = Path(__file__).resolve().parents[4] / "models" / "heart" / "model.joblib"


class HeartDiseasePredictor:
    """Predictor for Coronary Artery / Cardiovascular Disease risk using trained GradientBoostingClassifier and TreeSHAP."""

    DISEASE_NAME = "Heart Disease"

    FEATURE_COLS = [
        "age",
        "sex",
        "chest_pain_type",
        "resting_bp",
        "cholesterol",
        "fasting_bs",
        "resting_ecg",
        "max_hr",
        "exercise_angina",
        "oldpeak",
        "st_slope",
    ]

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

    FEATURE_LABELS: dict[str, str] = {
        "age": "Patient Age (years)",
        "sex": "Biological Sex (Male=1, Female=0)",
        "chest_pain_type": "Chest Pain Severity Type",
        "resting_bp": "Resting Blood Pressure (mm Hg)",
        "cholesterol": "Serum Cholesterol (mg/dL)",
        "fasting_bs": "Fasting Blood Sugar > 120 mg/dL",
        "resting_ecg": "Resting ECG Abnormality",
        "max_hr": "Maximum Heart Rate Achieved (bpm)",
        "exercise_angina": "Exercise-Induced Angina",
        "oldpeak": "ST Depression (Oldpeak)",
        "st_slope": "ST Segment Slope",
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
                logger.info("Loaded trained Heart Disease model and initialized TreeExplainer from %s", MODEL_PATH)
            except Exception as exc:
                logger.warning("Failed to load Heart model: %s", exc)

    def predict(self, input_data: HeartDiseasePredictionInput) -> PredictionResponse:
        """Run real inference on trained Scikit-Learn model and compute TreeSHAP explanation."""
        raw_dict = input_data.model_dump(exclude_none=True)

        features: dict[str, float] = {}
        for feat in self.FEATURE_COLS:
            if feat in raw_dict and raw_dict[feat] is not None:
                features[feat] = float(raw_dict[feat])
            else:
                features[feat] = self.BASELINES.get(feat, 0.0)

        if self.model is None:
            raise RuntimeError("Heart Disease prediction model artifact is not loaded.")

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
            prediction_label = "High Risk of Coronary Heart Disease (Positive)"
            confidence = round(prob, 4)
        else:
            prediction_label = "Low Risk of Coronary Heart Disease (Negative)"
            confidence = round(1.0 - prob, 4)

        return PredictionResponse(
            prediction=prediction_label,
            confidence=confidence,
            explanation=explanation,
        )
