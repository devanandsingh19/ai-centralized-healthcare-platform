"""Sprint 4: Patient Support Information tables (emergency contacts, insurance providers, patient insurance policies).

Revision ID: 0009_patient_support_information
Revises: 0008_patient_management
Create Date: 2026-08-01 21:00:00.000000

"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '0009_patient_support_information'
down_revision = '0008_patient_management'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # 1. Create core.patient_emergency_contacts
    op.create_table(
        'patient_emergency_contacts',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('patient_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('contact_name', sa.String(length=200), nullable=False),
        sa.Column('relationship', sa.String(length=50), nullable=False, comment='Relationship: spouse, parent, child, sibling, guardian, friend, other'),
        sa.Column('phone', sa.String(length=20), nullable=False),
        sa.Column('alternate_phone', sa.String(length=20), nullable=True),
        sa.Column('email', sa.String(length=255), nullable=True),
        sa.Column('address_line_1', sa.Text(), nullable=True),
        sa.Column('city', sa.String(length=100), nullable=True),
        sa.Column('state', sa.String(length=100), nullable=True),
        sa.Column('postal_code', sa.String(length=20), nullable=True),
        sa.Column('is_primary', sa.Boolean(), nullable=False, server_default='false', comment='Primary emergency contact flag'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('updated_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['patient_id'], ['core.patients.id'], name=op.f('fk_patient_emergency_contacts_patient_id_patients'), ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_patient_emergency_contacts')),
        schema='core',
    )
    op.create_index(op.f('idx_core_patient_emergency_contacts_patient_id'), 'patient_emergency_contacts', ['patient_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_patient_emergency_contacts_contact_name'), 'patient_emergency_contacts', ['contact_name'], unique=False, schema='core')
    op.create_index(op.f('idx_core_patient_emergency_contacts_phone'), 'patient_emergency_contacts', ['phone'], unique=False, schema='core')
    op.create_index(op.f('idx_core_patient_emergency_contacts_is_primary'), 'patient_emergency_contacts', ['is_primary'], unique=False, schema='core')

    # 2. Create core.insurance_providers
    op.create_table(
        'insurance_providers',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('payer_code', sa.String(length=50), nullable=False, comment='Unique Payer Identification Code'),
        sa.Column('name', sa.String(length=200), nullable=False, comment='Insurance company name'),
        sa.Column('plan_type', sa.String(length=50), nullable=True, comment='Plan type: HMO, PPO, EPO, POS, Medicare, Medicaid, Commercial'),
        sa.Column('phone', sa.String(length=20), nullable=True),
        sa.Column('email', sa.String(length=255), nullable=True),
        sa.Column('website', sa.String(length=255), nullable=True),
        sa.Column('portal_url', sa.String(length=255), nullable=True, comment='Portal URL for eligibility checks'),
        sa.Column('claims_address', sa.Text(), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('updated_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_insurance_providers')),
        sa.UniqueConstraint('payer_code', name=op.f('uq_insurance_providers_payer_code')),
        schema='core',
    )
    op.create_index(op.f('idx_core_insurance_providers_payer_code'), 'insurance_providers', ['payer_code'], unique=True, schema='core')
    op.create_index(op.f('idx_core_insurance_providers_name'), 'insurance_providers', ['name'], unique=False, schema='core')
    op.create_index(op.f('idx_core_insurance_providers_is_active'), 'insurance_providers', ['is_active'], unique=False, schema='core')

    # 3. Create core.patient_insurance
    op.create_table(
        'patient_insurance',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('patient_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('provider_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('policy_number', sa.String(length=100), nullable=False, comment='Insurance policy / member ID number'),
        sa.Column('group_number', sa.String(length=100), nullable=True, comment='Employer or plan group number'),
        sa.Column('subscriber_name', sa.String(length=200), nullable=False, comment='Primary policy subscriber name'),
        sa.Column('subscriber_id', sa.String(length=100), nullable=True, comment='Subscriber ID'),
        sa.Column('subscriber_relationship', sa.String(length=50), nullable=False, server_default='self', comment='Subscriber relationship: self, spouse, child, parent, other'),
        sa.Column('coverage_type', sa.String(length=50), nullable=False, server_default='primary', comment='Coverage level priority: primary, secondary, tertiary'),
        sa.Column('coverage_start_date', sa.Date(), nullable=False, comment='Coverage effective start date'),
        sa.Column('coverage_end_date', sa.Date(), nullable=True, comment='Coverage termination date'),
        sa.Column('copay_amount', sa.Float(), nullable=True, comment='Standard copay amount'),
        sa.Column('deductible_amount', sa.Float(), nullable=True, comment='Annual deductible amount'),
        sa.Column('validation_status', sa.String(length=50), nullable=False, server_default='pending', comment='Validation status: pending, verified, rejected, expired'),
        sa.Column('validation_date', sa.DateTime(timezone=True), nullable=True, comment='Timestamp of last eligibility validation check'),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('updated_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['patient_id'], ['core.patients.id'], name=op.f('fk_patient_insurance_patient_id_patients'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['provider_id'], ['core.insurance_providers.id'], name=op.f('fk_patient_insurance_provider_id_insurance_providers'), ondelete='RESTRICT'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_patient_insurance')),
        schema='core',
    )
    op.create_index(op.f('idx_core_patient_insurance_patient_id'), 'patient_insurance', ['patient_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_patient_insurance_provider_id'), 'patient_insurance', ['provider_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_patient_insurance_policy_number'), 'patient_insurance', ['policy_number'], unique=False, schema='core')
    op.create_index(op.f('idx_core_patient_insurance_group_number'), 'patient_insurance', ['group_number'], unique=False, schema='core')
    op.create_index(op.f('idx_core_patient_insurance_coverage_type'), 'patient_insurance', ['coverage_type'], unique=False, schema='core')
    op.create_index(op.f('idx_core_patient_insurance_validation_status'), 'patient_insurance', ['validation_status'], unique=False, schema='core')
    op.create_index(op.f('idx_core_patient_insurance_is_active'), 'patient_insurance', ['is_active'], unique=False, schema='core')


def downgrade() -> None:
    op.drop_table('patient_insurance', schema='core')
    op.drop_table('insurance_providers', schema='core')
    op.drop_table('patient_emergency_contacts', schema='core')
