"""
Patient Timeline API Endpoints.

Provides endpoints to retrieve unified, chronologically ordered patient timeline events.
"""

from __future__ import annotations

import logging
import uuid
from datetime import datetime
from typing import Annotated, Optional

from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.cache import get_cache_service
from app.database.session import get_db
from app.schemas.core.patient_timeline import (
    PatientTimelineResponse,
    TimelineEventType,
    TimelineFilter,
    TimelineSortOrder,
)
from app.security import RequirePermission
from app.services.audit import log_patient_access_audit
from app.services.timeline.providers import get_default_timeline_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/patients", tags=["Patient Timeline"])


@router.get(
    "/{patient_id}/timeline",
    response_model=PatientTimelineResponse,
    status_code=status.HTTP_200_OK,
    summary="Get patient unified timeline",
    description="Retrieves unified chronologically ordered events across Appointments, Encounters, Diagnoses, Medical Records, Observations, Allergies, and Immunizations.",
)
async def get_patient_timeline(
    patient_id: uuid.UUID,
    user: Annotated[dict, Depends(RequirePermission("patient", "read"))],
    db: Annotated[AsyncSession, Depends(get_db)],
    request: Request = None,
    event_types: Annotated[Optional[list[TimelineEventType]], Query(description="Filter by event types")] = None,
    start_date: Annotated[Optional[datetime], Query(description="Start timestamp filter")] = None,
    end_date: Annotated[Optional[datetime], Query(description="End timestamp filter")] = None,
    hospital_id: Annotated[Optional[uuid.UUID], Query(description="Filter by Hospital ID")] = None,
    doctor_id: Annotated[Optional[uuid.UUID], Query(description="Filter by Doctor / Practitioner User ID")] = None,
    hospital: Annotated[Optional[str], Query(description="Filter by Hospital name or ID string")] = None,
    doctor: Annotated[Optional[str], Query(description="Filter by Doctor name or ID string")] = None,
    category: Annotated[Optional[str], Query(description="Filter by category name or type")] = None,
    source_modules: Annotated[Optional[list[str]], Query(description="Filter by originating modules")] = None,
    search_query: Annotated[Optional[str], Query(description="Search keyword in title/description")] = None,
    sort_order: Annotated[TimelineSortOrder, Query(description="Sort direction ('desc' for newest first, 'asc' for chronological)")] = TimelineSortOrder.DESC,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
) -> PatientTimelineResponse:
    """Fetch unified, chronologically sorted patient timeline events with caching and HIPAA access logging."""
    acting_user_id = user.get("id") if isinstance(user, dict) else getattr(user, "id", None)
    try:
        await log_patient_access_audit(
            db=db,
            user_id=acting_user_id,
            patient_id=patient_id,
            action="patient.timeline.read",
            request=request,
            details={"page": page, "page_size": page_size},
        )
    except Exception as exc:
        logger.debug("Patient timeline access audit log notice: %s", exc)

    filter_params = TimelineFilter(
        patient_id=patient_id,
        event_types=event_types,
        start_date=start_date,
        end_date=end_date,
        hospital_id=hospital_id,
        doctor_id=doctor_id,
        hospital=hospital,
        doctor=doctor,
        category=category,
        source_modules=source_modules,
        search_query=search_query,
        sort_order=sort_order,
        page=page,
        page_size=page_size,
    )
    cache = get_cache_service()
    cache_key = f"timeline:{patient_id}:{page}:{page_size}:{sort_order.value}"
    cached_res = await cache.get(cache_key)
    if cached_res:
        return PatientTimelineResponse.model_validate(cached_res)

    timeline_service = get_default_timeline_service()
    result = await timeline_service.get_patient_timeline(filter_params, db=db)
    await cache.set(cache_key, result.model_dump(), ttl_seconds=120)
    return result
