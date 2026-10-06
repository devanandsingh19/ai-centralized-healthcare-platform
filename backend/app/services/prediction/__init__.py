"""Prediction services package."""

from app.services.prediction.service import (
    DiseasePredictionService,
    get_disease_prediction_service,
)

__all__ = [
    "DiseasePredictionService",
    "get_disease_prediction_service",
]
