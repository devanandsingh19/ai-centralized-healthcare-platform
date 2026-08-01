"""
Master Patient Index (MPI) & Patient Matching API Endpoints.

Provides endpoints to:
- Search for candidate duplicate patient records without mutating database state
- Execute human-approved patient record merges into MPI
- Retrieve merge history audit trail logs
"""

from __future__ import annotations

import logging
from typing import Annotated, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.core.patient_merge_history import PatientMergeHistory
from app.schemas.core.patient_matching import (
    DuplicateDetectionRequest,
    DuplicateDetectionResponse,
    PatientMatchRequest,
    PatientMatchResponse,
    PatientMergeRequest,
    PatientMergeResponse,
    PatientUnmergeRequest,
    PatientUnmergeResponse,
)
from app.schemas.core.patient_merge_history import PatientMergeHistoryRead
from app.security import RequirePermission
from app.services.mpi.patient_matching_service import PatientMatchingService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/mpi", tags=["Master Patient Index"])


@router.post(
    "/match",
    response_model=PatientMatchResponse,
    status_code=status.HTTP_200_OK,
    summary="Search candidate patient matches",
    description="Finds candidate patient profiles matching demographic attributes and returns confidence scores. Purely read-only.",
)
async def match_patients(
    request: PatientMatchRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[dict, Depends(RequirePermission("patient", "read"))],
) -> PatientMatchResponse:
    """Find duplicate candidate patient matches using configurable matching engine rules."""
    matching_service = PatientMatchingService(db=db, rule_config=request.rule_config)
    return await matching_service.find_matches_async(query=request.demographics, limit=request.limit)


@router.post(
    "/duplicates/detect",
    response_model=DuplicateDetectionResponse,
    status_code=status.HTTP_200_OK,
    summary="Detect potential duplicate patient records",
    description="Scans patient database to detect duplicate patient pairs and suggests merge actions with field conflict details.",
)
async def detect_duplicates(
    request: DuplicateDetectionRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[dict, Depends(RequirePermission("patient", "read"))],
) -> DuplicateDetectionResponse:
    """Detect potential duplicate patient records across connected systems."""
    matching_service = PatientMatchingService(db=db)
    return await matching_service.detect_duplicates_async(
        min_confidence=request.min_confidence,
        limit=request.limit,
    )


@router.post(
    "/merge",
    response_model=PatientMergeResponse,
    status_code=status.HTTP_200_OK,
    summary="Execute human-approved patient merge",
    description="Requires explicit human operator approval to merge a source patient record into a target canonical patient profile.",
)
async def merge_patients(
    request: PatientMergeRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[dict, Depends(RequirePermission("patient", "update"))],
) -> PatientMergeResponse:
    """Execute human-approved patient record merge and create audit history entry."""
    matching_service = PatientMatchingService(db=db)
    try:
        merge_history = await matching_service.execute_patient_merge_async(merge_req=request)
        return PatientMergeResponse.model_validate(merge_history)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        )


@router.post(
    "/merge/undo",
    response_model=PatientUnmergeResponse,
    status_code=status.HTTP_200_OK,
    summary="Undo a previous patient record merge",
    description="Reverses a previously executed patient record merge, restoring original MPI links without deleting patient data.",
)
async def undo_patient_merge(
    request: PatientUnmergeRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[dict, Depends(RequirePermission("patient", "update"))],
) -> PatientUnmergeResponse:
    """Undo a previously executed patient merge."""
    matching_service = PatientMatchingService(db=db)
    try:
        return await matching_service.undo_patient_merge_async(unmerge_req=request)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        )


@router.get(
    "/merge-history",
    response_model=list[PatientMergeHistoryRead],
    status_code=status.HTTP_200_OK,
    summary="List patient merge history",
    description="Retrieves audit log entries for all executed patient record merges.",
)
async def list_merge_history(
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[dict, Depends(RequirePermission("patient", "read"))],
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
) -> list[PatientMergeHistoryRead]:
    """Fetch patient merge history records."""
    stmt = (
        select(PatientMergeHistory)
        .where(PatientMergeHistory.is_deleted == False)  # noqa: E712
        .order_by(PatientMergeHistory.created_at.desc())
        .limit(limit)
    )
    res = await db.scalars(stmt)
    records = res.all()
    return [PatientMergeHistoryRead.model_validate(r) for r in records]


@router.get(
    "/merge-history/{history_id}",
    response_model=PatientMergeHistoryRead,
    status_code=status.HTTP_200_OK,
    summary="Get patient merge history entry details",
    description="Retrieves detailed audit log entry including pre-merge snapshot data for a specific merge ID.",
)
async def get_merge_history_detail(
    history_id: str,
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[dict, Depends(RequirePermission("patient", "read"))],
) -> PatientMergeHistoryRead:
    """Fetch single patient merge history record by UUID."""
    import uuid
    try:
        uid = uuid.UUID(history_id)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid history UUID format.")

    stmt = select(PatientMergeHistory).where(PatientMergeHistory.id == uid)
    res = await db.scalars(stmt)
    record = res.first()
    if not record:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Merge history record {history_id} not found.")

    return PatientMergeHistoryRead.model_validate(record)

