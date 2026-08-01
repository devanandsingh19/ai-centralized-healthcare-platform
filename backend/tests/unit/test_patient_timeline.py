"""
Unit tests for Patient Timeline Foundation architecture.

Verifies provider registration, multi-module event aggregation (Appointments, Diagnoses,
Prescriptions, Lab Results, Medical Documents, Hospital Visits), chronological sorting (ASC & DESC),
event type filtering, keyword search, date range filtering, and pagination.
"""

import uuid
from datetime import datetime, timedelta, timezone

import pytest

from app.schemas.core.patient_timeline import (
    TimelineEvent,
    TimelineEventType,
    TimelineFilter,
    TimelineSortOrder,
)
from app.services.timeline import (
    AppointmentTimelineProvider,
    DiagnosisTimelineProvider,
    HospitalVisitTimelineProvider,
    LabResultTimelineProvider,
    MedicalDocumentTimelineProvider,
    PatientTimelineService,
    PrescriptionTimelineProvider,
    get_default_timeline_service,
)


@pytest.mark.asyncio
async def test_provider_registration():
    """Verify registration, listing, and unregistration of timeline providers."""
    service = PatientTimelineService()
    assert len(service.get_providers()) == 0

    app_provider = AppointmentTimelineProvider()
    diag_provider = DiagnosisTimelineProvider()

    service.register_provider(app_provider)
    service.register_provider(diag_provider)
    assert len(service.get_providers()) == 2

    service.unregister_provider("appointments")
    assert len(service.get_providers()) == 1
    assert service.get_providers()[0].module_name == "diagnoses"


@pytest.mark.asyncio
async def test_multi_provider_event_aggregation():
    """Verify aggregating events across all 6 domain categories."""
    service = get_default_timeline_service()
    patient_id = uuid.uuid4()

    filter_params = TimelineFilter(patient_id=patient_id, page_size=50)
    response = await service.get_patient_timeline(filter_params)

    assert response.patient_id == patient_id
    assert response.total_events >= 8  # Combined mock events across 6 providers

    event_types = {e.event_type for e in response.events}
    assert TimelineEventType.APPOINTMENT in event_types
    assert TimelineEventType.DIAGNOSIS in event_types
    assert TimelineEventType.PRESCRIPTION in event_types
    assert TimelineEventType.LAB_RESULT in event_types
    assert TimelineEventType.MEDICAL_DOCUMENT in event_types
    assert TimelineEventType.HOSPITAL_VISIT in event_types


@pytest.mark.asyncio
async def test_chronological_sorting_descending_and_ascending():
    """Verify strict chronological sorting in both DESC (newest first) and ASC (oldest first) directions."""
    service = get_default_timeline_service()
    patient_id = uuid.uuid4()

    # 1. DESC sort (Default)
    desc_params = TimelineFilter(patient_id=patient_id, sort_order=TimelineSortOrder.DESC, page_size=50)
    desc_res = await service.get_patient_timeline(desc_params)
    desc_timestamps = [e.timestamp for e in desc_res.events]

    assert desc_timestamps == sorted(desc_timestamps, reverse=True)

    # 2. ASC sort
    asc_params = TimelineFilter(patient_id=patient_id, sort_order=TimelineSortOrder.ASC, page_size=50)
    asc_res = await service.get_patient_timeline(asc_params)
    asc_timestamps = [e.timestamp for e in asc_res.events]

    assert asc_timestamps == sorted(asc_timestamps, reverse=False)


@pytest.mark.asyncio
async def test_filtering_by_event_types_and_source_modules():
    """Verify filtering timeline by specific event types or source module names."""
    service = get_default_timeline_service()
    patient_id = uuid.uuid4()

    # Filter by event_types = [APPOINTMENT, DIAGNOSIS]
    filter_params = TimelineFilter(
        patient_id=patient_id,
        event_types=[TimelineEventType.APPOINTMENT, TimelineEventType.DIAGNOSIS],
        page_size=50,
    )
    res = await service.get_patient_timeline(filter_params)

    for event in res.events:
        assert event.event_type in [TimelineEventType.APPOINTMENT, TimelineEventType.DIAGNOSIS]

    # Filter by source_modules = ["lab_results"]
    filter_mod = TimelineFilter(
        patient_id=patient_id,
        source_modules=["lab_results"],
        page_size=50,
    )
    res_mod = await service.get_patient_timeline(filter_mod)

    for event in res_mod.events:
        assert event.source_module == "lab_results"


@pytest.mark.asyncio
async def test_filtering_by_search_query_and_date_range():
    """Verify filtering timeline events by search keyword and date thresholds."""
    service = get_default_timeline_service()
    patient_id = uuid.uuid4()

    # Keyword Search "Metformin"
    search_params = TimelineFilter(
        patient_id=patient_id,
        search_query="Metformin",
        page_size=50,
    )
    search_res = await service.get_patient_timeline(search_params)
    assert search_res.total_events >= 1
    for event in search_res.events:
        assert "metformin" in event.title.lower() or (event.description and "metformin" in event.description.lower())

    # Date Range Filter: Future events only
    now = datetime.now(timezone.utc)
    date_params = TimelineFilter(
        patient_id=patient_id,
        start_date=now,
        page_size=50,
    )
    date_res = await service.get_patient_timeline(date_params)
    for event in date_res.events:
        assert event.timestamp >= now


@pytest.mark.asyncio
async def test_timeline_pagination():
    """Verify page, page_size, and total_pages calculations."""
    service = get_default_timeline_service()
    patient_id = uuid.uuid4()

    filter_page1 = TimelineFilter(patient_id=patient_id, page=1, page_size=3)
    res1 = await service.get_patient_timeline(filter_page1)

    assert res1.page == 1
    assert res1.page_size == 3
    assert len(res1.events) <= 3
    assert res1.total_pages >= 2

    filter_page2 = TimelineFilter(patient_id=patient_id, page=2, page_size=3)
    res2 = await service.get_patient_timeline(filter_page2)

    assert res2.page == 2
    # Ensure event IDs on page 2 are distinct from page 1
    p1_ids = {e.event_id for e in res1.events}
    p2_ids = {e.event_id for e in res2.events}
    assert len(p1_ids.intersection(p2_ids)) == 0


@pytest.mark.asyncio
async def test_administrative_demographic_timeline_events():
    """Verify aggregation of administrative patient lifecycle events (creation, merge, insurance, emergency contact)."""
    service = get_default_timeline_service()
    patient_id = uuid.uuid4()

    filter_params = TimelineFilter(
        patient_id=patient_id,
        event_types=[
            TimelineEventType.PATIENT_RECORD,
            TimelineEventType.MERGE_EVENT,
            TimelineEventType.INSURANCE_UPDATE,
            TimelineEventType.EMERGENCY_CONTACT_UPDATE,
        ],
        page_size=50,
    )
    res = await service.get_patient_timeline(filter_params)

    assert res.total_events == 4
    event_types = {e.event_type for e in res.events}
    assert TimelineEventType.PATIENT_RECORD in event_types
    assert TimelineEventType.MERGE_EVENT in event_types
    assert TimelineEventType.INSURANCE_UPDATE in event_types
    assert TimelineEventType.EMERGENCY_CONTACT_UPDATE in event_types

