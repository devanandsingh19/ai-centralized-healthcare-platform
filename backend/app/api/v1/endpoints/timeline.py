"""
Patient Timeline API Endpoints.

Provides endpoints to retrieve unified, chronologically ordered patient timeline events.
"""

from __future__ import annotations

import logging
import uuid
from datetime import datetime
from typing import Annotated, Optional

from fastapi import APIRouter, Depends, Query, status

from app.schemas.core.patient_timeline import (
    PatientTimelineResponse,
    TimelineEventType,
    TimelineFilter,
    TimelineSortOrder,
)
from app.security import RequirePermission
from app.services.timeline.providers import get_default_timeline_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/patients", tags=["Patient Timeline"])


@router.get(
    "/{patient_id}/timeline",
    response_model=PatientTimelineResponse,
    status_code=status.HTTP_200_OK,
    summary="Get patient unified timeline",
    description="Retrieves unified chronologically ordered events across Appointments, Diagnoses, Prescriptions, Lab Results, Documents, and Visits.",
)
async def get_patient_timeline(
    patient_id: uuid.UUID,
    user: Annotated[dict, Depends(RequirePermission("patient", "read"))],
    event_types: Annotated[Optional[list[TimelineEventType]], Query(description="Filter by event types")] = None,
    start_date: Annotated[Optional[datetime], Query(description="Start timestamp filter")] = None,
    end_date: Annotated[Optional[datetime], Query(description="End timestamp filter")] = None,
    source_modules: Annotated[Optional[list[str]], Query(description="Filter by originating modules")] = None,
    search_query: Annotated[Optional[str], Query(description="Search keyword in title/description")] = None,
    sort_order: Annotated[TimelineSortOrder, Query(description="Sort direction ('desc' for newest first, 'asc' for chronological)")] = TimelineSortOrder.DESC,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
) -> PatientTimelineResponse:
    """Fetch unified, chronologically sorted patient timeline events."""
    filter_params = TimelineFilter(
        patient_id=patient_id,
        event_types=event_types,
        start_date=start_date,
        end_date=end_date,
        source_modules=source_modules,
        search_query=search_query,
        sort_order=sort_order,
        page=page,
        page_size=page_size,
    )
    timeline_service = get_default_timeline_service()
    return await timeline_service.get_patient_timeline(filter_params)
