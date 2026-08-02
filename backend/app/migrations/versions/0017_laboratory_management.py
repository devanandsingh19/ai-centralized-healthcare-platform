"""Sprint 6: Laboratory Management database schema.

Revision ID: 0017_laboratory_management
Revises: 0016_appointment_management
Create Date: 2026-08-02 16:30:00.000000

"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '0017_laboratory_management'
down_revision = '0016_appointment_management'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # 1. Create core.laboratories
    op.create_table(
        'laboratories',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('name', sa.String(length=200), nullable=False),
        sa.Column('code', sa.String(length=50), nullable=False, comment='Unique laboratory identifier code'),
        sa.Column('lab_type', sa.String(length=20), nullable=False, server_default='hospital', comment='Type: hospital, external, reference, clinic, research'),
        sa.Column('hospital_id', postgresql.UUID(as_uuid=True), nullable=True, comment='Parent Hospital/Organization ID if hospital-based lab'),
        sa.Column('license_number', sa.String(length=100), nullable=True),
        sa.Column('clia_number', sa.String(length=50), nullable=True, comment='Clinical Laboratory Improvement Amendments ID'),
        sa.Column('phone', sa.String(length=50), nullable=True),
        sa.Column('email', sa.String(length=255), nullable=True),
        sa.Column('address', sa.Text(), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('updated_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("lab_type IN ('hospital', 'external', 'reference', 'clinic', 'research')", name=op.f('ck_laboratories_lab_type')),
        sa.ForeignKeyConstraint(['hospital_id'], ['integration.hospitals.id'], name=op.f('fk_laboratories_hospital_id_hospitals'), ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_laboratories')),
        sa.UniqueConstraint('code', name=op.f('uq_laboratories_code')),
        schema='core',
    )
    op.create_index(op.f('idx_core_labs_code'), 'laboratories', ['code'], unique=True, schema='core')
    op.create_index(op.f('idx_core_labs_name'), 'laboratories', ['name'], unique=False, schema='core')
    op.create_index(op.f('idx_core_labs_lab_type'), 'laboratories', ['lab_type'], unique=False, schema='core')
    op.create_index(op.f('idx_core_labs_hospital_id'), 'laboratories', ['hospital_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_labs_is_active'), 'laboratories', ['is_active'], unique=False, schema='core')

    # 2. Create core.laboratory_departments
    op.create_table(
        'laboratory_departments',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('laboratory_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('name', sa.String(length=150), nullable=False),
        sa.Column('code', sa.String(length=50), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('head_of_dept', sa.String(length=150), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('updated_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['laboratory_id'], ['core.laboratories.id'], name=op.f('fk_laboratory_departments_laboratory_id_laboratories'), ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_laboratory_departments')),
        schema='core',
    )
    op.create_index(op.f('idx_core_lab_depts_lab_id'), 'laboratory_departments', ['laboratory_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_lab_depts_code'), 'laboratory_departments', ['code'], unique=False, schema='core')
    op.create_index(op.f('idx_core_lab_depts_is_active'), 'laboratory_departments', ['is_active'], unique=False, schema='core')

    # 3. Create core.laboratory_categories
    op.create_table(
        'laboratory_categories',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('department_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('name', sa.String(length=150), nullable=False),
        sa.Column('code', sa.String(length=50), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('updated_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['department_id'], ['core.laboratory_departments.id'], name=op.f('fk_laboratory_categories_department_id_laboratory_departments'), ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_laboratory_categories')),
        sa.UniqueConstraint('code', name=op.f('uq_laboratory_categories_code')),
        schema='core',
    )
    op.create_index(op.f('idx_core_lab_cats_dept_id'), 'laboratory_categories', ['department_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_lab_cats_code'), 'laboratory_categories', ['code'], unique=True, schema='core')
    op.create_index(op.f('idx_core_lab_cats_is_active'), 'laboratory_categories', ['is_active'], unique=False, schema='core')

    # 4. Create core.laboratory_tests
    op.create_table(
        'laboratory_tests',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('laboratory_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('category_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('department_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('test_code', sa.String(length=50), nullable=False, comment='Lab internal or catalog test code'),
        sa.Column('test_name', sa.String(length=200), nullable=False),
        sa.Column('loinc_code', sa.String(length=20), nullable=True, comment='Standardized LOINC test code'),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('specimen_type', sa.String(length=100), nullable=True, comment='Specimen required e.g. Whole Blood, Serum, Plasma, Urine'),
        sa.Column('container_type', sa.String(length=100), nullable=True, comment='Collection tube/container e.g. Lavender top (EDTA)'),
        sa.Column('method', sa.String(length=100), nullable=True, comment='Measurement method e.g. Automated Count, Spectrophotometry, PCR'),
        sa.Column('is_panel', sa.Boolean(), nullable=False, server_default='false', comment='Whether this is a test panel comprising multiple sub-tests'),
        sa.Column('turnaround_time_hours', sa.Integer(), nullable=True),
        sa.Column('price', sa.Numeric(precision=10, scale=2), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('updated_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['laboratory_id'], ['core.laboratories.id'], name=op.f('fk_laboratory_tests_laboratory_id_laboratories'), ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['category_id'], ['core.laboratory_categories.id'], name=op.f('fk_laboratory_tests_category_id_laboratory_categories'), ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['department_id'], ['core.laboratory_departments.id'], name=op.f('fk_laboratory_tests_department_id_laboratory_departments'), ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_laboratory_tests')),
        schema='core',
    )
    op.create_index(op.f('idx_core_lab_tests_lab_id'), 'laboratory_tests', ['laboratory_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_lab_tests_cat_id'), 'laboratory_tests', ['category_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_lab_tests_dept_id'), 'laboratory_tests', ['department_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_lab_tests_code'), 'laboratory_tests', ['test_code'], unique=False, schema='core')
    op.create_index(op.f('idx_core_lab_tests_name'), 'laboratory_tests', ['test_name'], unique=False, schema='core')
    op.create_index(op.f('idx_core_lab_tests_loinc'), 'laboratory_tests', ['loinc_code'], unique=False, schema='core')
    op.create_index(op.f('idx_core_lab_tests_is_panel'), 'laboratory_tests', ['is_panel'], unique=False, schema='core')
    op.create_index(op.f('idx_core_lab_tests_is_active'), 'laboratory_tests', ['is_active'], unique=False, schema='core')

    # 5. Create core.laboratory_orders
    op.create_table(
        'laboratory_orders',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('order_number', sa.String(length=50), nullable=False, comment='Unique requisition order number'),
        sa.Column('patient_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('encounter_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('doctor_id', postgresql.UUID(as_uuid=True), nullable=True, comment='Ordering Doctor/Practitioner User ID'),
        sa.Column('hospital_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('laboratory_id', postgresql.UUID(as_uuid=True), nullable=True, comment='Fulfilling Laboratory ID'),
        sa.Column('order_type', sa.String(length=50), nullable=False, server_default='blood_work', comment='Type: blood_work, urinalysis, microbiology, pathology, radiology_lab, panel'),
        sa.Column('status', sa.String(length=30), nullable=False, server_default='draft', comment='Status: draft, ordered, received, specimen_collected, in_progress, completed, cancelled, rejected'),
        sa.Column('priority', sa.String(length=20), nullable=False, server_default='routine', comment='Priority: routine, urgent, stat, asap'),
        sa.Column('clinical_notes', sa.Text(), nullable=True, comment='Clinical history or test rationale'),
        sa.Column('diagnosis_code', sa.String(length=50), nullable=True, comment='ICD-10 code for clinical justification'),
        sa.Column('ordered_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('specimen_collected_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('expected_completion_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('cancellation_reason', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('updated_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("status IN ('draft', 'ordered', 'received', 'specimen_collected', 'in_progress', 'completed', 'cancelled', 'rejected')", name=op.f('ck_laboratory_orders_status')),
        sa.CheckConstraint("priority IN ('routine', 'urgent', 'stat', 'asap')", name=op.f('ck_laboratory_orders_priority')),
        sa.ForeignKeyConstraint(['patient_id'], ['core.patients.id'], name=op.f('fk_laboratory_orders_patient_id_patients'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['encounter_id'], ['core.encounters.id'], name=op.f('fk_laboratory_orders_encounter_id_encounters'), ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['doctor_id'], ['security.users.id'], name=op.f('fk_laboratory_orders_doctor_id_users'), ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['hospital_id'], ['integration.hospitals.id'], name=op.f('fk_laboratory_orders_hospital_id_hospitals'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['laboratory_id'], ['core.laboratories.id'], name=op.f('fk_laboratory_orders_laboratory_id_laboratories'), ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_laboratory_orders')),
        sa.UniqueConstraint('order_number', name=op.f('uq_laboratory_orders_order_number')),
        schema='core',
    )
    op.create_index(op.f('idx_core_lab_orders_num'), 'laboratory_orders', ['order_number'], unique=True, schema='core')
    op.create_index(op.f('idx_core_lab_orders_patient'), 'laboratory_orders', ['patient_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_lab_orders_encounter'), 'laboratory_orders', ['encounter_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_lab_orders_doctor'), 'laboratory_orders', ['doctor_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_lab_orders_hospital'), 'laboratory_orders', ['hospital_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_lab_orders_lab'), 'laboratory_orders', ['laboratory_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_lab_orders_type'), 'laboratory_orders', ['order_type'], unique=False, schema='core')
    op.create_index(op.f('idx_core_lab_orders_status'), 'laboratory_orders', ['status'], unique=False, schema='core')
    op.create_index(op.f('idx_core_lab_orders_priority'), 'laboratory_orders', ['priority'], unique=False, schema='core')
    op.create_index(op.f('idx_core_lab_orders_ordered_at'), 'laboratory_orders', ['ordered_at'], unique=False, schema='core')

    # 6. Create core.laboratory_order_items
    op.create_table(
        'laboratory_order_items',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('order_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('test_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('test_name', sa.String(length=200), nullable=False, comment='Snapshot of test name at time of order'),
        sa.Column('loinc_code', sa.String(length=20), nullable=True),
        sa.Column('status', sa.String(length=30), nullable=False, server_default='pending', comment='Status: pending, collected, processing, completed, cancelled'),
        sa.Column('specimen_id', sa.String(length=100), nullable=True, comment='Specimen barcode or tracking ID'),
        sa.Column('specimen_collected_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('instructions', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('updated_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("status IN ('pending', 'collected', 'processing', 'completed', 'cancelled')", name=op.f('ck_laboratory_order_items_status')),
        sa.ForeignKeyConstraint(['order_id'], ['core.laboratory_orders.id'], name=op.f('fk_laboratory_order_items_order_id_laboratory_orders'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['test_id'], ['core.laboratory_tests.id'], name=op.f('fk_laboratory_order_items_test_id_laboratory_tests'), ondelete='RESTRICT'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_laboratory_order_items')),
        schema='core',
    )
    op.create_index(op.f('idx_core_lab_items_order_id'), 'laboratory_order_items', ['order_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_lab_items_test_id'), 'laboratory_order_items', ['test_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_lab_items_status'), 'laboratory_order_items', ['status'], unique=False, schema='core')
    op.create_index(op.f('idx_core_lab_items_specimen'), 'laboratory_order_items', ['specimen_id'], unique=False, schema='core')


def downgrade() -> None:
    op.drop_table('laboratory_order_items', schema='core')
    op.drop_table('laboratory_orders', schema='core')
    op.drop_table('laboratory_tests', schema='core')
    op.drop_table('laboratory_categories', schema='core')
    op.drop_table('laboratory_departments', schema='core')
    op.drop_table('laboratories', schema='core')
