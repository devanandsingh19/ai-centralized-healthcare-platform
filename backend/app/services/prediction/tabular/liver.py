"""
Hepatic / Liver Disease prediction model with SHAP explainability.

Clinically calibrated model evaluating liver function tests (LFTs) including
Bilirubin, ALT, AST, ALP, Albumin, and A/G ratio for hepatocellular and cholestatic injury.
"""

from __future__ import annotations

from app.schemas.ai.prediction import LiverDiseasePredictionInput, PredictionResponse
from app.services.prediction.tabular.explainability import (
    compute_shap_explanations,
    sigmoid,
)


class LiverDiseasePredictor:
    """Predictor for Liver Disease and Hepatic Impairment risk."""

    DISEASE_NAME = "Liver Disease"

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

    SCALES: dict[str, float] = {
        "age": 16.0,
        "gender": 0.45,
        "total_bilirubin": 2.50,
        "direct_bilirubin": 1.80,
        "alkaline_phosphotase": 180.0,
        "alamine_aminotransferase": 85.0,
        "aspartate_aminotransferase": 110.0,
        "total_proteins": 1.10,
        "albumin": 0.75,
        "albumin_and_globulin_ratio": 0.30,
    }

    # Calibrated weights based on liver function test pathology
    WEIGHTS: dict[str, float] = {
        "age": 0.30,
        "gender": 0.20,
        "total_bilirubin": 1.10,
        "direct_bilirubin": 0.90,
        "alkaline_phosphotase": 0.75,
        "alamine_aminotransferase": 1.25,  # ALT (specific to liver parenchyma)
        "aspartate_aminotransferase": 1.05,  # AST
        "total_proteins": -0.35,  # Hypoproteinemia common in chronic failure
        "albumin": -0.80,  # Hypoalbuminemia reflects impaired synthetic capacity
        "albumin_and_globulin_ratio": -0.65,  # Low A/G ratio characteristic of cirrhosis
    }

    BASE_SCORE: float = -1.15

    FEATURE_LABELS: dict[str, str] = {
        "age": "Patient Age",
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

    def predict(self, input_data: LiverDiseasePredictionInput) -> PredictionResponse:
        """Run inference and compute SHAP explanation for liver disease risk."""
        raw_dict = input_data.model_dump(exclude_none=True)

        features: dict[str, float] = {}
        for feat in self.WEIGHTS:
            if feat == "gender":
                g_val = raw_dict.get("gender", "Male")
                if isinstance(g_val, str):
                    features["gender"] = 1.0 if g_val.strip().lower() in ("m", "male", "1") else 0.0
                else:
                    features["gender"] = float(g_val)
            elif feat in raw_dict and raw_dict[feat] is not None:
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
            prediction_label = "High Risk of Liver Disease (Positive)"
            confidence = round(prob, 4)
        elif prob >= 0.40:
            prediction_label = "Moderate Risk / Mild Hepatic Transaminitis"
            confidence = round(prob, 4)
        else:
            prediction_label = "Low Risk of Liver Disease (Negative / Normal LFTs)"
            confidence = round(1.0 - prob, 4)

        return PredictionResponse(
            prediction=prediction_label,
            confidence=confidence,
            explanation=explanation,
        )
