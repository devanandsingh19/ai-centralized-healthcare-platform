"""
Clinical AI Disease and Medical Imaging Prediction REST API Endpoints.

Provides standardized prediction endpoints:
- POST /predict/{disease} (Diabetes, Heart Disease, Liver Disease, Kidney Disease)
- POST /predict/image (Radiology / Chest X-Ray analysis with Grad-CAM explainability)
- GET  /predict/supported (List available models)

RBAC & ABAC Policy:
- Clinical decision support is strictly restricted to licensed physicians and clinical administrators.
- Patients and Researchers are barred (HTTP 403 Forbidden).
- Patient-specific inferences verify patient access relationships.
"""

from __future__ import annotations

import logging
import uuid
from typing import Annotated, Any, Optional

from fastapi import (
    APIRouter,
    Body,
    Depends,
    File,
    HTTPException,
    Query,
    Request,
    UploadFile,
    status,
)
from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.security.user import User
from app.schemas.ai.prediction import (
    DiabetesPredictionInput,
    HeartDiseasePredictionInput,
    KidneyDiseasePredictionInput,
    LiverDiseasePredictionInput,
    PredictionResponse,
    SupportedDiseasesResponse,
)
from app.security import get_current_active_user
from app.security.rbac import (
    is_patient,
    is_researcher,
    verify_patient_access,
)
from app.services.audit import log_audit_event
from app.services.prediction.service import (
    get_disease_prediction_service,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/predict", tags=["Clinical AI Predictions & Explainability"])


def _enforce_clinical_prediction_role(current_user: User) -> User:
    """Enforce that only physicians and clinical staff can execute clinical AI inference."""
    user = getattr(current_user, "_user", current_user)
    if is_patient(user) or is_researcher(user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Clinical decision support AI tools are strictly restricted to licensed physicians and clinical staff.",
        )
    return user


# ── 1. Service Metadata & Discovery ─────────────────────────────────────────────
@router.get(
    "/supported",
    response_model=SupportedDiseasesResponse,
    status_code=status.HTTP_200_OK,
    summary="List supported disease prediction models",
    description="Returns available tabular disease prediction models, endpoints, and input capabilities.",
)
async def list_supported_diseases(
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> SupportedDiseasesResponse:
    """Return catalog of available prediction models."""
    _enforce_clinical_prediction_role(current_user)
    service = get_disease_prediction_service()
    diseases = service.get_supported_diseases()
    return SupportedDiseasesResponse(
        supported_diseases=diseases,
        endpoints={
            "tabular": "/predict/{disease}",
            "image": "/predict/image",
            "pneumonia": "/api/imaging/pneumonia/predict",
        },
        description=(
            "Standardized clinical AI inference engine supporting Tabular models "
            "(Diabetes, Heart Disease, Kidney Disease, Liver Disease) with SHAP feature "
            "attributions, and Medical Imaging (Chest X-ray Pneumonia Detection using "
            "the RSNA Pneumonia Detection Challenge dataset with Grad-CAM explainability)."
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
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    patient_id: Annotated[Optional[uuid.UUID], Query(description="Optional target patient ID")] = None,
) -> PredictionResponse:
    """Classify uploaded radiograph and return prediction, confidence, and Grad-CAM explanation."""
    user = _enforce_clinical_prediction_role(current_user)

    if patient_id:
        await verify_patient_access(user, patient_id, db)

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
        result = service.predict_image(image_bytes=content, filename=file.filename)
        await log_audit_event(
            db,
            user_id=user.id,
            action="predict.image",
            resource="imaging_ai",
            resource_id=file.filename,
            details={"patient_id": str(patient_id) if patient_id else None, "prediction": result.prediction},
        )
        return result

    except HTTPException:
        raise
    except RuntimeError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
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


@router.post(
    "/pneumonia",
    response_model=PredictionResponse,
    status_code=status.HTTP_200_OK,
    summary="RSNA Chest X-Ray Pneumonia Prediction with Grad-CAM",
    description="Performs deep learning inference on uploaded Chest X-Ray using the trained RSNA model.",
)
async def predict_pneumonia(
    file: Annotated[UploadFile, File(description="Chest X-Ray image file (PNG, JPEG, etc.)")],
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    patient_id: Annotated[Optional[uuid.UUID], Query(description="Optional target patient ID")] = None,
) -> PredictionResponse:
    """Execute RSNA chest X-ray pneumonia prediction."""
    return await predict_image(file=file, db=db, current_user=current_user, patient_id=patient_id)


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
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    patient_id: Annotated[Optional[uuid.UUID], Query(description="Optional target patient ID")] = None,
) -> PredictionResponse:
    """Predict diabetes risk from typed schema."""
    user = _enforce_clinical_prediction_role(current_user)
    if patient_id:
        await verify_patient_access(user, patient_id, db)

    service = get_disease_prediction_service()
    result = service.diabetes_predictor.predict(payload)
    await log_audit_event(
        db,
        user_id=user.id,
        action="predict.diabetes",
        resource="clinical_ai",
        resource_id="diabetes",
        details={"patient_id": str(patient_id) if patient_id else None, "prediction": result.prediction},
    )
    return result


@router.post(
    "/heart",
    response_model=PredictionResponse,
    status_code=status.HTTP_200_OK,
    summary="Predict Heart / Cardiovascular Disease risk (Typed)",
    description="Accepts structured hemodynamic features for Heart disease prediction with SHAP explanations.",
)
async def predict_heart_typed(
    payload: HeartDiseasePredictionInput,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    patient_id: Annotated[Optional[uuid.UUID], Query(description="Optional target patient ID")] = None,
) -> PredictionResponse:
    """Predict heart disease risk from typed schema."""
    user = _enforce_clinical_prediction_role(current_user)
    if patient_id:
        await verify_patient_access(user, patient_id, db)

    service = get_disease_prediction_service()
    result = service.heart_predictor.predict(payload)
    await log_audit_event(
        db,
        user_id=user.id,
        action="predict.heart",
        resource="clinical_ai",
        resource_id="heart",
        details={"patient_id": str(patient_id) if patient_id else None, "prediction": result.prediction},
    )
    return result


@router.post(
    "/liver",
    response_model=PredictionResponse,
    status_code=status.HTTP_200_OK,
    summary="Predict Liver Disease risk (Typed)",
    description="Accepts hepatic panel / LFT biomarkers for Liver disease prediction with SHAP explanations.",
)
async def predict_liver_typed(
    payload: LiverDiseasePredictionInput,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    patient_id: Annotated[Optional[uuid.UUID], Query(description="Optional target patient ID")] = None,
) -> PredictionResponse:
    """Predict liver disease risk from typed schema."""
    user = _enforce_clinical_prediction_role(current_user)
    if patient_id:
        await verify_patient_access(user, patient_id, db)

    service = get_disease_prediction_service()
    result = service.liver_predictor.predict(payload)
    await log_audit_event(
        db,
        user_id=user.id,
        action="predict.liver",
        resource="clinical_ai",
        resource_id="liver",
        details={"patient_id": str(patient_id) if patient_id else None, "prediction": result.prediction},
    )
    return result


@router.post(
    "/kidney",
    response_model=PredictionResponse,
    status_code=status.HTTP_200_OK,
    summary="Predict Chronic Kidney Disease risk (Typed)",
    description="Accepts renal markers and urinalysis values for CKD prediction with SHAP explanations.",
)
async def predict_kidney_typed(
    payload: KidneyDiseasePredictionInput,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    patient_id: Annotated[Optional[uuid.UUID], Query(description="Optional target patient ID")] = None,
) -> PredictionResponse:
    """Predict kidney disease risk from typed schema."""
    user = _enforce_clinical_prediction_role(current_user)
    if patient_id:
        await verify_patient_access(user, patient_id, db)

    service = get_disease_prediction_service()
    result = service.kidney_predictor.predict(payload)
    await log_audit_event(
        db,
        user_id=user.id,
        action="predict.kidney",
        resource="clinical_ai",
        resource_id="kidney",
        details={"patient_id": str(patient_id) if patient_id else None, "prediction": result.prediction},
    )
    return result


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
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    patient_id: Annotated[Optional[uuid.UUID], Query(description="Optional target patient ID")] = None,
) -> PredictionResponse:
    """Standardized disease prediction endpoint validating against target model schema."""
    user = _enforce_clinical_prediction_role(current_user)

    # Extract patient_id from payload if present
    effective_patient_id = patient_id
    if not effective_patient_id and "patient_id" in payload:
        try:
            effective_patient_id = uuid.UUID(str(payload.pop("patient_id")))
        except Exception:
            pass

    if effective_patient_id:
        await verify_patient_access(user, effective_patient_id, db)

    service = get_disease_prediction_service()

    try:
        result = service.predict_disease(disease=disease, payload=payload)
        await log_audit_event(
            db,
            user_id=user.id,
            action=f"predict.{disease}",
            resource="clinical_ai",
            resource_id=disease,
            details={"patient_id": str(effective_patient_id) if effective_patient_id else None, "prediction": result.prediction},
        )
        return result

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    except ValidationError as exc:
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
