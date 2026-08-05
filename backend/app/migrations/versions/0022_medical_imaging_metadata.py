"""Sprint 6: Medical Imaging Metadata database schema.

Revision ID: 0022_medical_imaging_metadata
Revises: 0021_medical_document_management
Create Date: 2026-08-05 19:40:00.000000

"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '0022_medical_imaging_metadata'
down_revision = '0021_medical_document_management'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # 1. Create core.imaging_studies
    op.create_table(
        'imaging_studies',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('study_instance_uid', sa.String(length=100), nullable=False, comment='Unique DICOM Study Instance UID'),
        sa.Column('study_number', sa.String(length=50), nullable=False, comment='Unique study accession number'),
        sa.Column('patient_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('encounter_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('hospital_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('study_date', sa.DateTime(timezone=True), nullable=False, comment='Time when study was performed'),
        sa.Column('modality', sa.String(length=30), nullable=False, comment='Modality e.g. X-Ray, CT, MRI, Ultrasound, PET, ECG'),
        sa.Column('body_part', sa.String(length=100), nullable=False, comment='Body part examined'),
        sa.Column('ordering_doctor_id', postgresql.UUID(as_uuid=True), nullable=True, comment='Ordering Practitioner User ID'),
        sa.Column('radiologist_id', postgresql.UUID(as_uuid=True), nullable=True, comment='Interpreting Radiologist User ID'),
        sa.Column('accession_number', sa.String(length=50), nullable=True),
        sa.Column('procedure_code', sa.String(length=50), nullable=True),
        sa.Column('procedure_name', sa.String(length=255), nullable=True),
        sa.Column('number_of_series', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('number_of_instances', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('status', sa.String(length=30), nullable=False, server_default='completed', comment='Status: scheduled, in_progress, completed, cancelled, archived'),
        sa.Column('clinical_information', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('updated_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("modality IN ('X-Ray', 'CT', 'MRI', 'Ultrasound', 'PET', 'ECG', 'CR', 'DX', 'MR', 'US', 'PT', 'OTHER')", name=op.f('ck_imaging_studies_modality')),
        sa.CheckConstraint("status IN ('scheduled', 'in_progress', 'completed', 'cancelled', 'archived')", name=op.f('ck_imaging_studies_status')),
        sa.CheckConstraint('number_of_series >= 0', name=op.f('ck_imaging_studies_num_series')),
        sa.CheckConstraint('number_of_instances >= 0', name=op.f('ck_imaging_studies_num_instances')),
        sa.ForeignKeyConstraint(['patient_id'], ['core.patients.id'], name=op.f('fk_imaging_studies_patient_id_patients'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['encounter_id'], ['core.encounters.id'], name=op.f('fk_imaging_studies_encounter_id_encounters'), ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['hospital_id'], ['integration.hospitals.id'], name=op.f('fk_imaging_studies_hospital_id_hospitals'), ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['ordering_doctor_id'], ['security.users.id'], name=op.f('fk_imaging_studies_ordering_doctor_id_users'), ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['radiologist_id'], ['security.users.id'], name=op.f('fk_imaging_studies_radiologist_id_users'), ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_imaging_studies')),
        sa.UniqueConstraint('study_instance_uid', name=op.f('uq_imaging_studies_study_instance_uid')),
        sa.UniqueConstraint('study_number', name=op.f('uq_imaging_studies_study_number')),
        schema='core',
    )
    op.create_index(op.f('idx_core_img_stud_uid'), 'imaging_studies', ['study_instance_uid'], unique=True, schema='core')
    op.create_index(op.f('idx_core_img_stud_num'), 'imaging_studies', ['study_number'], unique=True, schema='core')
    op.create_index(op.f('idx_core_img_stud_patient_id'), 'imaging_studies', ['patient_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_img_stud_encounter_id'), 'imaging_studies', ['encounter_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_img_stud_hospital_id'), 'imaging_studies', ['hospital_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_img_stud_date'), 'imaging_studies', ['study_date'], unique=False, schema='core')
    op.create_index(op.f('idx_core_img_stud_modality'), 'imaging_studies', ['modality'], unique=False, schema='core')
    op.create_index(op.f('idx_core_img_stud_body_part'), 'imaging_studies', ['body_part'], unique=False, schema='core')
    op.create_index(op.f('idx_core_img_stud_order_doc'), 'imaging_studies', ['ordering_doctor_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_img_stud_rad'), 'imaging_studies', ['radiologist_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_img_stud_accession'), 'imaging_studies', ['accession_number'], unique=False, schema='core')
    op.create_index(op.f('idx_core_img_stud_status'), 'imaging_studies', ['status'], unique=False, schema='core')

    # 2. Create core.imaging_series
    op.create_table(
        'imaging_series',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('study_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('series_instance_uid', sa.String(length=100), nullable=False, comment='Unique DICOM Series Instance UID'),
        sa.Column('series_number', sa.Integer(), nullable=False, server_default='1', comment='Series number'),
        sa.Column('modality', sa.String(length=30), nullable=False, comment='Modality e.g. CT, MRI, X-Ray'),
        sa.Column('series_description', sa.String(length=255), nullable=True),
        sa.Column('body_part_examined', sa.String(length=100), nullable=True),
        sa.Column('protocol_name', sa.String(length=150), nullable=True),
        sa.Column('number_of_instances', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('updated_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint('series_number >= 1', name=op.f('ck_imaging_series_number')),
        sa.CheckConstraint('number_of_instances >= 0', name=op.f('ck_imaging_series_num_instances')),
        sa.ForeignKeyConstraint(['study_id'], ['core.imaging_studies.id'], name=op.f('fk_imaging_series_study_id_imaging_studies'), ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_imaging_series')),
        sa.UniqueConstraint('series_instance_uid', name=op.f('uq_imaging_series_series_instance_uid')),
        schema='core',
    )
    op.create_index(op.f('idx_core_img_series_study_id'), 'imaging_series', ['study_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_img_series_uid'), 'imaging_series', ['series_instance_uid'], unique=True, schema='core')
    op.create_index(op.f('idx_core_img_series_num'), 'imaging_series', ['series_number'], unique=False, schema='core')
    op.create_index(op.f('idx_core_img_series_modality'), 'imaging_series', ['modality'], unique=False, schema='core')

    # 3. Create core.imaging_instances
    op.create_table(
        'imaging_instances',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('series_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('sop_instance_uid', sa.String(length=100), nullable=False, comment='Unique DICOM SOP Instance UID'),
        sa.Column('instance_number', sa.Integer(), nullable=False, server_default='1', comment='Slice/frame number'),
        sa.Column('file_reference', sa.String(length=500), nullable=False, comment='File reference path or URI'),
        sa.Column('mime_type', sa.String(length=100), nullable=False, server_default='application/dicom'),
        sa.Column('file_size_bytes', sa.BigInteger(), nullable=False, server_default='0'),
        sa.Column('image_position', sa.String(length=100), nullable=True),
        sa.Column('slice_thickness', sa.Float(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('updated_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint('instance_number >= 1', name=op.f('ck_imaging_instances_number')),
        sa.CheckConstraint('file_size_bytes >= 0', name=op.f('ck_imaging_instances_file_size')),
        sa.ForeignKeyConstraint(['series_id'], ['core.imaging_series.id'], name=op.f('fk_imaging_instances_series_id_imaging_series'), ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_imaging_instances')),
        sa.UniqueConstraint('sop_instance_uid', name=op.f('uq_imaging_instances_sop_instance_uid')),
        schema='core',
    )
    op.create_index(op.f('idx_core_img_inst_series_id'), 'imaging_instances', ['series_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_img_inst_uid'), 'imaging_instances', ['sop_instance_uid'], unique=True, schema='core')
    op.create_index(op.f('idx_core_img_inst_num'), 'imaging_instances', ['instance_number'], unique=False, schema='core')

    # 4. Create core.imaging_reports
    op.create_table(
        'imaging_reports',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('report_number', sa.String(length=50), nullable=False, comment='Unique radiology report number'),
        sa.Column('study_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('radiologist_id', postgresql.UUID(as_uuid=True), nullable=True, comment='Radiologist User ID'),
        sa.Column('status', sa.String(length=30), nullable=False, server_default='final', comment='Status: draft, preliminary, final, amended, cancelled'),
        sa.Column('findings', sa.Text(), nullable=False, comment='Radiology findings text'),
        sa.Column('impression', sa.Text(), nullable=True),
        sa.Column('comparison', sa.Text(), nullable=True),
        sa.Column('reported_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('updated_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("status IN ('draft', 'preliminary', 'final', 'amended', 'cancelled')", name=op.f('ck_imaging_reports_status')),
        sa.ForeignKeyConstraint(['study_id'], ['core.imaging_studies.id'], name=op.f('fk_imaging_reports_study_id_imaging_studies'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['radiologist_id'], ['security.users.id'], name=op.f('fk_imaging_reports_radiologist_id_users'), ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_imaging_reports')),
        sa.UniqueConstraint('report_number', name=op.f('uq_imaging_reports_report_number')),
        schema='core',
    )
    op.create_index(op.f('idx_core_img_reports_num'), 'imaging_reports', ['report_number'], unique=True, schema='core')
    op.create_index(op.f('idx_core_img_reports_study_id'), 'imaging_reports', ['study_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_img_reports_rad_id'), 'imaging_reports', ['radiologist_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_img_reports_status'), 'imaging_reports', ['status'], unique=False, schema='core')
    op.create_index(op.f('idx_core_img_reports_time'), 'imaging_reports', ['reported_at'], unique=False, schema='core')


def downgrade() -> None:
    op.drop_table('imaging_reports', schema='core')
    op.drop_table('imaging_instances', schema='core')
    op.drop_table('imaging_series', schema='core')
    op.drop_table('imaging_studies', schema='core')
