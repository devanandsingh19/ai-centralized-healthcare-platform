"""Sprint 5: Medical Records and Clinical Documentation database schema.

Revision ID: 0012_medical_records_clinical_documentation
Revises: 0011_encounter_visit_management
Create Date: 2026-08-02 11:30:00.000000

"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '0012_medical_records_clinical_documentation'
down_revision = '0011_encounter_visit_management'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # 1. Create core.medical_records
    op.create_table(
        'medical_records',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('patient_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('encounter_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('hospital_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('record_number', sa.String(length=50), nullable=True),
        sa.Column('record_date', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('status', sa.String(length=20), nullable=False, server_default='active', comment='Status: draft, active, finalized, amended, archived'),
        sa.Column('summary', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('updated_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['patient_id'], ['core.patients.id'], name=op.f('fk_medical_records_patient_id_patients'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['encounter_id'], ['core.encounters.id'], name=op.f('fk_medical_records_encounter_id_encounters'), ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['hospital_id'], ['integration.hospitals.id'], name=op.f('fk_medical_records_hospital_id_hospitals'), ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_medical_records')),
        sa.UniqueConstraint('record_number', name=op.f('uq_medical_records_record_number')),
        schema='core',
    )
    op.create_index(op.f('idx_core_medical_records_patient_id'), 'medical_records', ['patient_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_medical_records_encounter_id'), 'medical_records', ['encounter_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_medical_records_hospital_id'), 'medical_records', ['hospital_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_medical_records_record_number'), 'medical_records', ['record_number'], unique=True, schema='core')
    op.create_index(op.f('idx_core_medical_records_record_date'), 'medical_records', ['record_date'], unique=False, schema='core')
    op.create_index(op.f('idx_core_medical_records_status'), 'medical_records', ['status'], unique=False, schema='core')

    # 2. Create core.clinical_notes
    op.create_table(
        'clinical_notes',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('medical_record_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('encounter_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('patient_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('author_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('note_type', sa.String(length=30), nullable=False, server_default='progress', comment='Type: progress, admission, discharge, consultation, nursing, operative, pathology, soap'),
        sa.Column('title', sa.String(length=200), nullable=True),
        sa.Column('content', sa.Text(), nullable=False),
        sa.Column('content_format', sa.String(length=20), nullable=False, server_default='plain_text', comment='Format: plain_text, markdown, html'),
        sa.Column('is_addendum', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('parent_note_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('signed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('signed_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('updated_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("note_type IN ('progress', 'admission', 'discharge', 'consultation', 'nursing', 'operative', 'pathology', 'soap')", name=op.f('ck_clinical_notes_note_type')),
        sa.CheckConstraint("content_format IN ('plain_text', 'markdown', 'html')", name=op.f('ck_clinical_notes_content_format')),
        sa.ForeignKeyConstraint(['medical_record_id'], ['core.medical_records.id'], name=op.f('fk_clinical_notes_medical_record_id_medical_records'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['encounter_id'], ['core.encounters.id'], name=op.f('fk_clinical_notes_encounter_id_encounters'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['patient_id'], ['core.patients.id'], name=op.f('fk_clinical_notes_patient_id_patients'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['author_id'], ['security.users.id'], name=op.f('fk_clinical_notes_author_id_users'), ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['parent_note_id'], ['core.clinical_notes.id'], name=op.f('fk_clinical_notes_parent_note_id_clinical_notes'), ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['signed_by'], ['security.users.id'], name=op.f('fk_clinical_notes_signed_by_users'), ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_clinical_notes')),
        schema='core',
    )
    op.create_index(op.f('idx_core_clinical_notes_medical_record_id'), 'clinical_notes', ['medical_record_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_clinical_notes_encounter_id'), 'clinical_notes', ['encounter_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_clinical_notes_patient_id'), 'clinical_notes', ['patient_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_clinical_notes_author_id'), 'clinical_notes', ['author_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_clinical_notes_note_type'), 'clinical_notes', ['note_type'], unique=False, schema='core')

    # 3. Create core.soap_notes
    op.create_table(
        'soap_notes',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('medical_record_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('clinical_note_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('encounter_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('patient_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('author_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('subjective', sa.Text(), nullable=True),
        sa.Column('objective', sa.Text(), nullable=True),
        sa.Column('assessment', sa.Text(), nullable=True),
        sa.Column('plan', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('updated_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['medical_record_id'], ['core.medical_records.id'], name=op.f('fk_soap_notes_medical_record_id_medical_records'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['clinical_note_id'], ['core.clinical_notes.id'], name=op.f('fk_soap_notes_clinical_note_id_clinical_notes'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['encounter_id'], ['core.encounters.id'], name=op.f('fk_soap_notes_encounter_id_encounters'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['patient_id'], ['core.patients.id'], name=op.f('fk_soap_notes_patient_id_patients'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['author_id'], ['security.users.id'], name=op.f('fk_soap_notes_author_id_users'), ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_soap_notes')),
        sa.UniqueConstraint('clinical_note_id', name=op.f('uq_soap_notes_clinical_note_id')),
        schema='core',
    )
    op.create_index(op.f('idx_core_soap_notes_medical_record_id'), 'soap_notes', ['medical_record_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_soap_notes_clinical_note_id'), 'soap_notes', ['clinical_note_id'], unique=True, schema='core')
    op.create_index(op.f('idx_core_soap_notes_encounter_id'), 'soap_notes', ['encounter_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_soap_notes_patient_id'), 'soap_notes', ['patient_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_soap_notes_author_id'), 'soap_notes', ['author_id'], unique=False, schema='core')

    # 4. Create core.chief_complaints
    op.create_table(
        'chief_complaints',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('medical_record_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('encounter_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('patient_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('complaint_text', sa.Text(), nullable=False),
        sa.Column('duration', sa.String(length=50), nullable=True),
        sa.Column('onset', sa.String(length=100), nullable=True),
        sa.Column('severity', sa.String(length=20), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('updated_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("severity IS NULL OR severity IN ('mild', 'moderate', 'severe', 'unbearable')", name=op.f('ck_chief_complaints_severity')),
        sa.ForeignKeyConstraint(['medical_record_id'], ['core.medical_records.id'], name=op.f('fk_chief_complaints_medical_record_id_medical_records'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['encounter_id'], ['core.encounters.id'], name=op.f('fk_chief_complaints_encounter_id_encounters'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['patient_id'], ['core.patients.id'], name=op.f('fk_chief_complaints_patient_id_patients'), ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_chief_complaints')),
        schema='core',
    )
    op.create_index(op.f('idx_core_chief_complaints_medical_record_id'), 'chief_complaints', ['medical_record_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_chief_complaints_encounter_id'), 'chief_complaints', ['encounter_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_chief_complaints_patient_id'), 'chief_complaints', ['patient_id'], unique=False, schema='core')

    # 5. Create core.history_of_present_illness
    op.create_table(
        'history_of_present_illness',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('medical_record_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('encounter_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('patient_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('description', sa.Text(), nullable=False),
        sa.Column('location', sa.String(length=100), nullable=True),
        sa.Column('quality', sa.String(length=100), nullable=True),
        sa.Column('timing', sa.String(length=100), nullable=True),
        sa.Column('modifying_factors', sa.Text(), nullable=True),
        sa.Column('associated_symptoms', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('updated_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['medical_record_id'], ['core.medical_records.id'], name=op.f('fk_history_of_present_illness_medical_record_id_medical_records'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['encounter_id'], ['core.encounters.id'], name=op.f('fk_history_of_present_illness_encounter_id_encounters'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['patient_id'], ['core.patients.id'], name=op.f('fk_history_of_present_illness_patient_id_patients'), ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_history_of_present_illness')),
        schema='core',
    )
    op.create_index(op.f('idx_core_hpi_medical_record_id'), 'history_of_present_illness', ['medical_record_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_hpi_encounter_id'), 'history_of_present_illness', ['encounter_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_hpi_patient_id'), 'history_of_present_illness', ['patient_id'], unique=False, schema='core')

    # 6. Create core.past_medical_history
    op.create_table(
        'past_medical_history',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('medical_record_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('patient_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('condition_name', sa.String(length=200), nullable=False),
        sa.Column('icd10_code', sa.String(length=20), nullable=True),
        sa.Column('snomed_code', sa.String(length=20), nullable=True),
        sa.Column('diagnosis_date', sa.Date(), nullable=True),
        sa.Column('status', sa.String(length=20), nullable=False, server_default='active', comment='Status: active, resolved, inactive, recurrent'),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('updated_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("status IN ('active', 'resolved', 'inactive', 'recurrent')", name=op.f('ck_past_medical_history_status')),
        sa.ForeignKeyConstraint(['medical_record_id'], ['core.medical_records.id'], name=op.f('fk_past_medical_history_medical_record_id_medical_records'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['patient_id'], ['core.patients.id'], name=op.f('fk_past_medical_history_patient_id_patients'), ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_past_medical_history')),
        schema='core',
    )
    op.create_index(op.f('idx_core_pmh_medical_record_id'), 'past_medical_history', ['medical_record_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_pmh_patient_id'), 'past_medical_history', ['patient_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_pmh_condition_name'), 'past_medical_history', ['condition_name'], unique=False, schema='core')
    op.create_index(op.f('idx_core_pmh_icd10_code'), 'past_medical_history', ['icd10_code'], unique=False, schema='core')

    # 7. Create core.family_histories
    op.create_table(
        'family_histories',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('medical_record_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('patient_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('relationship', sa.String(length=50), nullable=False),
        sa.Column('condition_name', sa.String(length=200), nullable=False),
        sa.Column('icd10_code', sa.String(length=20), nullable=True),
        sa.Column('age_at_onset', sa.Integer(), nullable=True),
        sa.Column('is_deceased', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('cause_of_death', sa.String(length=200), nullable=True),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('updated_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['medical_record_id'], ['core.medical_records.id'], name=op.f('fk_family_histories_medical_record_id_medical_records'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['patient_id'], ['core.patients.id'], name=op.f('fk_family_histories_patient_id_patients'), ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_family_histories')),
        schema='core',
    )
    op.create_index(op.f('idx_core_family_histories_medical_record_id'), 'family_histories', ['medical_record_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_family_histories_patient_id'), 'family_histories', ['patient_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_family_histories_condition_name'), 'family_histories', ['condition_name'], unique=False, schema='core')

    # 8. Create core.social_histories
    op.create_table(
        'social_histories',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('medical_record_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('patient_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('tobacco_use', sa.String(length=50), nullable=True),
        sa.Column('alcohol_use', sa.String(length=50), nullable=True),
        sa.Column('substance_use', sa.String(length=100), nullable=True),
        sa.Column('occupation', sa.String(length=100), nullable=True),
        sa.Column('diet_description', sa.Text(), nullable=True),
        sa.Column('exercise_frequency', sa.String(length=50), nullable=True),
        sa.Column('living_situation', sa.String(length=100), nullable=True),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('updated_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['medical_record_id'], ['core.medical_records.id'], name=op.f('fk_social_histories_medical_record_id_medical_records'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['patient_id'], ['core.patients.id'], name=op.f('fk_social_histories_patient_id_patients'), ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_social_histories')),
        schema='core',
    )
    op.create_index(op.f('idx_core_social_histories_medical_record_id'), 'social_histories', ['medical_record_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_social_histories_patient_id'), 'social_histories', ['patient_id'], unique=False, schema='core')

    # 9. Create core.assessments
    op.create_table(
        'assessments',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('medical_record_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('encounter_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('patient_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('author_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('diagnosis_summary', sa.Text(), nullable=False),
        sa.Column('icd10_code', sa.String(length=20), nullable=True),
        sa.Column('clinical_impression', sa.Text(), nullable=True),
        sa.Column('severity', sa.String(length=20), nullable=True),
        sa.Column('status', sa.String(length=20), nullable=False, server_default='active', comment='Status: active, resolved, rule_out, provisional'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('updated_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("severity IS NULL OR severity IN ('mild', 'moderate', 'severe', 'critical')", name=op.f('ck_assessments_severity')),
        sa.CheckConstraint("status IN ('active', 'resolved', 'rule_out', 'provisional')", name=op.f('ck_assessments_status')),
        sa.ForeignKeyConstraint(['medical_record_id'], ['core.medical_records.id'], name=op.f('fk_assessments_medical_record_id_medical_records'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['encounter_id'], ['core.encounters.id'], name=op.f('fk_assessments_encounter_id_encounters'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['patient_id'], ['core.patients.id'], name=op.f('fk_assessments_patient_id_patients'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['author_id'], ['security.users.id'], name=op.f('fk_assessments_author_id_users'), ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_assessments')),
        schema='core',
    )
    op.create_index(op.f('idx_core_assessments_medical_record_id'), 'assessments', ['medical_record_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_assessments_encounter_id'), 'assessments', ['encounter_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_assessments_patient_id'), 'assessments', ['patient_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_assessments_author_id'), 'assessments', ['author_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_assessments_icd10_code'), 'assessments', ['icd10_code'], unique=False, schema='core')

    # 10. Create core.plans
    op.create_table(
        'plans',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('medical_record_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('encounter_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('patient_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('author_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('plan_text', sa.Text(), nullable=False),
        sa.Column('instructions', sa.Text(), nullable=True),
        sa.Column('follow_up_date', sa.Date(), nullable=True),
        sa.Column('status', sa.String(length=20), nullable=False, server_default='proposed', comment='Status: proposed, active, completed, cancelled'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('updated_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("status IN ('proposed', 'active', 'completed', 'cancelled')", name=op.f('ck_plans_status')),
        sa.ForeignKeyConstraint(['medical_record_id'], ['core.medical_records.id'], name=op.f('fk_plans_medical_record_id_medical_records'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['encounter_id'], ['core.encounters.id'], name=op.f('fk_plans_encounter_id_encounters'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['patient_id'], ['core.patients.id'], name=op.f('fk_plans_patient_id_patients'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['author_id'], ['security.users.id'], name=op.f('fk_plans_author_id_users'), ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_plans')),
        schema='core',
    )
    op.create_index(op.f('idx_core_plans_medical_record_id'), 'plans', ['medical_record_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_plans_encounter_id'), 'plans', ['encounter_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_plans_patient_id'), 'plans', ['patient_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_plans_author_id'), 'plans', ['author_id'], unique=False, schema='core')


def downgrade() -> None:
    # 10. Drop core.plans
    op.drop_index(op.f('idx_core_plans_author_id'), table_name='plans', schema='core')
    op.drop_index(op.f('idx_core_plans_patient_id'), table_name='plans', schema='core')
    op.drop_index(op.f('idx_core_plans_encounter_id'), table_name='plans', schema='core')
    op.drop_index(op.f('idx_core_plans_medical_record_id'), table_name='plans', schema='core')
    op.drop_table('plans', schema='core')

    # 9. Drop core.assessments
    op.drop_index(op.f('idx_core_assessments_icd10_code'), table_name='assessments', schema='core')
    op.drop_index(op.f('idx_core_assessments_author_id'), table_name='assessments', schema='core')
    op.drop_index(op.f('idx_core_assessments_patient_id'), table_name='assessments', schema='core')
    op.drop_index(op.f('idx_core_assessments_encounter_id'), table_name='assessments', schema='core')
    op.drop_index(op.f('idx_core_assessments_medical_record_id'), table_name='assessments', schema='core')
    op.drop_table('assessments', schema='core')

    # 8. Drop core.social_histories
    op.drop_index(op.f('idx_core_social_histories_patient_id'), table_name='social_histories', schema='core')
    op.drop_index(op.f('idx_core_social_histories_medical_record_id'), table_name='social_histories', schema='core')
    op.drop_table('social_histories', schema='core')

    # 7. Drop core.family_histories
    op.drop_index(op.f('idx_core_family_histories_condition_name'), table_name='family_histories', schema='core')
    op.drop_index(op.f('idx_core_family_histories_patient_id'), table_name='family_histories', schema='core')
    op.drop_index(op.f('idx_core_family_histories_medical_record_id'), table_name='family_histories', schema='core')
    op.drop_table('family_histories', schema='core')

    # 6. Drop core.past_medical_history
    op.drop_index(op.f('idx_core_pmh_icd10_code'), table_name='past_medical_history', schema='core')
    op.drop_index(op.f('idx_core_pmh_condition_name'), table_name='past_medical_history', schema='core')
    op.drop_index(op.f('idx_core_pmh_patient_id'), table_name='past_medical_history', schema='core')
    op.drop_index(op.f('idx_core_pmh_medical_record_id'), table_name='past_medical_history', schema='core')
    op.drop_table('past_medical_history', schema='core')

    # 5. Drop core.history_of_present_illness
    op.drop_index(op.f('idx_core_hpi_patient_id'), table_name='history_of_present_illness', schema='core')
    op.drop_index(op.f('idx_core_hpi_encounter_id'), table_name='history_of_present_illness', schema='core')
    op.drop_index(op.f('idx_core_hpi_medical_record_id'), table_name='history_of_present_illness', schema='core')
    op.drop_table('history_of_present_illness', schema='core')

    # 4. Drop core.chief_complaints
    op.drop_index(op.f('idx_core_chief_complaints_patient_id'), table_name='chief_complaints', schema='core')
    op.drop_index(op.f('idx_core_chief_complaints_encounter_id'), table_name='chief_complaints', schema='core')
    op.drop_index(op.f('idx_core_chief_complaints_medical_record_id'), table_name='chief_complaints', schema='core')
    op.drop_table('chief_complaints', schema='core')

    # 3. Drop core.soap_notes
    op.drop_index(op.f('idx_core_soap_notes_author_id'), table_name='soap_notes', schema='core')
    op.drop_index(op.f('idx_core_soap_notes_patient_id'), table_name='soap_notes', schema='core')
    op.drop_index(op.f('idx_core_soap_notes_encounter_id'), table_name='soap_notes', schema='core')
    op.drop_index(op.f('idx_core_soap_notes_clinical_note_id'), table_name='soap_notes', schema='core')
    op.drop_index(op.f('idx_core_soap_notes_medical_record_id'), table_name='soap_notes', schema='core')
    op.drop_table('soap_notes', schema='core')

    # 2. Drop core.clinical_notes
    op.drop_index(op.f('idx_core_clinical_notes_note_type'), table_name='clinical_notes', schema='core')
    op.drop_index(op.f('idx_core_clinical_notes_author_id'), table_name='clinical_notes', schema='core')
    op.drop_index(op.f('idx_core_clinical_notes_patient_id'), table_name='clinical_notes', schema='core')
    op.drop_index(op.f('idx_core_clinical_notes_encounter_id'), table_name='clinical_notes', schema='core')
    op.drop_index(op.f('idx_core_clinical_notes_medical_record_id'), table_name='clinical_notes', schema='core')
    op.drop_table('clinical_notes', schema='core')

    # 1. Drop core.medical_records
    op.drop_index(op.f('idx_core_medical_records_status'), table_name='medical_records', schema='core')
    op.drop_index(op.f('idx_core_medical_records_record_date'), table_name='medical_records', schema='core')
    op.drop_index(op.f('idx_core_medical_records_record_number'), table_name='medical_records', schema='core')
    op.drop_index(op.f('idx_core_medical_records_hospital_id'), table_name='medical_records', schema='core')
    op.drop_index(op.f('idx_core_medical_records_encounter_id'), table_name='medical_records', schema='core')
    op.drop_index(op.f('idx_core_medical_records_patient_id'), table_name='medical_records', schema='core')
    op.drop_table('medical_records', schema='core')
