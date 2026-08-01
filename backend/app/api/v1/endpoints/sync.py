"""
Standalone Synchronization Status API Endpoints.

Provides direct job status lookup:
- GET /api/v1/sync/{job_id}/status  (Get Sync Job Status by Job ID)
"""

from __future__ import annotations

import logging
import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.integration import SyncJob
from app.schemas.integration import SyncJobRead
from app.security import RequirePermission

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/sync", tags=["Synchronization Operations"])


@router.get(
    "/{job_id}/status",
    response_model=SyncJobRead,
    status_code=status.HTTP_200_OK,
    summary="Get Sync Job Status by ID",
    description="Retrieves execution status, telemetry metrics, and record statistics for a specific sync job by ID.",
    dependencies=[Depends(RequirePermission("sync", "read"))],
)
async def get_sync_job_status(
    job_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> SyncJob:
    """Get Sync Job Status by Job ID."""
    stmt = select(SyncJob).where(SyncJob.id == job_id, SyncJob.is_deleted.is_(False))
    result = await db.execute(stmt)
    job = result.scalar_one_or_none()
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Sync job with ID '{job_id}' not found",
        )
    return job
