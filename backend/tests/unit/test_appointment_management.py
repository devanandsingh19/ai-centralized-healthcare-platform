"""
Unit tests for Appointment Management domain models and Pydantic DTO schemas.
"""

import uuid
from datetime import datetime, timedelta, timezone

import pytest

from app.models.core import (
    Appointment,
    AppointmentReminder,
    AppointmentStatus,
    AppointmentType,
)
from app.schemas.core import (
    AppointmentCreate,
    AppointmentRead,
    AppointmentReminderCreate,
    AppointmentReminderRead,
    AppointmentStatusCreate,
    AppointmentStatusRead,
    AppointmentTypeCreate,
    AppointmentTypeRead,
    AppointmentUpdate,
)


def test_appointment_type_model_and_schemas():
    """Verify AppointmentType ORM model and Pydantic DTO schemas."""
    type_id = uuid.uuid4()
    appt_type = AppointmentType(
        id=type_id,
        code="consultation",
        name="General Consultation",
        duration_minutes=30,
        description="Standard doctor consultation session",
        is_active=True,
    )

    assert appt_type.id == type_id
    assert appt_type.code == "consultation"
    assert appt_type.duration_minutes == 30

    create_dto = AppointmentTypeCreate(
        code="consultation",
        name="General Consultation",
        duration_minutes=30,
        is_active=True,
    )
    assert create_dto.code == "consultation"

    read_dto = AppointmentTypeRead(
        id=type_id,
        code="consultation",
        name="General Consultation",
        duration_minutes=30,
        is_active=True,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
        is_deleted=False,
    )
    assert read_dto.id == type_id


def test_appointment_status_model_and_schemas():
    """Verify AppointmentStatus ORM model and Pydantic DTO schemas."""
    status_id = uuid.uuid4()
    status = AppointmentStatus(
        id=status_id,
        code="scheduled",
        name="Scheduled",
        description="Appointment is booked and scheduled",
        is_terminal=False,
    )

    assert status.id == status_id
    assert status.code == "scheduled"
    assert status.is_terminal is False

    create_dto = AppointmentStatusCreate(
        code="scheduled",
        name="Scheduled",
        is_terminal=False,
    )
    assert create_dto.code == "scheduled"

    read_dto = AppointmentStatusRead(
        id=status_id,
        code="scheduled",
        name="Scheduled",
        is_terminal=False,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
        is_deleted=False,
    )
    assert read_dto.id == status_id


def test_appointment_booking_and_lifecycle():
    """Verify Appointment ORM model for booking, updating, cancelling, and rescheduling."""
    appt_id = uuid.uuid4()
    p_id = uuid.uuid4()
    doc_id = uuid.uuid4()
    hosp_id = uuid.uuid4()
    dept_id = uuid.uuid4()
    type_id = uuid.uuid4()
    now = datetime.now(timezone.utc)
    start_time = now + timedelta(days=1)
    end_time = start_time + timedelta(minutes=30)

    # Book Appointment
    appt = Appointment(
        id=appt_id,
        patient_id=p_id,
        doctor_id=doc_id,
        hospital_id=hosp_id,
        department_id=dept_id,
        appointment_type_id=type_id,
        appointment_type="consultation",
        status="scheduled",
        scheduled_start=start_time,
        scheduled_end=end_time,
        reason="Routine health checkup",
        notes="Patient requested morning slot",
    )

    assert appt.id == appt_id
    assert appt.patient_id == p_id
    assert appt.doctor_id == doc_id
    assert appt.hospital_id == hosp_id
    assert appt.department_id == dept_id
    assert appt.status == "scheduled"

    # Reschedule Appointment
    new_start = start_time + timedelta(days=2)
    new_end = new_start + timedelta(minutes=30)
    rescheduled_id = uuid.uuid4()

    rescheduled_appt = Appointment(
        id=rescheduled_id,
        patient_id=p_id,
        doctor_id=doc_id,
        hospital_id=hosp_id,
        department_id=dept_id,
        appointment_type_id=type_id,
        appointment_type="consultation",
        status="rescheduled",
        scheduled_start=new_start,
        scheduled_end=new_end,
        rescheduled_from_id=appt_id,
        reschedule_reason="Doctor unavailable on original date",
    )

    assert rescheduled_appt.rescheduled_from_id == appt_id
    assert rescheduled_appt.reschedule_reason == "Doctor unavailable on original date"

    # Cancel Appointment
    cancel_user = uuid.uuid4()
    appt.status = "cancelled"
    appt.cancellation_reason = "Patient conflict"
    appt.cancelled_at = now
    appt.cancelled_by = cancel_user

    assert appt.status == "cancelled"
    assert appt.cancellation_reason == "Patient conflict"
    assert appt.cancelled_by == cancel_user

    # DTO validation
    create_dto = AppointmentCreate(
        patient_id=p_id,
        doctor_id=doc_id,
        hospital_id=hosp_id,
        department_id=dept_id,
        appointment_type="consultation",
        status="scheduled",
        scheduled_start=start_time,
        scheduled_end=end_time,
        reason="Routine health checkup",
    )
    assert create_dto.patient_id == p_id
    assert create_dto.hospital_id == hosp_id

    read_dto = AppointmentRead(
        id=appt_id,
        patient_id=p_id,
        doctor_id=doc_id,
        hospital_id=hosp_id,
        department_id=dept_id,
        appointment_type="consultation",
        status="scheduled",
        scheduled_start=start_time,
        scheduled_end=end_time,
        created_at=now,
        updated_at=now,
        is_deleted=False,
    )
    assert read_dto.id == appt_id


def test_appointment_reminder_model_and_schemas():
    """Verify AppointmentReminder ORM model and Pydantic DTO schemas."""
    rem_id = uuid.uuid4()
    appt_id = uuid.uuid4()
    now = datetime.now(timezone.utc)
    scheduled_time = now + timedelta(hours=20)

    reminder = AppointmentReminder(
        id=rem_id,
        appointment_id=appt_id,
        reminder_type="sms",
        scheduled_time=scheduled_time,
        status="pending",
        notes="24-hour pre-appointment SMS reminder",
    )

    assert reminder.id == rem_id
    assert reminder.appointment_id == appt_id
    assert reminder.reminder_type == "sms"
    assert reminder.status == "pending"

    create_dto = AppointmentReminderCreate(
        appointment_id=appt_id,
        reminder_type="sms",
        scheduled_time=scheduled_time,
        status="pending",
    )
    assert create_dto.appointment_id == appt_id

    read_dto = AppointmentReminderRead(
        id=rem_id,
        appointment_id=appt_id,
        reminder_type="sms",
        scheduled_time=scheduled_time,
        status="pending",
        created_at=now,
        updated_at=now,
        is_deleted=False,
    )
    assert read_dto.id == rem_id
