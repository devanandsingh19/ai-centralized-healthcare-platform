"""
Medical Document Classification REST API Endpoints.

Provides REST APIs for classifying medical document text strings, extracting header metadata,
and retrieving classification history audit logs.
"""

from __future__ import annotations

import logging
import uuid
from typing import Annotated, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.session import get_db
from app.models.security.user import User
from app.schemas.document.classification import (
    ClassificationHistoryRead,
    ClassificationResult,
    ClassifyDocumentRequest,
    DocumentCategoryEnum,
)
from app.security import get_current_active_user
from app.services.document_classification.service import (
    get_document_classification_service,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/documents", tags=["Medical Document Classification"])


@router.post(
    "/classify",
    response_model=ClassificationResult,
    status_code=status.HTTP_200_OK,
    summary="Classify medical document text",
    description="Categorizes document text into Prescription, Lab Report, Discharge Summary, Referral Letter, Radiology Report, Clinical Note, Insurance Document, or Unknown Document.",
)
async def classify_document(
    request: ClassifyDocumentRequest,
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ClassificationResult:
    """Classify document text string and extract header metadata."""
    text_content = request.text or ""
    if not text_content and not request.document_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Either 'text' payload or 'document_id' must be provided for classification.",
        )

    service = get_document_classification_service()
    return await service.classify_document(
        text=text_content,
        document_id=request.document_id,
        job_id=request.job_id,
        classifier_type=request.classifier,
        db=db,
    )


@router.get(
    "/{document_id}/classification-history",
    response_model=list[ClassificationHistoryRead],
    status_code=status.HTTP_200_OK,
    summary="Get document classification history",
    description="Retrieves chronological classification audit records for a specific medical document.",
)
async def get_classification_history(
    document_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> list[ClassificationHistoryRead]:
    """Retrieve classification audit logs for a document ID."""
    service = get_document_classification_service()
    history = await service.get_classification_history(db, document_id)
    return [ClassificationHistoryRead.model_validate(h) for h in history]


@router.get(
    "/classification/categories",
    response_model=list[dict[str, str]],
    status_code=status.HTTP_200_OK,
    summary="List supported classification categories",
    description="Returns a list of all supported medical document category codes and labels.",
)
async def list_classification_categories(
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> list[dict[str, str]]:
    """List supported document categories."""
    categories = [
        {"code": cat.value, "name": cat.value.replace("_", " ").title()}
        for cat in DocumentCategoryEnum
    ]
    return categories
