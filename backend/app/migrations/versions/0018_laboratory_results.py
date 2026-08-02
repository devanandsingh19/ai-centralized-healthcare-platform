"""Sprint 6: Laboratory Results database schema.

Revision ID: 0018_laboratory_results
Revises: 0017_laboratory_management
Create Date: 2026-08-02 17:00:00.000000

"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '0018_laboratory_results'
down_revision = '0017_laboratory_management'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # 1. Create core.lab_results
    op.create_table(
        'lab_results',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('order_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('patient_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('encounter_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('doctor_id', postgresql.UUID(as_uuid=True), nullable=True, comment='Ordering/Verifying Doctor User ID'),
        sa.Column('hospital_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('laboratory_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('report_number', sa.String(length=50), nullable=False, comment='Unique laboratory report number'),
        sa.Column('status', sa.String(length=30), nullable=False, server_default='final', comment='Status: registered, preliminary, final, amended, corrected, cancelled'),
        sa.Column('overall_interpretation', sa.Text(), nullable=True, comment='Clinical practitioner impression and notes'),
        sa.Column('performed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('result_date', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('updated_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("status IN ('registered', 'preliminary', 'final', 'amended', 'corrected', 'cancelled')", name=op.f('ck_lab_results_status')),
        sa.ForeignKeyConstraint(['order_id'], ['core.laboratory_orders.id'], name=op.f('fk_lab_results_order_id_laboratory_orders'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['patient_id'], ['core.patients.id'], name=op.f('fk_lab_results_patient_id_patients'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['encounter_id'], ['core.encounters.id'], name=op.f('fk_lab_results_encounter_id_encounters'), ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['doctor_id'], ['security.users.id'], name=op.f('fk_lab_results_doctor_id_users'), ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['hospital_id'], ['integration.hospitals.id'], name=op.f('fk_lab_results_hospital_id_hospitals'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['laboratory_id'], ['core.laboratories.id'], name=op.f('fk_lab_results_laboratory_id_laboratories'), ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_lab_results')),
        sa.UniqueConstraint('report_number', name=op.f('uq_lab_results_report_number')),
        schema='core',
    )
    op.create_index(op.f('idx_core_lab_res_order_id'), 'lab_results', ['order_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_lab_res_patient_id'), 'lab_results', ['patient_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_lab_res_encounter_id'), 'lab_results', ['encounter_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_lab_res_doctor_id'), 'lab_results', ['doctor_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_lab_res_hospital_id'), 'lab_results', ['hospital_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_lab_res_lab_id'), 'lab_results', ['laboratory_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_lab_res_report_num'), 'lab_results', ['report_number'], unique=True, schema='core')
    op.create_index(op.f('idx_core_lab_res_status'), 'lab_results', ['status'], unique=False, schema='core')
    op.create_index(op.f('idx_core_lab_res_performed_at'), 'lab_results', ['performed_at'], unique=False, schema='core')
    op.create_index(op.f('idx_core_lab_res_result_date'), 'lab_results', ['result_date'], unique=False, schema='core')

    # 2. Create core.lab_result_items
    op.create_table(
        'lab_result_items',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('result_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('order_item_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('test_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('test_name', sa.String(length=200), nullable=False),
        sa.Column('loinc_code', sa.String(length=20), nullable=True),
        sa.Column('result_type', sa.String(length=20), nullable=False, server_default='numeric', comment='Type: numeric, text, boolean, qualitative, ratio'),
        sa.Column('result_value', sa.String(length=255), nullable=True, comment="Raw string e.g. '105', 'Positive', 'Normal'"),
        sa.Column('result_numeric', sa.Numeric(precision=18, scale=6), nullable=True, comment='Parsed decimal value for trending'),
        sa.Column('result_boolean', sa.Boolean(), nullable=True, comment='Positive (True) vs Negative (False) outcome'),
        sa.Column('unit', sa.String(length=50), nullable=True, comment='Measurement unit e.g. mg/dL, mmol/L'),
        sa.Column('abnormal_flag', sa.String(length=20), nullable=True, comment='Flag: normal, low, high, critical_low, critical_high, abnormal, positive, negative'),
        sa.Column('is_critical', sa.Boolean(), nullable=False, server_default='false', comment='Whether result triggers critical alert threshold'),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('updated_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("result_type IN ('numeric', 'text', 'boolean', 'qualitative', 'ratio')", name=op.f('ck_lab_result_items_result_type')),
        sa.CheckConstraint("abnormal_flag IS NULL OR abnormal_flag IN ('normal', 'low', 'high', 'critical_low', 'critical_high', 'abnormal', 'positive', 'negative')", name=op.f('ck_lab_result_items_abnormal_flag')),
        sa.ForeignKeyConstraint(['result_id'], ['core.lab_results.id'], name=op.f('fk_lab_result_items_result_id_lab_results'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['order_item_id'], ['core.laboratory_order_items.id'], name=op.f('fk_lab_result_items_order_item_id_laboratory_order_items'), ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['test_id'], ['core.laboratory_tests.id'], name=op.f('fk_lab_result_items_test_id_laboratory_tests'), ondelete='RESTRICT'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_lab_result_items')),
        schema='core',
    )
    op.create_index(op.f('idx_core_lab_res_items_res_id'), 'lab_result_items', ['result_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_lab_res_items_ord_item'), 'lab_result_items', ['order_item_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_lab_res_items_test_id'), 'lab_result_items', ['test_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_lab_res_items_test_name'), 'lab_result_items', ['test_name'], unique=False, schema='core')
    op.create_index(op.f('idx_core_lab_res_items_loinc'), 'lab_result_items', ['loinc_code'], unique=False, schema='core')
    op.create_index(op.f('idx_core_lab_res_items_res_type'), 'lab_result_items', ['result_type'], unique=False, schema='core')
    op.create_index(op.f('idx_core_lab_res_items_res_num'), 'lab_result_items', ['result_numeric'], unique=False, schema='core')
    op.create_index(op.f('idx_core_lab_res_items_abnormal'), 'lab_result_items', ['abnormal_flag'], unique=False, schema='core')
    op.create_index(op.f('idx_core_lab_res_items_is_critical'), 'lab_result_items', ['is_critical'], unique=False, schema='core')

    # 3. Create core.lab_reference_ranges
    op.create_table(
        'lab_reference_ranges',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('result_item_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('test_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('range_type', sa.String(length=50), nullable=False, server_default='normal', comment='Range type e.g. normal, therapeutic, critical'),
        sa.Column('low_value', sa.Numeric(precision=18, scale=6), nullable=True),
        sa.Column('high_value', sa.Numeric(precision=18, scale=6), nullable=True),
        sa.Column('text_range', sa.String(length=255), nullable=True, comment="Human-readable text range e.g. '70-99 mg/dL'"),
        sa.Column('unit', sa.String(length=50), nullable=True),
        sa.Column('gender', sa.String(length=20), nullable=True, comment='Target gender e.g. male, female, all'),
        sa.Column('age_min_years', sa.Integer(), nullable=True),
        sa.Column('age_max_years', sa.Integer(), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('updated_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['result_item_id'], ['core.lab_result_items.id'], name=op.f('fk_lab_reference_ranges_result_item_id_lab_result_items'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['test_id'], ['core.laboratory_tests.id'], name=op.f('fk_lab_reference_ranges_test_id_laboratory_tests'), ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_lab_reference_ranges')),
        schema='core',
    )
    op.create_index(op.f('idx_core_lab_ref_ranges_res_item'), 'lab_reference_ranges', ['result_item_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_lab_ref_ranges_test_id'), 'lab_reference_ranges', ['test_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_lab_ref_ranges_type'), 'lab_reference_ranges', ['range_type'], unique=False, schema='core')
    op.create_index(op.f('idx_core_lab_ref_ranges_active'), 'lab_reference_ranges', ['is_active'], unique=False, schema='core')

    # 4. Create core.lab_result_attachments
    op.create_table(
        'lab_result_attachments',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('result_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('file_name', sa.String(length=255), nullable=False),
        sa.Column('file_type', sa.String(length=50), nullable=False, comment='MIME type or file extension e.g. pdf, image/png'),
        sa.Column('file_path', sa.String(length=500), nullable=False, comment='Storage URI or path'),
        sa.Column('file_size_bytes', sa.Integer(), nullable=True),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('uploaded_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('updated_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['result_id'], ['core.lab_results.id'], name=op.f('fk_lab_result_attachments_result_id_lab_results'), ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_lab_result_attachments')),
        schema='core',
    )
    op.create_index(op.f('idx_core_lab_attachments_res_id'), 'lab_result_attachments', ['result_id'], unique=False, schema='core')

    # 5. Create core.lab_critical_values
    op.create_table(
        'lab_critical_values',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('result_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('result_item_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('critical_value_text', sa.Text(), nullable=False, comment='Critical alert description'),
        sa.Column('notified_to_doctor_id', postgresql.UUID(as_uuid=True), nullable=True, comment='Physician notified'),
        sa.Column('notified_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('notification_method', sa.String(length=50), nullable=True, comment='Channel e.g. phone, pager'),
        sa.Column('acknowledged_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('acknowledged_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('comments', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('updated_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['result_id'], ['core.lab_results.id'], name=op.f('fk_lab_critical_values_result_id_lab_results'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['result_item_id'], ['core.lab_result_items.id'], name=op.f('fk_lab_critical_values_result_item_id_lab_result_items'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['notified_to_doctor_id'], ['security.users.id'], name=op.f('fk_lab_critical_values_notified_to_doctor_id_users'), ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['acknowledged_by'], ['security.users.id'], name=op.f('fk_lab_critical_values_acknowledged_by_users'), ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_lab_critical_values')),
        schema='core',
    )
    op.create_index(op.f('idx_core_lab_crit_res_id'), 'lab_critical_values', ['result_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_lab_crit_item_id'), 'lab_critical_values', ['result_item_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_lab_crit_doc_id'), 'lab_critical_values', ['notified_to_doctor_id'], unique=False, schema='core')

    # 6. Create core.lab_result_verifications
    op.create_table(
        'lab_result_verifications',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('result_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('verified_by', postgresql.UUID(as_uuid=True), nullable=False, comment='Validating user ID'),
        sa.Column('verification_date', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()'), comment='Verification timestamp'),
        sa.Column('verification_type', sa.String(length=30), nullable=False, server_default='technician', comment='Level: technician, pathologist, supervisor, final'),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('updated_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['result_id'], ['core.lab_results.id'], name=op.f('fk_lab_result_verifications_result_id_lab_results'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['verified_by'], ['security.users.id'], name=op.f('fk_lab_result_verifications_verified_by_users'), ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_lab_result_verifications')),
        schema='core',
    )
    op.create_index(op.f('idx_core_lab_verif_res_id'), 'lab_result_verifications', ['result_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_lab_verif_user_id'), 'lab_result_verifications', ['verified_by'], unique=False, schema='core')
    op.create_index(op.f('idx_core_lab_verif_date'), 'lab_result_verifications', ['verification_date'], unique=False, schema='core')
    op.create_index(op.f('idx_core_lab_verif_type'), 'lab_result_verifications', ['verification_type'], unique=False, schema='core')


def downgrade() -> None:
    op.drop_table('lab_result_verifications', schema='core')
    op.drop_table('lab_critical_values', schema='core')
    op.drop_table('lab_result_attachments', schema='core')
    op.drop_table('lab_reference_ranges', schema='core')
    op.drop_table('lab_result_items', schema='core')
    op.drop_table('lab_results', schema='core')
