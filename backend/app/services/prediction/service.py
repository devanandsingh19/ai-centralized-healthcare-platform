"""
Unified Disease Prediction Service.

Coordinates tabular clinical models (Diabetes, Heart Disease, Liver Disease, Kidney Disease)
and medical image analysis with standardized outputs and explainability.
"""

from __future__ import annotations

import logging
from typing import Any

from pydantic import ValidationError

from app.schemas.ai.prediction import (
    DiabetesPredictionInput,
    HeartDiseasePredictionInput,
    KidneyDiseasePredictionInput,
    LiverDiseasePredictionInput,
    PredictionResponse,
    SupportedDisease,
)
from app.services.prediction.imaging.service import (
    ImagePredictionService,
    get_image_prediction_service,
)
from app.services.prediction.tabular.diabetes import DiabetesPredictor
from app.services.prediction.tabular.heart import HeartDiseasePredictor
from app.services.prediction.tabular.kidney import KidneyDiseasePredictor
from app.services.prediction.tabular.liver import LiverDiseasePredictor

logger = logging.getLogger(__name__)


class DiseasePredictionService:
    """Unified service for clinical disease and medical image risk predictions."""

    DISEASE_ALIASES: dict[str, SupportedDisease] = {
        "diabetes": SupportedDisease.DIABETES,
        "type2_diabetes": SupportedDisease.DIABETES,
        "t2d": SupportedDisease.DIABETES,
        "heart": SupportedDisease.HEART,
        "heart_disease": SupportedDisease.HEART,
        "heart-disease": SupportedDisease.HEART,
        "cardiovascular": SupportedDisease.HEART,
        "cad": SupportedDisease.HEART,
        "liver": SupportedDisease.LIVER,
        "liver_disease": SupportedDisease.LIVER,
        "liver-disease": SupportedDisease.LIVER,
        "hepatic": SupportedDisease.LIVER,
        "kidney": SupportedDisease.KIDNEY,
        "kidney_disease": SupportedDisease.KIDNEY,
        "kidney-disease": SupportedDisease.KIDNEY,
        "ckd": SupportedDisease.KIDNEY,
        "renal": SupportedDisease.KIDNEY,
    }

    def __init__(self) -> None:
        self.diabetes_predictor = DiabetesPredictor()
        self.heart_predictor = HeartDiseasePredictor()
        self.liver_predictor = LiverDiseasePredictor()
        self.kidney_predictor = KidneyDiseasePredictor()
        self.image_service: ImagePredictionService = get_image_prediction_service()

    def normalize_disease_name(self, disease: str) -> SupportedDisease:
        """Resolve disease string or alias to canonical SupportedDisease enum."""
        clean_name = disease.strip().lower()
        if clean_name in self.DISEASE_ALIASES:
            return self.DISEASE_ALIASES[clean_name]
        try:
            return SupportedDisease(clean_name)
        except ValueError:
            valid_list = sorted({d.value for d in SupportedDisease})
            raise ValueError(
                f"Unsupported disease '{disease}'. Supported targets are: {', '.join(valid_list)}."
            ) from None

    def get_supported_diseases(self) -> list[str]:
        """Return list of supported tabular disease identifiers."""
        return [d.value for d in SupportedDisease]

    def predict_disease(
        self,
        disease: str,
        payload: dict[str, Any],
    ) -> PredictionResponse:
        """
        Validate input payload and execute prediction for requested disease.

        Args:
            disease: Target disease name or alias
            payload: Raw dictionary of input patient biomarkers

        Returns:
            Standardized PredictionResponse (prediction, confidence, explanation)
        """
        target = self.normalize_disease_name(disease)

        try:
            if target == SupportedDisease.DIABETES:
                model_input = DiabetesPredictionInput.model_validate(payload)
                return self.diabetes_predictor.predict(model_input)

            elif target == SupportedDisease.HEART:
                model_input = HeartDiseasePredictionInput.model_validate(payload)
                return self.heart_predictor.predict(model_input)

            elif target == SupportedDisease.LIVER:
                model_input = LiverDiseasePredictionInput.model_validate(payload)
                return self.liver_predictor.predict(model_input)

            elif target == SupportedDisease.KIDNEY:
                model_input = KidneyDiseasePredictionInput.model_validate(payload)
                return self.kidney_predictor.predict(model_input)

            else:
                raise ValueError(f"No predictor registered for disease target '{target.value}'.")

        except ValidationError as exc:
            # Re-raise so caller or router can map to HTTP 422
            raise exc

    def predict_image(
        self,
        image_bytes: bytes,
        filename: str = "upload.png",
    ) -> PredictionResponse:
        """Execute radiograph inference and Grad-CAM explainability."""
        return self.image_service.predict_image(image_bytes=image_bytes, filename=filename)


_prediction_service_instance: DiseasePredictionService | None = None


def get_disease_prediction_service() -> DiseasePredictionService:
    """Retrieve singleton instance of DiseasePredictionService."""
    global _prediction_service_instance
    if _prediction_service_instance is None:
        _prediction_service_instance = DiseasePredictionService()
    return _prediction_service_instance
