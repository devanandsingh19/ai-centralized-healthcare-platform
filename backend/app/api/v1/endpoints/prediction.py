"""
Clinical AI Disease and Medical Imaging Prediction REST API Endpoints.

Provides standardized prediction endpoints:
- POST /predict/{disease} (Diabetes, Heart Disease, Liver Disease, Kidney Disease)
- POST /predict/image (Radiology / Chest X-Ray analysis with Grad-CAM explainability)
- GET  /predict/supported (List available models)
"""

from __future__ import annotations

import logging
from typing import Annotated, Any, Optional

from fastapi import (
    APIRouter,
    Body,
    Depends,
    File,
    HTTPException,
    Request,
    UploadFile,
    status,
)
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import ValidationError

from app.schemas.ai.prediction import (
    DiabetesPredictionInput,
    HeartDiseasePredictionInput,
    KidneyDiseasePredictionInput,
    LiverDiseasePredictionInput,
    PredictionResponse,
    SupportedDiseasesResponse,
)
from app.services.prediction.service import (
    get_disease_prediction_service,
)

logger = logging.getLogger(__name__)

optional_bearer = HTTPBearer(auto_error=False)

router = APIRouter(prefix="/predict", tags=["Clinical AI Predictions & Explainability"])


# ── 1. Service Metadata & Discovery ─────────────────────────────────────────────


@router.get(
    "/supported",
    response_model=SupportedDiseasesResponse,
    status_code=status.HTTP_200_OK,
    summary="List supported disease prediction models",
    description="Returns available tabular disease prediction models, endpoints, and input capabilities.",
)
async def list_supported_diseases() -> SupportedDiseasesResponse:
    """Return catalog of available prediction models."""
    service = get_disease_prediction_service()
    diseases = service.get_supported_diseases()
    return SupportedDiseasesResponse(
        supported_diseases=diseases,
        endpoints={
            "tabular": "/predict/{disease}",
            "image": "/predict/image",
        },
        description=(
            "Standardized clinical AI inference engine supporting Tabular models "
            "(Diabetes, Heart Disease, Liver Disease, Kidney Disease) with SHAP feature "
            "attributions, and Medical Imaging models with Grad-CAM activation mapping."
        ),
    )


# ── 2. Medical Image Prediction with Grad-CAM ───────────────────────────────────


@router.post(
    "/image",
    response_model=PredictionResponse,
    status_code=status.HTTP_200_OK,
    summary="Medical radiograph classification with Grad-CAM",
    description=(
        "Performs deep learning inference on uploaded medical images (e.g. Chest X-Ray) "
        "and generates Grad-CAM explainability heatmaps, salient region coordinates, and base64 overlays."
    ),
)
async def predict_image(
    file: Annotated[UploadFile, File(description="Medical image file (JPEG, PNG, TIFF, etc.)")],
    request: Request,
    auth: Annotated[Optional[HTTPAuthorizationCredentials], Depends(optional_bearer)] = None,
) -> PredictionResponse:
    """Classify uploaded radiograph and return prediction, confidence, and Grad-CAM explanation."""
    if not file or not file.filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Valid image file must be uploaded.",
        )

    service = get_disease_prediction_service()

    content = await file.read()
    if not content:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty.",
        )

    try:
        return service.predict_image(image_bytes=content, filename=file.filename)

    except HTTPException:
        raise
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    except Exception as exc:
        logger.exception("Unexpected error during image prediction: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Image prediction failed: {exc}",
        ) from exc


# ── 3. Dedicated Typed Routes (OpenAPI Schema Helpers) ─────────────────────────


@router.post(
    "/diabetes",
    response_model=PredictionResponse,
    status_code=status.HTTP_200_OK,
    summary="Predict Diabetes Mellitus risk (Typed)",
    description="Accepts structured clinical features for Diabetes prediction with SHAP explanations.",
)
async def predict_diabetes_typed(
    payload: DiabetesPredictionInput,
) -> PredictionResponse:
    """Predict diabetes risk from typed schema."""
    service = get_disease_prediction_service()
    return service.diabetes_predictor.predict(payload)


@router.post(
    "/heart",
    response_model=PredictionResponse,
    status_code=status.HTTP_200_OK,
    summary="Predict Heart / Cardiovascular Disease risk (Typed)",
    description="Accepts structured hemodynamic features for Heart disease prediction with SHAP explanations.",
)
async def predict_heart_typed(
    payload: HeartDiseasePredictionInput,
) -> PredictionResponse:
    """Predict heart disease risk from typed schema."""
    service = get_disease_prediction_service()
    return service.heart_predictor.predict(payload)


@router.post(
    "/liver",
    response_model=PredictionResponse,
    status_code=status.HTTP_200_OK,
    summary="Predict Liver Disease risk (Typed)",
    description="Accepts hepatic panel / LFT biomarkers for Liver disease prediction with SHAP explanations.",
)
async def predict_liver_typed(
    payload: LiverDiseasePredictionInput,
) -> PredictionResponse:
    """Predict liver disease risk from typed schema."""
    service = get_disease_prediction_service()
    return service.liver_predictor.predict(payload)


@router.post(
    "/kidney",
    response_model=PredictionResponse,
    status_code=status.HTTP_200_OK,
    summary="Predict Chronic Kidney Disease risk (Typed)",
    description="Accepts renal markers and urinalysis values for CKD prediction with SHAP explanations.",
)
async def predict_kidney_typed(
    payload: KidneyDiseasePredictionInput,
) -> PredictionResponse:
    """Predict kidney disease risk from typed schema."""
    service = get_disease_prediction_service()
    return service.kidney_predictor.predict(payload)


# ── 4. Unified Parameterized Route: /predict/{disease} ─────────────────────────


@router.post(
    "/{disease}",
    response_model=PredictionResponse,
    status_code=status.HTTP_200_OK,
    summary="Standardized clinical disease prediction",
    description=(
        "Executes AI disease prediction for specified target: 'diabetes', 'heart', 'liver', or 'kidney'. "
        "Validates input biomarkers against target medical models and returns standardized "
        "{prediction, confidence, explanation} format with additive SHAP feature attributions."
    ),
)
async def predict_disease(
    disease: str,
    payload: Annotated[dict[str, Any], Body(..., description="Biomarker features for requested disease")],
    request: Request,
    auth: Annotated[Optional[HTTPAuthorizationCredentials], Depends(optional_bearer)] = None,
) -> PredictionResponse:
    """Standardized disease prediction endpoint validating against target model schema."""
    service = get_disease_prediction_service()

    try:
        return service.predict_disease(disease=disease, payload=payload)

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    except ValidationError as exc:
        # Standardized Pydantic validation error mapping
        errors = [
            {"loc": list(err["loc"]), "msg": err["msg"], "type": err["type"]}
            for err in exc.errors()
        ]
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"message": f"Input validation failed for {disease} prediction", "errors": errors},
        ) from exc
    except Exception as exc:
        logger.exception("Inference error for disease '%s': %s", disease, exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Prediction execution failed: {exc}",
        ) from exc
