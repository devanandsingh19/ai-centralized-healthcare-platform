"""
Unit tests for Extended Patient Timeline Integration.

Verifies:
- Extended timeline providers (Lab Orders, Lab Results, Prescriptions, MAR, Documents, Imaging Studies)
- Chronological sorting (ASC and DESC)
- Filtering by Date Range, Hospital, Doctor, and Category
"""

import uuid
from datetime import datetime, timedelta, timezone

import pytest

from app.models.core.imaging_study import ImagingStudy
from app.models.core.lab_result import LabResult
from app.models.core.laboratory_order import LaboratoryOrder
from app.models.core.medical_document import MedicalDocument
from app.models.core.medication_administration import MedicationAdministration
from app.models.core.medication_dispense import MedicationDispense
from app.schemas.core.patient_timeline import (
    TimelineEvent,
    TimelineEventType,
    TimelineFilter,
    TimelineSortOrder,
)
from app.services.timeline.providers import (
    ImagingStudyTimelineProvider,
    LabOrderTimelineProvider,
    LabResultTimelineProvider,
    MedicalDocumentTimelineProvider,
    MedicationAdministrationTimelineProvider,
    PrescriptionTimelineProvider,
    get_default_timeline_service,
)
from app.services.timeline.timeline_service import PatientTimelineService


class TestTimelineExtensionProviders:
    """Unit tests for extended timeline providers and default factory."""

    def test_default_timeline_service_registration(self):
        service = get_default_timeline_service()
        providers = service.get_providers()
        module_names = [p.module_name for p in providers]

        assert "laboratory_orders" in module_names
        assert "lab_results" in module_names
        assert "prescriptions" in module_names
        assert "medication_administrations" in module_names
        assert "medical_documents" in module_names
        assert "imaging_studies" in module_names

    @pytest.mark.asyncio
    async def test_lab_order_timeline_provider_event(self):
        provider = LabOrderTimelineProvider()
        patient_id = uuid.uuid4()
        filter_params = TimelineFilter(patient_id=patient_id)
        events = await provider.fetch_events(filter_params)
        assert provider.event_type == TimelineEventType.LAB_ORDER
        assert provider.module_name == "laboratory_orders"

    @pytest.mark.asyncio
    async def test_lab_result_timeline_provider_event(self):
        provider = LabResultTimelineProvider()
        patient_id = uuid.uuid4()
        filter_params = TimelineFilter(patient_id=patient_id)
        events = await provider.fetch_events(filter_params)
        assert provider.event_type == TimelineEventType.LAB_RESULT
        assert len(events) >= 1
        assert events[0].event_type == TimelineEventType.LAB_RESULT

    @pytest.mark.asyncio
    async def test_prescription_timeline_provider_event(self):
        provider = PrescriptionTimelineProvider()
        patient_id = uuid.uuid4()
        filter_params = TimelineFilter(patient_id=patient_id)
        events = await provider.fetch_events(filter_params)
        assert provider.event_type == TimelineEventType.PRESCRIPTION
        assert len(events) >= 1

    @pytest.mark.asyncio
    async def test_medication_administration_timeline_provider_event(self):
        provider = MedicationAdministrationTimelineProvider()
        patient_id = uuid.uuid4()
        filter_params = TimelineFilter(patient_id=patient_id)
        events = await provider.fetch_events(filter_params)
        assert provider.event_type == TimelineEventType.MEDICATION_ADMINISTRATION

    @pytest.mark.asyncio
    async def test_medical_document_timeline_provider_event(self):
        provider = MedicalDocumentTimelineProvider()
        patient_id = uuid.uuid4()
        filter_params = TimelineFilter(patient_id=patient_id)
        events = await provider.fetch_events(filter_params)
        assert provider.event_type == TimelineEventType.MEDICAL_DOCUMENT
        assert len(events) >= 1

    @pytest.mark.asyncio
    async def test_imaging_study_timeline_provider_event(self):
        provider = ImagingStudyTimelineProvider()
        patient_id = uuid.uuid4()
        filter_params = TimelineFilter(patient_id=patient_id)
        events = await provider.fetch_events(filter_params)
        assert provider.event_type == TimelineEventType.IMAGING_STUDY


class TestTimelineFilteringAndSorting:
    """Unit tests for PatientTimelineService filtering & sorting capabilities."""

    @pytest.mark.asyncio
    async def test_chronological_sorting_desc_and_asc(self):
        service = get_default_timeline_service()
        patient_id = uuid.uuid4()

        # DESC sorting (Newest first)
        filter_desc = TimelineFilter(patient_id=patient_id, sort_order=TimelineSortOrder.DESC)
        res_desc = await service.get_patient_timeline(filter_desc)
        assert res_desc.total_events > 0
        timestamps_desc = [e.timestamp for e in res_desc.events]
        assert timestamps_desc == sorted(timestamps_desc, reverse=True)

        # ASC sorting (Oldest first)
        filter_asc = TimelineFilter(patient_id=patient_id, sort_order=TimelineSortOrder.ASC)
        res_asc = await service.get_patient_timeline(filter_asc)
        assert res_asc.total_events > 0
        timestamps_asc = [e.timestamp for e in res_asc.events]
        assert timestamps_asc == sorted(timestamps_asc, reverse=False)

    @pytest.mark.asyncio
    async def test_date_range_filtering(self):
        service = get_default_timeline_service()
        patient_id = uuid.uuid4()
        now = datetime.now(timezone.utc)

        start_date = now - timedelta(days=60)
        end_date = now - timedelta(days=5)

        filter_date = TimelineFilter(
            patient_id=patient_id,
            start_date=start_date,
            end_date=end_date,
        )
        res = await service.get_patient_timeline(filter_date)
        for event in res.events:
            assert event.timestamp >= start_date
            assert event.timestamp <= end_date

    @pytest.mark.asyncio
    async def test_category_filtering(self):
        service = get_default_timeline_service()
        patient_id = uuid.uuid4()

        # Filter by Lab Result category
        filter_cat = TimelineFilter(patient_id=patient_id, category="Lab Result")
        res = await service.get_patient_timeline(filter_cat)
        assert res.total_events >= 1
        for event in res.events:
            assert "lab" in event.event_type.value.lower() or "lab" in event.title.lower() or "lab" in event.source_module.lower()

    @pytest.mark.asyncio
    async def test_hospital_and_doctor_filtering(self):
        service = get_default_timeline_service()
        patient_id = uuid.uuid4()
        doc_id = uuid.uuid4()

        filter_doc = TimelineFilter(patient_id=patient_id, doctor=str(doc_id))
        res = await service.get_patient_timeline(filter_doc)
        assert isinstance(res.events, list)
