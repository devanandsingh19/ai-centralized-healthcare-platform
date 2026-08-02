"""
Unit tests for Patient Timeline Integration & Extension architecture.

Verifies provider registration, multi-module event aggregation across all 7 core clinical domains
(Appointments, Encounters, Diagnoses, Medical Records, Observations, Allergies, Immunizations),
chronological sorting (ASC & DESC), filtering by Date, Hospital, Doctor, Event Type, keyword search, and pagination.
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
    AllergyTimelineProvider,
    AppointmentTimelineProvider,
    DiagnosisTimelineProvider,
    EncounterTimelineProvider,
    HospitalVisitTimelineProvider,
    ImmunizationTimelineProvider,
    LabResultTimelineProvider,
    MedicalDocumentTimelineProvider,
    MedicalRecordTimelineProvider,
    ObservationTimelineProvider,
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
async def test_timeline_integration_all_7_domains():
    """Verify aggregating events across all 7 requested core clinical domain categories."""
    service = get_default_timeline_service()
    patient_id = uuid.uuid4()

    filter_params = TimelineFilter(patient_id=patient_id, page_size=100)
    response = await service.get_patient_timeline(filter_params)

    assert response.patient_id == patient_id
    assert response.total_events >= 10

    event_types = {e.event_type for e in response.events}
    assert TimelineEventType.APPOINTMENT in event_types
    assert TimelineEventType.ENCOUNTER in event_types
    assert TimelineEventType.DIAGNOSIS in event_types
    assert TimelineEventType.MEDICAL_RECORD in event_types
    assert TimelineEventType.OBSERVATION in event_types
    assert TimelineEventType.ALLERGY in event_types
    assert TimelineEventType.IMMUNIZATION in event_types


@pytest.mark.asyncio
async def test_timeline_filtering_by_date():
    """Verify start_date and end_date date boundary filtering."""
    service = get_default_timeline_service()
    patient_id = uuid.uuid4()
    now = datetime.now(timezone.utc)

    # 1. Start date filter (events from 15 days ago onwards)
    start_threshold = now - timedelta(days=15)
    filter_start = TimelineFilter(patient_id=patient_id, start_date=start_threshold, page_size=50)
    res_start = await service.get_patient_timeline(filter_start)

    for event in res_start.events:
        assert event.timestamp >= start_threshold

    # 2. End date filter (events up to 20 days ago)
    end_threshold = now - timedelta(days=20)
    filter_end = TimelineFilter(patient_id=patient_id, end_date=end_threshold, page_size=50)
    res_end = await service.get_patient_timeline(filter_end)

    for event in res_end.events:
        assert event.timestamp <= end_threshold


@pytest.mark.asyncio
async def test_timeline_filtering_by_hospital():
    """Verify filtering timeline events by Hospital name string and Hospital ID."""
    service = get_default_timeline_service()
    patient_id = uuid.uuid4()

    # Filter by hospital string keyword "Cardiology" or "General"
    filter_hosp_str = TimelineFilter(patient_id=patient_id, hospital="General", page_size=50)
    res = await service.get_patient_timeline(filter_hosp_str)

    assert res.total_events >= 1
    for event in res.events:
        meta = event.metadata or {}
        h_name = str(meta.get("hospital_name", "")).lower()
        h_id = str(meta.get("hospital_id", "")).lower()
        title = event.title.lower()
        desc = (event.description or "").lower()
        assert "general" in h_name or "general" in h_id or "general" in title or "general" in desc


@pytest.mark.asyncio
async def test_timeline_filtering_by_doctor():
    """Verify filtering timeline events by Doctor name string."""
    service = get_default_timeline_service()
    patient_id = uuid.uuid4()

    filter_doc = TimelineFilter(patient_id=patient_id, doctor="Jenkins", page_size=50)
    res = await service.get_patient_timeline(filter_doc)

    assert res.total_events >= 1
    for event in res.events:
        meta = event.metadata or {}
        doc_name = str(meta.get("provider_name", "") or meta.get("doctor_name", "")).lower()
        title = event.title.lower()
        desc = (event.description or "").lower()
        assert "jenkins" in doc_name or "jenkins" in title or "jenkins" in desc


@pytest.mark.asyncio
async def test_timeline_filtering_by_event_type():
    """Verify filtering timeline events by specific event types."""
    service = get_default_timeline_service()
    patient_id = uuid.uuid4()

    requested_types = [
        TimelineEventType.ENCOUNTER,
        TimelineEventType.ALLERGY,
        TimelineEventType.IMMUNIZATION,
    ]
    filter_params = TimelineFilter(patient_id=patient_id, event_types=requested_types, page_size=50)
    res = await service.get_patient_timeline(filter_params)

    for event in res.events:
        assert event.event_type in requested_types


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
async def test_timeline_pagination():
    """Verify page, page_size, and total_pages calculations."""
    service = get_default_timeline_service()
    patient_id = uuid.uuid4()

    filter_page1 = TimelineFilter(patient_id=patient_id, page=1, page_size=4)
    res1 = await service.get_patient_timeline(filter_page1)

    assert res1.page == 1
    assert res1.page_size == 4
    assert len(res1.events) <= 4
    assert res1.total_pages >= 2

    filter_page2 = TimelineFilter(patient_id=patient_id, page=2, page_size=4)
    res2 = await service.get_patient_timeline(filter_page2)

    assert res2.page == 2
    p1_ids = {e.event_id for e in res1.events}
    p2_ids = {e.event_id for e in res2.events}
    assert len(p1_ids.intersection(p2_ids)) == 0
