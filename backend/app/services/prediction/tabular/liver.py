"""
Hepatic / Liver Disease prediction model with trained Scikit-Learn pipeline and SHAP explainability.

Trained on the Indian Liver Patient Dataset (ILPD via OpenML #1480) with 80/20 train/test evaluation.
Uses authentic trained RandomForestClassifier and real TreeSHAP explanations.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Optional

import joblib
import pandas as pd
import shap

from app.schemas.ai.prediction import LiverDiseasePredictionInput, PredictionResponse
from app.services.prediction.tabular.explainability import (
    compute_tree_shap_explanations,
)

logger = logging.getLogger(__name__)
MODEL_PATH = Path(__file__).resolve().parents[4] / "models" / "liver" / "model.joblib"


class LiverDiseasePredictor:
    """Predictor for Liver Disease and Hepatic Impairment risk using trained RandomForestClassifier and TreeSHAP."""

    DISEASE_NAME = "Liver Disease"

    FEATURE_COLS = [
        "age",
        "gender",
        "total_bilirubin",
        "direct_bilirubin",
        "alkaline_phosphotase",
        "alamine_aminotransferase",
        "aspartate_aminotransferase",
        "total_proteins",
        "albumin",
        "albumin_and_globulin_ratio",
    ]

    BASELINES: dict[str, float] = {
        "age": 44.0,
        "gender": 0.75,
        "total_bilirubin": 1.20,
        "direct_bilirubin": 0.40,
        "alkaline_phosphotase": 220.0,
        "alamine_aminotransferase": 45.0,
        "aspartate_aminotransferase": 50.0,
        "total_proteins": 6.60,
        "albumin": 3.40,
        "albumin_and_globulin_ratio": 1.05,
    }

    FEATURE_LABELS: dict[str, str] = {
        "age": "Patient Age (years)",
        "gender": "Patient Gender (Male=1, Female=0)",
        "total_bilirubin": "Total Bilirubin (mg/dL)",
        "direct_bilirubin": "Direct Bilirubin (mg/dL)",
        "alkaline_phosphotase": "Alkaline Phosphatase ALP (IU/L)",
        "alamine_aminotransferase": "ALT / SGPT (IU/L)",
        "aspartate_aminotransferase": "AST / SGOT (IU/L)",
        "total_proteins": "Total Serum Proteins (g/dL)",
        "albumin": "Serum Albumin (g/dL)",
        "albumin_and_globulin_ratio": "Albumin/Globulin (A/G) Ratio",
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
                logger.info("Loaded trained Liver Disease model and initialized TreeExplainer from %s", MODEL_PATH)
            except Exception as exc:
                logger.warning("Failed to load Liver model: %s", exc)

    def predict(self, input_data: LiverDiseasePredictionInput) -> PredictionResponse:
        """Run real inference on trained Scikit-Learn model and compute TreeSHAP explanation."""
        raw_dict = input_data.model_dump(exclude_none=True)

        features: dict[str, float] = {}
        for feat in self.FEATURE_COLS:
            if feat in raw_dict and raw_dict[feat] is not None:
                if feat == "gender" and isinstance(raw_dict[feat], str):
                    features[feat] = 1.0 if raw_dict[feat].lower() in ("m", "male", "1") else 0.0
                else:
                    features[feat] = float(raw_dict[feat])
            else:
                features[feat] = self.BASELINES.get(feat, 0.0)

        if self.model is None:
            raise RuntimeError("Liver Disease prediction model artifact is not loaded.")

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
            prediction_label = "High Risk of Hepatic / Liver Disease (Positive)"
            confidence = round(prob, 4)
        else:
            prediction_label = "Low Risk of Hepatic / Liver Disease (Negative)"
            confidence = round(1.0 - prob, 4)

        return PredictionResponse(
            prediction=prediction_label,
            confidence=confidence,
            explanation=explanation,
        )
