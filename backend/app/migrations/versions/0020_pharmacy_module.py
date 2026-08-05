"""Sprint 6: Pharmacy Module database schema.

Revision ID: 0020_pharmacy_module
Revises: 0019_medication_management
Create Date: 2026-08-05 18:00:00.000000

"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '0020_pharmacy_module'
down_revision = '0019_medication_management'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # 1. Create core.pharmacies
    op.create_table(
        'pharmacies',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('name', sa.String(length=200), nullable=False),
        sa.Column('code', sa.String(length=50), nullable=False, comment='Unique pharmacy code'),
        sa.Column('pharmacy_type', sa.String(length=30), nullable=False, server_default='hospital', comment='Type: hospital, retail, outpatient, inpatient, clinical, external'),
        sa.Column('hospital_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('license_number', sa.String(length=100), nullable=True),
        sa.Column('npi', sa.String(length=20), nullable=True, comment='National Provider Identifier'),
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
        sa.CheckConstraint("pharmacy_type IN ('hospital', 'retail', 'outpatient', 'inpatient', 'clinical', 'external')", name=op.f('ck_pharmacies_pharmacy_type')),
        sa.ForeignKeyConstraint(['hospital_id'], ['integration.hospitals.id'], name=op.f('fk_pharmacies_hospital_id_hospitals'), ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_pharmacies')),
        sa.UniqueConstraint('code', name=op.f('uq_pharmacies_code')),
        schema='core',
    )
    op.create_index(op.f('idx_core_pharmacies_code'), 'pharmacies', ['code'], unique=True, schema='core')
    op.create_index(op.f('idx_core_pharmacies_name'), 'pharmacies', ['name'], unique=False, schema='core')
    op.create_index(op.f('idx_core_pharmacies_type'), 'pharmacies', ['pharmacy_type'], unique=False, schema='core')
    op.create_index(op.f('idx_core_pharmacies_hosp_id'), 'pharmacies', ['hospital_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_pharmacies_active'), 'pharmacies', ['is_active'], unique=False, schema='core')

    # 2. Create core.inventory_references
    op.create_table(
        'inventory_references',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('pharmacy_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('medication_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('sku', sa.String(length=100), nullable=False, comment='Stock Keeping Unit or item reference code'),
        sa.Column('lot_number', sa.String(length=100), nullable=True, comment='Manufacturer lot number'),
        sa.Column('expiration_date', sa.Date(), nullable=True, comment='Expiration date'),
        sa.Column('batch_code', sa.String(length=100), nullable=True, comment='Production batch code'),
        sa.Column('location_code', sa.String(length=100), nullable=True, comment='Storage location code'),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('updated_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['pharmacy_id'], ['core.pharmacies.id'], name=op.f('fk_inventory_references_pharmacy_id_pharmacies'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['medication_id'], ['core.medications.id'], name=op.f('fk_inventory_references_medication_id_medications'), ondelete='RESTRICT'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_inventory_references')),
        schema='core',
    )
    op.create_index(op.f('idx_core_inv_ref_sku'), 'inventory_references', ['sku'], unique=False, schema='core')
    op.create_index(op.f('idx_core_inv_ref_pharmacy_id'), 'inventory_references', ['pharmacy_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_inv_ref_med_id'), 'inventory_references', ['medication_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_inv_ref_lot'), 'inventory_references', ['lot_number'], unique=False, schema='core')
    op.create_index(op.f('idx_core_inv_ref_exp'), 'inventory_references', ['expiration_date'], unique=False, schema='core')
    op.create_index(op.f('idx_core_inv_ref_active'), 'inventory_references', ['is_active'], unique=False, schema='core')

    # 3. Create core.medication_dispenses
    op.create_table(
        'medication_dispenses',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('dispense_number', sa.String(length=50), nullable=False, comment='Unique dispense tracking number'),
        sa.Column('pharmacy_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('patient_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('medication_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('prescription_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('prescription_item_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('encounter_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('inventory_reference_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('dispenser_id', postgresql.UUID(as_uuid=True), nullable=True, comment='Pharmacist or staff dispensing medication'),
        sa.Column('status', sa.String(length=30), nullable=False, server_default='pending', comment='Status: pending, in_progress, dispensed, cancelled, on_hold'),
        sa.Column('quantity_dispensed', sa.Numeric(precision=10, scale=2), nullable=False, server_default='1.0'),
        sa.Column('unit_of_measure', sa.String(length=50), nullable=True),
        sa.Column('days_supply', sa.Integer(), nullable=True),
        sa.Column('dispensed_date', sa.DateTime(timezone=True), nullable=True),
        sa.Column('dosage_instruction', sa.Text(), nullable=True),
        sa.Column('substitution_made', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('substitution_reason', sa.Text(), nullable=True),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('cancellation_reason', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('updated_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("status IN ('pending', 'in_progress', 'dispensed', 'cancelled', 'on_hold', 'entered_in_error')", name=op.f('ck_medication_dispenses_status')),
        sa.CheckConstraint('quantity_dispensed >= 0', name=op.f('ck_medication_dispenses_quantity')),
        sa.CheckConstraint('days_supply IS NULL OR days_supply > 0', name=op.f('ck_medication_dispenses_days_supply')),
        sa.ForeignKeyConstraint(['pharmacy_id'], ['core.pharmacies.id'], name=op.f('fk_medication_dispenses_pharmacy_id_pharmacies'), ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['patient_id'], ['core.patients.id'], name=op.f('fk_medication_dispenses_patient_id_patients'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['medication_id'], ['core.medications.id'], name=op.f('fk_medication_dispenses_medication_id_medications'), ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['prescription_id'], ['core.prescriptions.id'], name=op.f('fk_medication_dispenses_prescription_id_prescriptions'), ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['prescription_item_id'], ['core.prescription_items.id'], name=op.f('fk_medication_dispenses_prescription_item_id_prescription_items'), ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['encounter_id'], ['core.encounters.id'], name=op.f('fk_medication_dispenses_encounter_id_encounters'), ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['inventory_reference_id'], ['core.inventory_references.id'], name=op.f('fk_medication_dispenses_inventory_reference_id_inventory_references'), ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['dispenser_id'], ['security.users.id'], name=op.f('fk_medication_dispenses_dispenser_id_users'), ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_medication_dispenses')),
        sa.UniqueConstraint('dispense_number', name=op.f('uq_medication_dispenses_dispense_number')),
        schema='core',
    )
    op.create_index(op.f('idx_core_med_disp_num'), 'medication_dispenses', ['dispense_number'], unique=True, schema='core')
    op.create_index(op.f('idx_core_med_disp_pharmacy_id'), 'medication_dispenses', ['pharmacy_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_med_disp_patient_id'), 'medication_dispenses', ['patient_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_med_disp_med_id'), 'medication_dispenses', ['medication_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_med_disp_rx_id'), 'medication_dispenses', ['prescription_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_med_disp_status'), 'medication_dispenses', ['status'], unique=False, schema='core')
    op.create_index(op.f('idx_core_med_disp_date'), 'medication_dispenses', ['dispensed_date'], unique=False, schema='core')

    # 4. Create core.medication_administrations
    op.create_table(
        'medication_administrations',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('administration_number', sa.String(length=50), nullable=False, comment='Unique MAR record identifier'),
        sa.Column('patient_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('medication_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('dispense_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('prescription_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('encounter_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('administered_by_id', postgresql.UUID(as_uuid=True), nullable=True, comment='Practitioner/Nurse user ID'),
        sa.Column('administered_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()'), comment='Time of administration'),
        sa.Column('dose_quantity', sa.Numeric(precision=10, scale=2), nullable=False, comment='Dose quantity'),
        sa.Column('dose_unit', sa.String(length=50), nullable=False, comment='Dose unit'),
        sa.Column('route', sa.String(length=50), nullable=True),
        sa.Column('site', sa.String(length=100), nullable=True),
        sa.Column('status', sa.String(length=30), nullable=False, server_default='given', comment='Status: given, not_given, refused, self_administered, partially_administered'),
        sa.Column('reason_not_given', sa.Text(), nullable=True),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('updated_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("status IN ('given', 'not_given', 'refused', 'self_administered', 'partially_administered')", name=op.f('ck_med_admin_status')),
        sa.CheckConstraint('dose_quantity > 0', name=op.f('ck_med_admin_dose_quantity')),
        sa.ForeignKeyConstraint(['patient_id'], ['core.patients.id'], name=op.f('fk_medication_administrations_patient_id_patients'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['medication_id'], ['core.medications.id'], name=op.f('fk_medication_administrations_medication_id_medications'), ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['dispense_id'], ['core.medication_dispenses.id'], name=op.f('fk_medication_administrations_dispense_id_medication_dispenses'), ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['prescription_id'], ['core.prescriptions.id'], name=op.f('fk_medication_administrations_prescription_id_prescriptions'), ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['encounter_id'], ['core.encounters.id'], name=op.f('fk_medication_administrations_encounter_id_encounters'), ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['administered_by_id'], ['security.users.id'], name=op.f('fk_medication_administrations_administered_by_id_users'), ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_medication_administrations')),
        sa.UniqueConstraint('administration_number', name=op.f('uq_medication_administrations_administration_number')),
        schema='core',
    )
    op.create_index(op.f('idx_core_med_admin_num'), 'medication_administrations', ['administration_number'], unique=True, schema='core')
    op.create_index(op.f('idx_core_med_admin_patient_id'), 'medication_administrations', ['patient_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_med_admin_med_id'), 'medication_administrations', ['medication_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_med_admin_dispense_id'), 'medication_administrations', ['dispense_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_med_admin_admin_by'), 'medication_administrations', ['administered_by_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_med_admin_admin_at'), 'medication_administrations', ['administered_at'], unique=False, schema='core')
    op.create_index(op.f('idx_core_med_admin_status'), 'medication_administrations', ['status'], unique=False, schema='core')

    # 5. Create core.dispense_histories
    op.create_table(
        'dispense_histories',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('dispense_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('previous_status', sa.String(length=30), nullable=True),
        sa.Column('new_status', sa.String(length=30), nullable=False),
        sa.Column('changed_by_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('changed_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('change_reason', sa.Text(), nullable=True),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('updated_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['dispense_id'], ['core.medication_dispenses.id'], name=op.f('fk_dispense_histories_dispense_id_medication_dispenses'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['changed_by_id'], ['security.users.id'], name=op.f('fk_dispense_histories_changed_by_id_users'), ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_dispense_histories')),
        schema='core',
    )
    op.create_index(op.f('idx_core_disp_hist_disp_id'), 'dispense_histories', ['dispense_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_disp_hist_new_status'), 'dispense_histories', ['new_status'], unique=False, schema='core')
    op.create_index(op.f('idx_core_disp_hist_changed_at'), 'dispense_histories', ['changed_at'], unique=False, schema='core')


def downgrade() -> None:
    op.drop_table('dispense_histories', schema='core')
    op.drop_table('medication_administrations', schema='core')
    op.drop_table('medication_dispenses', schema='core')
    op.drop_table('inventory_references', schema='core')
    op.drop_table('pharmacies', schema='core')
