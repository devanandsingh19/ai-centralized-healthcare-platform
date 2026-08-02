"""Sprint 6: Medication Management database schema.

Revision ID: 0019_medication_management
Revises: 0018_laboratory_results
Create Date: 2026-08-02 17:30:00.000000

"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '0019_medication_management'
down_revision = '0018_laboratory_results'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # 1. Create core.medication_categories
    op.create_table(
        'medication_categories',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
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
        sa.PrimaryKeyConstraint('id', name=op.f('pk_medication_categories')),
        sa.UniqueConstraint('code', name=op.f('uq_medication_categories_code')),
        schema='core',
    )
    op.create_index(op.f('idx_core_med_cats_code'), 'medication_categories', ['code'], unique=True, schema='core')
    op.create_index(op.f('idx_core_med_cats_active'), 'medication_categories', ['is_active'], unique=False, schema='core')

    # 2. Create core.medication_routes
    op.create_table(
        'medication_routes',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('code', sa.String(length=50), nullable=False, comment='Route code e.g. oral, intravenous'),
        sa.Column('name', sa.String(length=100), nullable=False),
        sa.Column('abbreviation', sa.String(length=20), nullable=True, comment='Abbreviation e.g. PO, IV'),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('updated_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_medication_routes')),
        sa.UniqueConstraint('code', name=op.f('uq_medication_routes_code')),
        schema='core',
    )
    op.create_index(op.f('idx_core_med_routes_code'), 'medication_routes', ['code'], unique=True, schema='core')
    op.create_index(op.f('idx_core_med_routes_active'), 'medication_routes', ['is_active'], unique=False, schema='core')

    # 3. Create core.medication_frequencies
    op.create_table(
        'medication_frequencies',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('code', sa.String(length=50), nullable=False, comment='Frequency code e.g. QD, BID, TID'),
        sa.Column('name', sa.String(length=100), nullable=False),
        sa.Column('abbreviation', sa.String(length=20), nullable=True),
        sa.Column('times_per_day', sa.Numeric(precision=5, scale=2), nullable=True),
        sa.Column('interval_hours', sa.Integer(), nullable=True),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('updated_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_medication_frequencies')),
        sa.UniqueConstraint('code', name=op.f('uq_medication_frequencies_code')),
        schema='core',
    )
    op.create_index(op.f('idx_core_med_freqs_code'), 'medication_frequencies', ['code'], unique=True, schema='core')
    op.create_index(op.f('idx_core_med_freqs_active'), 'medication_frequencies', ['is_active'], unique=False, schema='core')

    # 4. Create core.medication_instructions
    op.create_table(
        'medication_instructions',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('code', sa.String(length=50), nullable=False, comment='Instruction code e.g. WITH_FOOD'),
        sa.Column('instruction_text', sa.Text(), nullable=False),
        sa.Column('language', sa.String(length=10), nullable=False, server_default='en'),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('updated_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_medication_instructions')),
        sa.UniqueConstraint('code', name=op.f('uq_medication_instructions_code')),
        schema='core',
    )
    op.create_index(op.f('idx_core_med_instr_code'), 'medication_instructions', ['code'], unique=True, schema='core')
    op.create_index(op.f('idx_core_med_instr_active'), 'medication_instructions', ['is_active'], unique=False, schema='core')

    # 5. Create core.medications
    op.create_table(
        'medications',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('category_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('generic_name', sa.String(length=200), nullable=False, comment='Active ingredient generic name'),
        sa.Column('brand_name', sa.String(length=200), nullable=True, comment='Trade/Brand name'),
        sa.Column('code', sa.String(length=50), nullable=False, comment='Unique drug code'),
        sa.Column('rxnorm_code', sa.String(length=20), nullable=True, comment='Standardized RxNorm CUI'),
        sa.Column('form', sa.String(length=100), nullable=True, comment='Form e.g. Tablet, Capsule'),
        sa.Column('strength', sa.String(length=100), nullable=True, comment='Strength e.g. 500 mg'),
        sa.Column('manufacturer', sa.String(length=150), nullable=True),
        sa.Column('is_controlled', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('controlled_substance_schedule', sa.String(length=10), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('updated_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['category_id'], ['core.medication_categories.id'], name=op.f('fk_medications_category_id_medication_categories'), ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_medications')),
        sa.UniqueConstraint('code', name=op.f('uq_medications_code')),
        schema='core',
    )
    op.create_index(op.f('idx_core_meds_cat_id'), 'medications', ['category_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_meds_generic'), 'medications', ['generic_name'], unique=False, schema='core')
    op.create_index(op.f('idx_core_meds_brand'), 'medications', ['brand_name'], unique=False, schema='core')
    op.create_index(op.f('idx_core_meds_code'), 'medications', ['code'], unique=True, schema='core')
    op.create_index(op.f('idx_core_meds_rxnorm'), 'medications', ['rxnorm_code'], unique=False, schema='core')
    op.create_index(op.f('idx_core_meds_controlled'), 'medications', ['is_controlled'], unique=False, schema='core')
    op.create_index(op.f('idx_core_meds_active'), 'medications', ['is_active'], unique=False, schema='core')

    # 6. Create core.prescriptions
    op.create_table(
        'prescriptions',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('prescription_number', sa.String(length=50), nullable=False, comment='Unique prescription identifier'),
        sa.Column('patient_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('encounter_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('doctor_id', postgresql.UUID(as_uuid=True), nullable=True, comment='Prescribing Doctor User ID'),
        sa.Column('hospital_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('prescribed_date', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('status', sa.String(length=30), nullable=False, server_default='active', comment='Status: draft, active, completed, cancelled, on_hold, expired'),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('cancellation_reason', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('updated_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("status IN ('draft', 'active', 'completed', 'cancelled', 'on_hold', 'expired')", name=op.f('ck_prescriptions_status')),
        sa.ForeignKeyConstraint(['patient_id'], ['core.patients.id'], name=op.f('fk_prescriptions_patient_id_patients'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['encounter_id'], ['core.encounters.id'], name=op.f('fk_prescriptions_encounter_id_encounters'), ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['doctor_id'], ['security.users.id'], name=op.f('fk_prescriptions_doctor_id_users'), ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['hospital_id'], ['integration.hospitals.id'], name=op.f('fk_prescriptions_hospital_id_hospitals'), ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_prescriptions')),
        sa.UniqueConstraint('prescription_number', name=op.f('uq_prescriptions_prescription_number')),
        schema='core',
    )
    op.create_index(op.f('idx_core_rx_number'), 'prescriptions', ['prescription_number'], unique=True, schema='core')
    op.create_index(op.f('idx_core_rx_patient'), 'prescriptions', ['patient_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_rx_encounter'), 'prescriptions', ['encounter_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_rx_doctor'), 'prescriptions', ['doctor_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_rx_hospital'), 'prescriptions', ['hospital_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_rx_date'), 'prescriptions', ['prescribed_date'], unique=False, schema='core')
    op.create_index(op.f('idx_core_rx_status'), 'prescriptions', ['status'], unique=False, schema='core')

    # 7. Create core.prescription_items
    op.create_table(
        'prescription_items',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('prescription_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('medication_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('route_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('frequency_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('instruction_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('dosage', sa.String(length=100), nullable=False, comment='Dose amount e.g. 500 mg'),
        sa.Column('frequency', sa.String(length=100), nullable=False, comment='Frequency e.g. Twice daily'),
        sa.Column('route', sa.String(length=50), nullable=True, comment='Route e.g. oral'),
        sa.Column('duration_days', sa.Integer(), nullable=True, comment='Duration in days'),
        sa.Column('quantity', sa.Integer(), nullable=True, comment='Total quantity dispensed'),
        sa.Column('refills_allowed', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('refills_used', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('instructions', sa.Text(), nullable=True),
        sa.Column('start_date', sa.Date(), nullable=True),
        sa.Column('end_date', sa.Date(), nullable=True),
        sa.Column('status', sa.String(length=30), nullable=False, server_default='active', comment='Status: active, completed, discontinued, substituted, cancelled'),
        sa.Column('discontinuation_reason', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('updated_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("status IN ('active', 'completed', 'discontinued', 'substituted', 'cancelled')", name=op.f('ck_prescription_items_status')),
        sa.ForeignKeyConstraint(['prescription_id'], ['core.prescriptions.id'], name=op.f('fk_prescription_items_prescription_id_prescriptions'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['medication_id'], ['core.medications.id'], name=op.f('fk_prescription_items_medication_id_medications'), ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['route_id'], ['core.medication_routes.id'], name=op.f('fk_prescription_items_route_id_medication_routes'), ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['frequency_id'], ['core.medication_frequencies.id'], name=op.f('fk_prescription_items_frequency_id_medication_frequencies'), ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['instruction_id'], ['core.medication_instructions.id'], name=op.f('fk_prescription_items_instruction_id_medication_instructions'), ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_prescription_items')),
        schema='core',
    )
    op.create_index(op.f('idx_core_rx_items_rx_id'), 'prescription_items', ['prescription_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_rx_items_med_id'), 'prescription_items', ['medication_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_rx_items_route_id'), 'prescription_items', ['route_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_rx_items_freq_id'), 'prescription_items', ['frequency_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_rx_items_status'), 'prescription_items', ['status'], unique=False, schema='core')


def downgrade() -> None:
    op.drop_table('prescription_items', schema='core')
    op.drop_table('prescriptions', schema='core')
    op.drop_table('medications', schema='core')
    op.drop_table('medication_instructions', schema='core')
    op.drop_table('medication_frequencies', schema='core')
    op.drop_table('medication_routes', schema='core')
    op.drop_table('medication_categories', schema='core')
