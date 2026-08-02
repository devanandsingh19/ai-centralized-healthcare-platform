"""Sprint 5: Diagnosis Management database schema.

Revision ID: 0013_diagnosis_management
Revises: 0012_medical_records_clinical_documentation
Create Date: 2026-08-02 12:00:00.000000

"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '0013_diagnosis_management'
down_revision = '0012_medical_records_clinical_documentation'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # 1. Create core.diagnosis_categories
    op.create_table(
        'diagnosis_categories',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('code', sa.String(length=50), nullable=False, comment='Unique code (e.g. infectious, cardiovascular, chronic, acute)'),
        sa.Column('name', sa.String(length=100), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('updated_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_diagnosis_categories')),
        sa.UniqueConstraint('code', name=op.f('uq_diagnosis_categories_code')),
        schema='core',
    )
    op.create_index(op.f('idx_core_diagnosis_categories_code'), 'diagnosis_categories', ['code'], unique=True, schema='core')
    op.create_index(op.f('idx_core_diagnosis_categories_is_active'), 'diagnosis_categories', ['is_active'], unique=False, schema='core')

    # 2. Create core.diagnoses
    op.create_table(
        'diagnoses',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('encounter_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('patient_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('doctor_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('category_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('icd10_code', sa.String(length=20), nullable=False),
        sa.Column('icd10_description', sa.String(length=500), nullable=False),
        sa.Column('snomed_code', sa.String(length=20), nullable=True),
        sa.Column('diagnosis_type', sa.String(length=20), nullable=False, server_default='primary', comment='Type: primary, secondary, admitting, discharge, differential'),
        sa.Column('severity', sa.String(length=20), nullable=True, comment='Severity: mild, moderate, severe, critical'),
        sa.Column('clinical_status', sa.String(length=20), nullable=False, server_default='active', comment='Status: active, recurrence, relapse, inactive, remission, resolved'),
        sa.Column('is_chronic', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('diagnosis_date', sa.Date(), nullable=True),
        sa.Column('onset_date', sa.Date(), nullable=True),
        sa.Column('resolution_date', sa.Date(), nullable=True),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('updated_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("diagnosis_type IN ('primary', 'secondary', 'admitting', 'discharge', 'differential')", name=op.f('ck_diagnoses_diagnosis_type')),
        sa.CheckConstraint("severity IS NULL OR severity IN ('mild', 'moderate', 'severe', 'critical')", name=op.f('ck_diagnoses_severity')),
        sa.CheckConstraint("clinical_status IN ('active', 'recurrence', 'relapse', 'inactive', 'remission', 'resolved')", name=op.f('ck_diagnoses_clinical_status')),
        sa.ForeignKeyConstraint(['encounter_id'], ['core.encounters.id'], name=op.f('fk_diagnoses_encounter_id_encounters'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['patient_id'], ['core.patients.id'], name=op.f('fk_diagnoses_patient_id_patients'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['doctor_id'], ['security.users.id'], name=op.f('fk_diagnoses_doctor_id_users'), ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['category_id'], ['core.diagnosis_categories.id'], name=op.f('fk_diagnoses_category_id_diagnosis_categories'), ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_diagnoses')),
        schema='core',
    )
    op.create_index(op.f('idx_core_diagnoses_encounter_id'), 'diagnoses', ['encounter_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_diagnoses_patient_id'), 'diagnoses', ['patient_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_diagnoses_doctor_id'), 'diagnoses', ['doctor_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_diagnoses_category_id'), 'diagnoses', ['category_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_diagnoses_icd10_code'), 'diagnoses', ['icd10_code'], unique=False, schema='core')
    op.create_index(op.f('idx_core_diagnoses_diagnosis_type'), 'diagnoses', ['diagnosis_type'], unique=False, schema='core')
    op.create_index(op.f('idx_core_diagnoses_clinical_status'), 'diagnoses', ['clinical_status'], unique=False, schema='core')
    op.create_index(op.f('idx_core_diagnoses_is_chronic'), 'diagnoses', ['is_chronic'], unique=False, schema='core')

    # 3. Create core.problem_lists
    op.create_table(
        'problem_lists',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('patient_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('diagnosis_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('problem_name', sa.String(length=200), nullable=False),
        sa.Column('icd10_code', sa.String(length=20), nullable=True),
        sa.Column('snomed_code', sa.String(length=20), nullable=True),
        sa.Column('status', sa.String(length=20), nullable=False, server_default='active', comment='Status: active, resolved, inactive, recurrent'),
        sa.Column('is_chronic', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('onset_date', sa.Date(), nullable=True),
        sa.Column('resolved_date', sa.Date(), nullable=True),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('updated_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("status IN ('active', 'resolved', 'inactive', 'recurrent')", name=op.f('ck_problem_lists_status')),
        sa.ForeignKeyConstraint(['patient_id'], ['core.patients.id'], name=op.f('fk_problem_lists_patient_id_patients'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['diagnosis_id'], ['core.diagnoses.id'], name=op.f('fk_problem_lists_diagnosis_id_diagnoses'), ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_problem_lists')),
        schema='core',
    )
    op.create_index(op.f('idx_core_problem_lists_patient_id'), 'problem_lists', ['patient_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_problem_lists_diagnosis_id'), 'problem_lists', ['diagnosis_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_problem_lists_problem_name'), 'problem_lists', ['problem_name'], unique=False, schema='core')
    op.create_index(op.f('idx_core_problem_lists_icd10_code'), 'problem_lists', ['icd10_code'], unique=False, schema='core')
    op.create_index(op.f('idx_core_problem_lists_status'), 'problem_lists', ['status'], unique=False, schema='core')
    op.create_index(op.f('idx_core_problem_lists_is_chronic'), 'problem_lists', ['is_chronic'], unique=False, schema='core')

    # 4. Create core.diagnosis_history
    op.create_table(
        'diagnosis_history',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('diagnosis_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('changed_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('previous_status', sa.String(length=20), nullable=True),
        sa.Column('new_status', sa.String(length=20), nullable=False),
        sa.Column('previous_diagnosis_type', sa.String(length=20), nullable=True),
        sa.Column('new_diagnosis_type', sa.String(length=20), nullable=True),
        sa.Column('change_reason', sa.Text(), nullable=True),
        sa.Column('changed_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('updated_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['diagnosis_id'], ['core.diagnoses.id'], name=op.f('fk_diagnosis_history_diagnosis_id_diagnoses'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['changed_by'], ['security.users.id'], name=op.f('fk_diagnosis_history_changed_by_users'), ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_diagnosis_history')),
        schema='core',
    )
    op.create_index(op.f('idx_core_diagnosis_history_diagnosis_id'), 'diagnosis_history', ['diagnosis_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_diagnosis_history_changed_by'), 'diagnosis_history', ['changed_by'], unique=False, schema='core')


def downgrade() -> None:
    # 4. Drop core.diagnosis_history
    op.drop_index(op.f('idx_core_diagnosis_history_changed_by'), table_name='diagnosis_history', schema='core')
    op.drop_index(op.f('idx_core_diagnosis_history_diagnosis_id'), table_name='diagnosis_history', schema='core')
    op.drop_table('diagnosis_history', schema='core')

    # 3. Drop core.problem_lists
    op.drop_index(op.f('idx_core_problem_lists_is_chronic'), table_name='problem_lists', schema='core')
    op.drop_index(op.f('idx_core_problem_lists_status'), table_name='problem_lists', schema='core')
    op.drop_index(op.f('idx_core_problem_lists_icd10_code'), table_name='problem_lists', schema='core')
    op.drop_index(op.f('idx_core_problem_lists_problem_name'), table_name='problem_lists', schema='core')
    op.drop_index(op.f('idx_core_problem_lists_diagnosis_id'), table_name='problem_lists', schema='core')
    op.drop_index(op.f('idx_core_problem_lists_patient_id'), table_name='problem_lists', schema='core')
    op.drop_table('problem_lists', schema='core')

    # 2. Drop core.diagnoses
    op.drop_index(op.f('idx_core_diagnoses_is_chronic'), table_name='diagnoses', schema='core')
    op.drop_index(op.f('idx_core_diagnoses_clinical_status'), table_name='diagnoses', schema='core')
    op.drop_index(op.f('idx_core_diagnoses_diagnosis_type'), table_name='diagnoses', schema='core')
    op.drop_index(op.f('idx_core_diagnoses_icd10_code'), table_name='diagnoses', schema='core')
    op.drop_index(op.f('idx_core_diagnoses_category_id'), table_name='diagnoses', schema='core')
    op.drop_index(op.f('idx_core_diagnoses_doctor_id'), table_name='diagnoses', schema='core')
    op.drop_index(op.f('idx_core_diagnoses_patient_id'), table_name='diagnoses', schema='core')
    op.drop_index(op.f('idx_core_diagnoses_encounter_id'), table_name='diagnoses', schema='core')
    op.drop_table('diagnoses', schema='core')

    # 1. Drop core.diagnosis_categories
    op.drop_index(op.f('idx_core_diagnosis_categories_is_active'), table_name='diagnosis_categories', schema='core')
    op.drop_index(op.f('idx_core_diagnosis_categories_code'), table_name='diagnosis_categories', schema='core')
    op.drop_table('diagnosis_categories', schema='core')
