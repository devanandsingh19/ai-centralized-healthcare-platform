"""
Unit tests for extended Patient Timeline Adapters & Chronological Service.

Tests Timeline Adapters for:
- Uploaded Documents (DOCUMENT_UPLOAD)
- OCR Completion (OCR_COMPLETION)
- Extracted Diagnoses (EXTRACTED_DIAGNOSIS)
- Extracted Medications (EXTRACTED_MEDICATION)
- Extracted Lab Results (EXTRACTED_LAB_RESULT)
- Document Reviews (DOCUMENT_REVIEW)
"""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
import pytest
from unittest.mock import AsyncMock, MagicMock

from app.schemas.core.patient_timeline import (
    TimelineEvent,
    TimelineEventType,
    TimelineFilter,
    TimelineSortOrder,
)
from app.services.timeline import (
    DocumentReviewTimelineAdapter,
    ExtractedDiagnosesTimelineAdapter,
    ExtractedLabResultsTimelineAdapter,
    ExtractedMedicationsTimelineAdapter,
    OCRCompletionTimelineAdapter,
    UploadedDocumentTimelineAdapter,
    get_default_timeline_service,
)


@pytest.mark.asyncio
async def test_uploaded_document_timeline_adapter():
    """Verify UploadedDocumentTimelineAdapter returns DOCUMENT_UPLOAD events."""
    adapter = UploadedDocumentTimelineAdapter()
    assert adapter.event_type == TimelineEventType.DOCUMENT_UPLOAD
    assert adapter.module_name == "uploaded_documents"

    patient_id = uuid.uuid4()
    filter_params = TimelineFilter(patient_id=patient_id)
    events = await adapter.fetch_events(filter_params)

    assert len(events) >= 1
    for ev in events:
        assert ev.event_type == TimelineEventType.DOCUMENT_UPLOAD
        assert ev.patient_id == patient_id
        assert "Uploaded Document" in ev.title or "Lab" in ev.title


@pytest.mark.asyncio
async def test_ocr_completion_timeline_adapter():
    """Verify OCRCompletionTimelineAdapter returns OCR_COMPLETION events."""
    adapter = OCRCompletionTimelineAdapter()
    assert adapter.event_type == TimelineEventType.OCR_COMPLETION
    assert adapter.module_name == "ocr_completion"

    patient_id = uuid.uuid4()
    filter_params = TimelineFilter(patient_id=patient_id)
    events = await adapter.fetch_events(filter_params)

    assert len(events) >= 1
    for ev in events:
        assert ev.event_type == TimelineEventType.OCR_COMPLETION
        assert ev.patient_id == patient_id
        assert "OCR" in ev.title


@pytest.mark.asyncio
async def test_extracted_diagnoses_timeline_adapter():
    """Verify ExtractedDiagnosesTimelineAdapter returns EXTRACTED_DIAGNOSIS events."""
    adapter = ExtractedDiagnosesTimelineAdapter()
    assert adapter.event_type == TimelineEventType.EXTRACTED_DIAGNOSIS
    assert adapter.module_name == "extracted_diagnoses"

    patient_id = uuid.uuid4()
    filter_params = TimelineFilter(patient_id=patient_id)
    events = await adapter.fetch_events(filter_params)

    assert len(events) >= 1
    for ev in events:
        assert ev.event_type == TimelineEventType.EXTRACTED_DIAGNOSIS
        assert ev.patient_id == patient_id
        assert "Diagnosis" in ev.title


@pytest.mark.asyncio
async def test_extracted_medications_timeline_adapter():
    """Verify ExtractedMedicationsTimelineAdapter returns EXTRACTED_MEDICATION events."""
    adapter = ExtractedMedicationsTimelineAdapter()
    assert adapter.event_type == TimelineEventType.EXTRACTED_MEDICATION
    assert adapter.module_name == "extracted_medications"

    patient_id = uuid.uuid4()
    filter_params = TimelineFilter(patient_id=patient_id)
    events = await adapter.fetch_events(filter_params)

    assert len(events) >= 1
    for ev in events:
        assert ev.event_type == TimelineEventType.EXTRACTED_MEDICATION
        assert ev.patient_id == patient_id
        assert "Medication" in ev.title


@pytest.mark.asyncio
async def test_extracted_lab_results_timeline_adapter():
    """Verify ExtractedLabResultsTimelineAdapter returns EXTRACTED_LAB_RESULT events."""
    adapter = ExtractedLabResultsTimelineAdapter()
    assert adapter.event_type == TimelineEventType.EXTRACTED_LAB_RESULT
    assert adapter.module_name == "extracted_lab_results"

    patient_id = uuid.uuid4()
    filter_params = TimelineFilter(patient_id=patient_id)
    events = await adapter.fetch_events(filter_params)

    assert len(events) >= 1
    for ev in events:
        assert ev.event_type == TimelineEventType.EXTRACTED_LAB_RESULT
        assert ev.patient_id == patient_id
        assert "Lab Result" in ev.title


@pytest.mark.asyncio
async def test_document_review_timeline_adapter():
    """Verify DocumentReviewTimelineAdapter returns DOCUMENT_REVIEW events."""
    adapter = DocumentReviewTimelineAdapter()
    assert adapter.event_type == TimelineEventType.DOCUMENT_REVIEW
    assert adapter.module_name == "document_reviews"

    patient_id = uuid.uuid4()
    filter_params = TimelineFilter(patient_id=patient_id)
    events = await adapter.fetch_events(filter_params)

    assert len(events) >= 1
    for ev in events:
        assert ev.event_type == TimelineEventType.DOCUMENT_REVIEW
        assert ev.patient_id == patient_id
        assert "Validation" in ev.title or "Audit" in ev.title


@pytest.mark.asyncio
async def test_unified_timeline_chronological_ordering():
    """Verify PatientTimelineService aggregates extended providers and sorts chronologically."""
    service = get_default_timeline_service()
    patient_id = uuid.uuid4()

    # Query with DESC sorting (newest first)
    filter_desc = TimelineFilter(
        patient_id=patient_id,
        sort_order=TimelineSortOrder.DESC,
        page_size=50,
    )
    res_desc = await service.get_patient_timeline(filter_desc)

    assert res_desc.patient_id == patient_id
    assert res_desc.total_events > 0
    
    # Assert timestamps are strictly sorted descending
    for i in range(len(res_desc.events) - 1):
        assert res_desc.events[i].timestamp >= res_desc.events[i + 1].timestamp

    # Query with ASC sorting (oldest first)
    filter_asc = TimelineFilter(
        patient_id=patient_id,
        sort_order=TimelineSortOrder.ASC,
        page_size=50,
    )
    res_asc = await service.get_patient_timeline(filter_asc)

    assert res_asc.patient_id == patient_id
    assert res_asc.total_events == res_desc.total_events

    # Assert timestamps are strictly sorted ascending
    for i in range(len(res_asc.events) - 1):
        assert res_asc.events[i].timestamp <= res_asc.events[i + 1].timestamp


@pytest.mark.asyncio
async def test_timeline_event_type_filtering():
    """Verify filtering by specific new timeline event types."""
    service = get_default_timeline_service()
    patient_id = uuid.uuid4()

    target_types = [
        TimelineEventType.DOCUMENT_UPLOAD,
        TimelineEventType.OCR_COMPLETION,
        TimelineEventType.EXTRACTED_DIAGNOSIS,
    ]
    filter_params = TimelineFilter(
        patient_id=patient_id,
        event_types=target_types,
    )
    res = await service.get_patient_timeline(filter_params)

    assert res.total_events > 0
    for ev in res.events:
        assert ev.event_type in target_types
