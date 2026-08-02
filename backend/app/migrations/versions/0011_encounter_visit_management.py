"""Sprint 5: Encounter and Visit Management database schema.

Revision ID: 0011_encounter_visit_management
Revises: 0010_enterprise_patient_search_indexes
Create Date: 2026-08-02 11:00:00.000000

"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '0011_encounter_visit_management'
down_revision = '0010_enterprise_patient_search_indexes'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # 1. Create core.visit_types
    op.create_table(
        'visit_types',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('code', sa.String(length=50), nullable=False, comment='Unique code (e.g. outpatient, inpatient, emergency, telemedicine, home_visit)'),
        sa.Column('name', sa.String(length=100), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('updated_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_visit_types')),
        sa.UniqueConstraint('code', name=op.f('uq_visit_types_code')),
        schema='core',
    )
    op.create_index(op.f('idx_core_visit_types_code'), 'visit_types', ['code'], unique=True, schema='core')
    op.create_index(op.f('idx_core_visit_types_is_active'), 'visit_types', ['is_active'], unique=False, schema='core')

    # 2. Create core.encounter_statuses
    op.create_table(
        'encounter_statuses',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('code', sa.String(length=50), nullable=False, comment='Unique code (e.g. planned, arrived, in_progress, on_hold, completed, cancelled, discharged)'),
        sa.Column('name', sa.String(length=100), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('updated_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_encounter_statuses')),
        sa.UniqueConstraint('code', name=op.f('uq_encounter_statuses_code')),
        schema='core',
    )
    op.create_index(op.f('idx_core_encounter_statuses_code'), 'encounter_statuses', ['code'], unique=True, schema='core')
    op.create_index(op.f('idx_core_encounter_statuses_is_active'), 'encounter_statuses', ['is_active'], unique=False, schema='core')

    # 3. Create core.visits
    op.create_table(
        'visits',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('patient_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('hospital_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('visit_type_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('visit_number', sa.String(length=50), nullable=True),
        sa.Column('start_date', sa.DateTime(timezone=True), nullable=False),
        sa.Column('end_date', sa.DateTime(timezone=True), nullable=True),
        sa.Column('reason_for_visit', sa.Text(), nullable=True),
        sa.Column('status', sa.String(length=50), nullable=False, server_default='planned'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('updated_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['patient_id'], ['core.patients.id'], name=op.f('fk_visits_patient_id_patients'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['hospital_id'], ['integration.hospitals.id'], name=op.f('fk_visits_hospital_id_hospitals'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['visit_type_id'], ['core.visit_types.id'], name=op.f('fk_visits_visit_type_id_visit_types'), ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_visits')),
        schema='core',
    )
    op.create_index(op.f('idx_core_visits_patient_id'), 'visits', ['patient_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_visits_hospital_id'), 'visits', ['hospital_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_visits_visit_type_id'), 'visits', ['visit_type_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_visits_visit_number'), 'visits', ['visit_number'], unique=False, schema='core')
    op.create_index(op.f('idx_core_visits_start_date'), 'visits', ['start_date'], unique=False, schema='core')
    op.create_index(op.f('idx_core_visits_status'), 'visits', ['status'], unique=False, schema='core')

    # 4. Create core.encounters
    op.create_table(
        'encounters',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('patient_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('doctor_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('hospital_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('department_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('visit_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('visit_type_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('status_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('encounter_type', sa.String(length=30), nullable=False, server_default='outpatient', comment='Type: outpatient, inpatient, emergency, telemedicine, home_visit, teleconsultation, day_case'),
        sa.Column('status', sa.String(length=20), nullable=False, server_default='planned', comment='Status: planned, arrived, in_progress, on_hold, completed, cancelled, discharged'),
        sa.Column('priority', sa.String(length=20), nullable=True, comment='Priority: routine, urgent, emergency, stat'),
        sa.Column('admission_date', sa.DateTime(timezone=True), nullable=True),
        sa.Column('discharge_date', sa.DateTime(timezone=True), nullable=True),
        sa.Column('chief_complaint', sa.Text(), nullable=True),
        sa.Column('discharge_summary', sa.Text(), nullable=True),
        sa.Column('discharge_disposition', sa.String(length=50), nullable=True),
        sa.Column('length_of_stay_days', sa.Integer(), nullable=True),
        sa.Column('source_system_id', sa.String(length=255), nullable=True),
        sa.Column('source_hospital_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('updated_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("encounter_type IN ('outpatient', 'inpatient', 'emergency', 'telemedicine', 'home_visit', 'teleconsultation', 'day_case')", name=op.f('ck_encounters_encounter_type')),
        sa.CheckConstraint("status IN ('planned', 'arrived', 'in_progress', 'on_hold', 'completed', 'cancelled', 'discharged')", name=op.f('ck_encounters_status')),
        sa.CheckConstraint("priority IS NULL OR priority IN ('routine', 'urgent', 'emergency', 'stat')", name=op.f('ck_encounters_priority')),
        sa.ForeignKeyConstraint(['patient_id'], ['core.patients.id'], name=op.f('fk_encounters_patient_id_patients'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['doctor_id'], ['security.users.id'], name=op.f('fk_encounters_doctor_id_users'), ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['hospital_id'], ['integration.hospitals.id'], name=op.f('fk_encounters_hospital_id_hospitals'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['department_id'], ['integration.departments.id'], name=op.f('fk_encounters_department_id_departments'), ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['visit_id'], ['core.visits.id'], name=op.f('fk_encounters_visit_id_visits'), ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['visit_type_id'], ['core.visit_types.id'], name=op.f('fk_encounters_visit_type_id_visit_types'), ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['status_id'], ['core.encounter_statuses.id'], name=op.f('fk_encounters_status_id_encounter_statuses'), ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['source_hospital_id'], ['integration.hospitals.id'], name=op.f('fk_encounters_source_hospital_id_hospitals'), ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_encounters')),
        schema='core',
    )
    op.create_index(op.f('idx_core_encounters_patient_id'), 'encounters', ['patient_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_encounters_doctor_id'), 'encounters', ['doctor_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_encounters_hospital_id'), 'encounters', ['hospital_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_encounters_visit_id'), 'encounters', ['visit_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_encounters_visit_type_id'), 'encounters', ['visit_type_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_encounters_status_id'), 'encounters', ['status_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_encounters_encounter_type'), 'encounters', ['encounter_type'], unique=False, schema='core')
    op.create_index(op.f('idx_core_encounters_status'), 'encounters', ['status'], unique=False, schema='core')
    op.create_index(op.f('idx_core_encounters_priority'), 'encounters', ['priority'], unique=False, schema='core')
    op.create_index(op.f('idx_core_encounters_admission_date'), 'encounters', ['admission_date'], unique=False, schema='core')
    op.create_index(op.f('idx_encounters_source'), 'encounters', ['source_hospital_id', 'source_system_id'], unique=False, schema='core')

    # 5. Create core.encounter_participants
    op.create_table(
        'encounter_participants',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('encounter_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('participant_type', sa.String(length=50), nullable=False, server_default='primary_provider', comment='Type: primary_provider, secondary_provider, consultant, admitting_physician, discharging_physician, nurse, translator, emergency_contact'),
        sa.Column('status', sa.String(length=20), nullable=False, server_default='active'),
        sa.Column('start_time', sa.DateTime(timezone=True), nullable=True),
        sa.Column('end_time', sa.DateTime(timezone=True), nullable=True),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('updated_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['encounter_id'], ['core.encounters.id'], name=op.f('fk_encounter_participants_encounter_id_encounters'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['user_id'], ['security.users.id'], name=op.f('fk_encounter_participants_user_id_users'), ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_encounter_participants')),
        schema='core',
    )
    op.create_index(op.f('idx_core_encounter_participants_encounter_id'), 'encounter_participants', ['encounter_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_encounter_participants_user_id'), 'encounter_participants', ['user_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_encounter_participants_participant_type'), 'encounter_participants', ['participant_type'], unique=False, schema='core')


def downgrade() -> None:
    # 5. Drop core.encounter_participants
    op.drop_index(op.f('idx_core_encounter_participants_participant_type'), table_name='encounter_participants', schema='core')
    op.drop_index(op.f('idx_core_encounter_participants_user_id'), table_name='encounter_participants', schema='core')
    op.drop_index(op.f('idx_core_encounter_participants_encounter_id'), table_name='encounter_participants', schema='core')
    op.drop_table('encounter_participants', schema='core')

    # 4. Drop core.encounters
    op.drop_index(op.f('idx_encounters_source'), table_name='encounters', schema='core')
    op.drop_index(op.f('idx_core_encounters_admission_date'), table_name='encounters', schema='core')
    op.drop_index(op.f('idx_core_encounters_priority'), table_name='encounters', schema='core')
    op.drop_index(op.f('idx_core_encounters_status'), table_name='encounters', schema='core')
    op.drop_index(op.f('idx_core_encounters_encounter_type'), table_name='encounters', schema='core')
    op.drop_index(op.f('idx_core_encounters_status_id'), table_name='encounters', schema='core')
    op.drop_index(op.f('idx_core_encounters_visit_type_id'), table_name='encounters', schema='core')
    op.drop_index(op.f('idx_core_encounters_visit_id'), table_name='encounters', schema='core')
    op.drop_index(op.f('idx_core_encounters_hospital_id'), table_name='encounters', schema='core')
    op.drop_index(op.f('idx_core_encounters_doctor_id'), table_name='encounters', schema='core')
    op.drop_index(op.f('idx_core_encounters_patient_id'), table_name='encounters', schema='core')
    op.drop_table('encounters', schema='core')

    # 3. Drop core.visits
    op.drop_index(op.f('idx_core_visits_status'), table_name='visits', schema='core')
    op.drop_index(op.f('idx_core_visits_start_date'), table_name='visits', schema='core')
    op.drop_index(op.f('idx_core_visits_visit_number'), table_name='visits', schema='core')
    op.drop_index(op.f('idx_core_visits_visit_type_id'), table_name='visits', schema='core')
    op.drop_index(op.f('idx_core_visits_hospital_id'), table_name='visits', schema='core')
    op.drop_index(op.f('idx_core_visits_patient_id'), table_name='visits', schema='core')
    op.drop_table('visits', schema='core')

    # 2. Drop core.encounter_statuses
    op.drop_index(op.f('idx_core_encounter_statuses_is_active'), table_name='encounter_statuses', schema='core')
    op.drop_index(op.f('idx_core_encounter_statuses_code'), table_name='encounter_statuses', schema='core')
    op.drop_table('encounter_statuses', schema='core')

    # 1. Drop core.visit_types
    op.drop_index(op.f('idx_core_visit_types_is_active'), table_name='visit_types', schema='core')
    op.drop_index(op.f('idx_core_visit_types_code'), table_name='visit_types', schema='core')
    op.drop_table('visit_types', schema='core')
