"""Sprint 4: Patient Management tables (addresses, contact info, guardians, demographic metadata).

Revision ID: 0008_patient_management
Revises: 0007_master_patient_index
Create Date: 2026-08-01 20:45:00.000000

"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '0008_patient_management'
down_revision = '0007_master_patient_index'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # 1. Add demographic fields to core.patients table
    op.add_column('patients', sa.Column('nationality', sa.String(length=100), nullable=True, server_default='American'), schema='core')
    op.add_column('patients', sa.Column('preferred_language', sa.String(length=50), nullable=True, server_default='English'), schema='core')
    op.add_column('patients', sa.Column('religion', sa.String(length=100), nullable=True), schema='core')
    op.add_column('patients', sa.Column('ethnicity', sa.String(length=100), nullable=True), schema='core')

    op.create_index(op.f('idx_core_patients_nationality'), 'patients', ['nationality'], unique=False, schema='core')
    op.create_index(op.f('idx_core_patients_preferred_language'), 'patients', ['preferred_language'], unique=False, schema='core')

    # 2. Create core.patient_addresses
    op.create_table(
        'patient_addresses',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('patient_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('address_type', sa.String(length=50), nullable=False, server_default='home', comment='Address type: home, work, billing, mailing, temporary'),
        sa.Column('address_line_1', sa.Text(), nullable=False),
        sa.Column('address_line_2', sa.Text(), nullable=True),
        sa.Column('city', sa.String(length=100), nullable=False),
        sa.Column('state', sa.String(length=100), nullable=False),
        sa.Column('country', sa.String(length=100), nullable=False, server_default='USA'),
        sa.Column('postal_code', sa.String(length=20), nullable=False),
        sa.Column('is_primary', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('updated_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['patient_id'], ['core.patients.id'], name=op.f('fk_patient_addresses_patient_id_patients'), ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_patient_addresses')),
        schema='core',
    )
    op.create_index(op.f('idx_core_patient_addresses_patient_id'), 'patient_addresses', ['patient_id'], unique=False, schema='core')

    # 3. Create core.patient_contact_info
    op.create_table(
        'patient_contact_info',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('patient_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('contact_type', sa.String(length=50), nullable=False, server_default='phone', comment='Contact type: phone, email, emergency, work_phone, fax'),
        sa.Column('contact_value', sa.String(length=255), nullable=False),
        sa.Column('use_code', sa.String(length=50), nullable=True, server_default='mobile', comment='Use code: mobile, home, work'),
        sa.Column('is_primary', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('preferred_time', sa.String(length=50), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('updated_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['patient_id'], ['core.patients.id'], name=op.f('fk_patient_contact_info_patient_id_patients'), ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_patient_contact_info')),
        schema='core',
    )
    op.create_index(op.f('idx_core_patient_contact_info_patient_id'), 'patient_contact_info', ['patient_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_patient_contact_info_contact_value'), 'patient_contact_info', ['contact_value'], unique=False, schema='core')

    # 4. Create core.patient_guardians
    op.create_table(
        'patient_guardians',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('patient_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('guardian_type', sa.String(length=50), nullable=False, server_default='parent', comment='Guardian type: parent, legal_guardian, spouse, caregiver'),
        sa.Column('first_name', sa.String(length=100), nullable=False),
        sa.Column('last_name', sa.String(length=100), nullable=False),
        sa.Column('relationship', sa.String(length=50), nullable=False),
        sa.Column('phone', sa.String(length=20), nullable=True),
        sa.Column('email', sa.String(length=255), nullable=True),
        sa.Column('address', sa.Text(), nullable=True),
        sa.Column('is_primary', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('updated_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['patient_id'], ['core.patients.id'], name=op.f('fk_patient_guardians_patient_id_patients'), ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_patient_guardians')),
        schema='core',
    )
    op.create_index(op.f('idx_core_patient_guardians_patient_id'), 'patient_guardians', ['patient_id'], unique=False, schema='core')

    # 5. Create core.patient_demographic_metadata
    op.create_table(
        'patient_demographic_metadata',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('patient_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('ethnicity', sa.String(length=100), nullable=True),
        sa.Column('race', sa.String(length=100), nullable=True),
        sa.Column('religion', sa.String(length=100), nullable=True),
        sa.Column('occupation', sa.String(length=150), nullable=True),
        sa.Column('employment_status', sa.String(length=50), nullable=True),
        sa.Column('education_level', sa.String(length=100), nullable=True),
        sa.Column('extra_metadata', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('updated_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['patient_id'], ['core.patients.id'], name=op.f('fk_patient_demographic_metadata_patient_id_patients'), ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_patient_demographic_metadata')),
        sa.UniqueConstraint('patient_id', name=op.f('uq_patient_demographic_metadata_patient_id')),
        schema='core',
    )
    op.create_index(op.f('idx_core_patient_demographic_metadata_patient_id'), 'patient_demographic_metadata', ['patient_id'], unique=True, schema='core')


def downgrade() -> None:
    op.drop_table('patient_demographic_metadata', schema='core')
    op.drop_table('patient_guardians', schema='core')
    op.drop_table('patient_contact_info', schema='core')
    op.drop_table('patient_addresses', schema='core')
    op.drop_index(op.f('idx_core_patients_preferred_language'), table_name='patients', schema='core')
    op.drop_index(op.f('idx_core_patients_nationality'), table_name='patients', schema='core')
    op.drop_column('patients', 'ethnicity', schema='core')
    op.drop_column('patients', 'religion', schema='core')
    op.drop_column('patients', 'preferred_language', schema='core')
    op.drop_column('patients', 'nationality', schema='core')
