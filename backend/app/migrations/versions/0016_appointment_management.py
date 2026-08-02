"""Sprint 5: Appointment Management database schema.

Revision ID: 0016_appointment_management
Revises: 0015_clinical_observations
Create Date: 2026-08-02 13:30:00.000000

"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '0016_appointment_management'
down_revision = '0015_clinical_observations'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # 1. Create core.appointment_types
    op.create_table(
        'appointment_types',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('code', sa.String(length=50), nullable=False, comment='Type code (consultation, follow_up, procedure, lab, imaging, vaccination, teleconsult)'),
        sa.Column('name', sa.String(length=100), nullable=False),
        sa.Column('duration_minutes', sa.Integer(), nullable=False, server_default='30'),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('updated_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_appointment_types')),
        sa.UniqueConstraint('code', name=op.f('uq_appointment_types_code')),
        schema='core',
    )
    op.create_index(op.f('idx_core_appt_types_code'), 'appointment_types', ['code'], unique=True, schema='core')
    op.create_index(op.f('idx_core_appt_types_is_active'), 'appointment_types', ['is_active'], unique=False, schema='core')

    # 2. Create core.appointment_statuses
    op.create_table(
        'appointment_statuses',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('code', sa.String(length=50), nullable=False, comment='Status code: scheduled, confirmed, checked_in, in_progress, completed, cancelled, no_show, rescheduled'),
        sa.Column('name', sa.String(length=100), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('is_terminal', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('updated_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_appointment_statuses')),
        sa.UniqueConstraint('code', name=op.f('uq_appointment_statuses_code')),
        schema='core',
    )
    op.create_index(op.f('idx_core_appt_statuses_code'), 'appointment_statuses', ['code'], unique=True, schema='core')

    # 3. Create core.appointments
    op.create_table(
        'appointments',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('patient_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('doctor_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('hospital_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('department_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('encounter_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('appointment_type_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('appointment_type', sa.String(length=30), nullable=False, server_default='consultation', comment='Type: consultation, follow_up, procedure, lab, imaging, vaccination, teleconsult'),
        sa.Column('status', sa.String(length=20), nullable=False, server_default='scheduled', comment='Status: scheduled, confirmed, checked_in, in_progress, completed, cancelled, no_show, rescheduled'),
        sa.Column('scheduled_start', sa.DateTime(timezone=True), nullable=False),
        sa.Column('scheduled_end', sa.DateTime(timezone=True), nullable=False),
        sa.Column('actual_start', sa.DateTime(timezone=True), nullable=True),
        sa.Column('actual_end', sa.DateTime(timezone=True), nullable=True),
        sa.Column('reason', sa.Text(), nullable=True),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('cancellation_reason', sa.Text(), nullable=True),
        sa.Column('cancelled_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('cancelled_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('rescheduled_from_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('reschedule_reason', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('updated_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("appointment_type IN ('consultation', 'follow_up', 'procedure', 'lab', 'imaging', 'vaccination', 'teleconsult')", name=op.f('ck_appointments_appointment_type')),
        sa.CheckConstraint("status IN ('scheduled', 'confirmed', 'checked_in', 'in_progress', 'completed', 'cancelled', 'no_show', 'rescheduled')", name=op.f('ck_appointments_status')),
        sa.ForeignKeyConstraint(['patient_id'], ['core.patients.id'], name=op.f('fk_appointments_patient_id_patients'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['doctor_id'], ['security.users.id'], name=op.f('fk_appointments_doctor_id_users'), ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['hospital_id'], ['integration.hospitals.id'], name=op.f('fk_appointments_hospital_id_hospitals'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['department_id'], ['integration.departments.id'], name=op.f('fk_appointments_department_id_departments'), ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['encounter_id'], ['core.encounters.id'], name=op.f('fk_appointments_encounter_id_encounters'), ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['appointment_type_id'], ['core.appointment_types.id'], name=op.f('fk_appointments_appointment_type_id_appointment_types'), ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['cancelled_by'], ['security.users.id'], name=op.f('fk_appointments_cancelled_by_users'), ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['rescheduled_from_id'], ['core.appointments.id'], name=op.f('fk_appointments_rescheduled_from_id_appointments'), ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_appointments')),
        schema='core',
    )
    op.create_index(op.f('idx_core_appointments_patient_id'), 'appointments', ['patient_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_appointments_doctor_id'), 'appointments', ['doctor_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_appointments_hospital_id'), 'appointments', ['hospital_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_appointments_department_id'), 'appointments', ['department_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_appointments_encounter_id'), 'appointments', ['encounter_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_appointments_appointment_type_id'), 'appointments', ['appointment_type_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_appointments_appointment_type'), 'appointments', ['appointment_type'], unique=False, schema='core')
    op.create_index(op.f('idx_core_appointments_status'), 'appointments', ['status'], unique=False, schema='core')
    op.create_index(op.f('idx_core_appointments_scheduled_start'), 'appointments', ['scheduled_start'], unique=False, schema='core')
    op.create_index(op.f('idx_core_appointments_scheduled_end'), 'appointments', ['scheduled_end'], unique=False, schema='core')
    op.create_index(op.f('idx_core_appointments_rescheduled_from_id'), 'appointments', ['rescheduled_from_id'], unique=False, schema='core')

    # 4. Create core.appointment_reminders
    op.create_table(
        'appointment_reminders',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('appointment_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('reminder_type', sa.String(length=30), nullable=False, server_default='sms', comment='Type: sms, email, push, phone_call'),
        sa.Column('scheduled_time', sa.DateTime(timezone=True), nullable=False),
        sa.Column('status', sa.String(length=20), nullable=False, server_default='pending', comment='Status: pending, sent, failed, cancelled'),
        sa.Column('sent_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('updated_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("reminder_type IN ('sms', 'email', 'push', 'phone_call')", name=op.f('ck_appointment_reminders_reminder_type')),
        sa.CheckConstraint("status IN ('pending', 'sent', 'failed', 'cancelled')", name=op.f('ck_appointment_reminders_status')),
        sa.ForeignKeyConstraint(['appointment_id'], ['core.appointments.id'], name=op.f('fk_appointment_reminders_appointment_id_appointments'), ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_appointment_reminders')),
        schema='core',
    )
    op.create_index(op.f('idx_core_appt_reminders_appointment_id'), 'appointment_reminders', ['appointment_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_appt_reminders_reminder_type'), 'appointment_reminders', ['reminder_type'], unique=False, schema='core')
    op.create_index(op.f('idx_core_appt_reminders_scheduled_time'), 'appointment_reminders', ['scheduled_time'], unique=False, schema='core')
    op.create_index(op.f('idx_core_appt_reminders_status'), 'appointment_reminders', ['status'], unique=False, schema='core')


def downgrade() -> None:
    # 4. Drop core.appointment_reminders
    op.drop_index(op.f('idx_core_appt_reminders_status'), table_name='appointment_reminders', schema='core')
    op.drop_index(op.f('idx_core_appt_reminders_scheduled_time'), table_name='appointment_reminders', schema='core')
    op.drop_index(op.f('idx_core_appt_reminders_reminder_type'), table_name='appointment_reminders', schema='core')
    op.drop_index(op.f('idx_core_appt_reminders_appointment_id'), table_name='appointment_reminders', schema='core')
    op.drop_table('appointment_reminders', schema='core')

    # 3. Drop core.appointments
    op.drop_index(op.f('idx_core_appointments_rescheduled_from_id'), table_name='appointments', schema='core')
    op.drop_index(op.f('idx_core_appointments_scheduled_end'), table_name='appointments', schema='core')
    op.drop_index(op.f('idx_core_appointments_scheduled_start'), table_name='appointments', schema='core')
    op.drop_index(op.f('idx_core_appointments_status'), table_name='appointments', schema='core')
    op.drop_index(op.f('idx_core_appointments_appointment_type'), table_name='appointments', schema='core')
    op.drop_index(op.f('idx_core_appointments_appointment_type_id'), table_name='appointments', schema='core')
    op.drop_index(op.f('idx_core_appointments_encounter_id'), table_name='appointments', schema='core')
    op.drop_index(op.f('idx_core_appointments_department_id'), table_name='appointments', schema='core')
    op.drop_index(op.f('idx_core_appointments_hospital_id'), table_name='appointments', schema='core')
    op.drop_index(op.f('idx_core_appointments_doctor_id'), table_name='appointments', schema='core')
    op.drop_index(op.f('idx_core_appointments_patient_id'), table_name='appointments', schema='core')
    op.drop_table('appointments', schema='core')

    # 2. Drop core.appointment_statuses
    op.drop_index(op.f('idx_core_appt_statuses_code'), table_name='appointment_statuses', schema='core')
    op.drop_table('appointment_statuses', schema='core')

    # 1. Drop core.appointment_types
    op.drop_index(op.f('idx_core_appt_types_is_active'), table_name='appointment_types', schema='core')
    op.drop_index(op.f('idx_core_appt_types_code'), table_name='appointment_types', schema='core')
    op.drop_table('appointment_types', schema='core')
