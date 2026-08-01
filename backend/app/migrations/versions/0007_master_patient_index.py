"""Sprint 4: Master Patient Index (MPI) tables.

Revision ID: 0007_master_patient_index
Revises: 0006_integration_foundation
Create Date: 2026-08-01 20:30:00.000000

"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '0007_master_patient_index'
down_revision = '0006_integration_foundation'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Ensure 'core' schema exists
    op.execute("CREATE SCHEMA IF NOT EXISTS core")

    # 1. Create core.master_patient_index
    op.create_table(
        'master_patient_index',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('eupid', sa.String(length=50), nullable=False, comment='Enterprise Unique Patient ID'),
        sa.Column('status', sa.String(length=20), nullable=False, server_default='active', comment='Status: active, merged, inactive'),
        sa.Column('primary_patient_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('confidence_score', sa.Float(), nullable=False, server_default='1.0'),
        sa.Column('merged_into_mpi_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('updated_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['merged_into_mpi_id'], ['core.master_patient_index.id'], name=op.f('fk_master_patient_index_merged_into_mpi_id_master_patient_index'), ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_master_patient_index')),
        sa.UniqueConstraint('eupid', name=op.f('uq_master_patient_index_eupid')),
        schema='core',
    )
    op.create_index(op.f('idx_core_master_patient_index_eupid'), 'master_patient_index', ['eupid'], unique=True, schema='core')
    op.create_index(op.f('idx_core_master_patient_index_status'), 'master_patient_index', ['status'], unique=False, schema='core')
    op.create_index(op.f('idx_core_master_patient_index_primary_patient_id'), 'master_patient_index', ['primary_patient_id'], unique=False, schema='core')

    # 2. Create core.patients
    op.create_table(
        'patients',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('mpi_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('hospital_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('first_name', sa.String(length=100), nullable=False),
        sa.Column('middle_name', sa.String(length=100), nullable=True),
        sa.Column('last_name', sa.String(length=100), nullable=False),
        sa.Column('date_of_birth', sa.Date(), nullable=False),
        sa.Column('gender', sa.String(length=20), nullable=False, server_default='unknown'),
        sa.Column('blood_group', sa.String(length=10), nullable=True),
        sa.Column('marital_status', sa.String(length=20), nullable=True),
        sa.Column('email', sa.String(length=255), nullable=True),
        sa.Column('phone', sa.String(length=20), nullable=True),
        sa.Column('national_id', sa.String(length=50), nullable=True),
        sa.Column('address_line_1', sa.Text(), nullable=True),
        sa.Column('address_line_2', sa.Text(), nullable=True),
        sa.Column('city', sa.String(length=100), nullable=True),
        sa.Column('state', sa.String(length=100), nullable=True),
        sa.Column('country', sa.String(length=100), nullable=True, server_default='USA'),
        sa.Column('postal_code', sa.String(length=20), nullable=True),
        sa.Column('emergency_contact_name', sa.String(length=200), nullable=True),
        sa.Column('emergency_contact_phone', sa.String(length=20), nullable=True),
        sa.Column('emergency_contact_relationship', sa.String(length=50), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('updated_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['hospital_id'], ['integration.hospitals.id'], name=op.f('fk_patients_hospital_id_hospitals'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['mpi_id'], ['core.master_patient_index.id'], name=op.f('fk_patients_mpi_id_master_patient_index'), ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_patients')),
        schema='core',
    )
    op.create_index(op.f('idx_core_patients_mpi_id'), 'patients', ['mpi_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_patients_hospital_id'), 'patients', ['hospital_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_patients_first_name'), 'patients', ['first_name'], unique=False, schema='core')
    op.create_index(op.f('idx_core_patients_last_name'), 'patients', ['last_name'], unique=False, schema='core')
    op.create_index(op.f('idx_core_patients_date_of_birth'), 'patients', ['date_of_birth'], unique=False, schema='core')
    op.create_index(op.f('idx_core_patients_email'), 'patients', ['email'], unique=False, schema='core')
    op.create_index(op.f('idx_core_patients_phone'), 'patients', ['phone'], unique=False, schema='core')
    op.create_index(op.f('idx_core_patients_national_id'), 'patients', ['national_id'], unique=False, schema='core')

    # Add foreign key from master_patient_index to patients now that patients table exists
    op.create_foreign_key(
        op.f('fk_master_patient_index_primary_patient_id_patients'),
        'master_patient_index', 'patients',
        ['primary_patient_id'], ['id'],
        source_schema='core', referent_schema='core',
        ondelete='SET NULL',
    )

    # 3. Create core.patient_identifiers
    op.create_table(
        'patient_identifiers',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('patient_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('mpi_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('hospital_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('identifier_type', sa.String(length=50), nullable=False, server_default='MRN', comment='Identifier type: MRN, SSN, NATIONAL_ID, PASSPORT'),
        sa.Column('identifier_value', sa.String(length=100), nullable=False),
        sa.Column('issuing_authority', sa.String(length=150), nullable=True),
        sa.Column('is_primary', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('updated_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['hospital_id'], ['integration.hospitals.id'], name=op.f('fk_patient_identifiers_hospital_id_hospitals'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['mpi_id'], ['core.master_patient_index.id'], name=op.f('fk_patient_identifiers_mpi_id_master_patient_index'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['patient_id'], ['core.patients.id'], name=op.f('fk_patient_identifiers_patient_id_patients'), ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_patient_identifiers')),
        sa.UniqueConstraint('hospital_id', 'identifier_type', 'identifier_value', name='uq_patient_identifiers_hospital_type_value'),
        schema='core',
    )
    op.create_index(op.f('idx_core_patient_identifiers_patient_id'), 'patient_identifiers', ['patient_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_patient_identifiers_mpi_id'), 'patient_identifiers', ['mpi_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_patient_identifiers_hospital_id'), 'patient_identifiers', ['hospital_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_patient_identifiers_identifier_value'), 'patient_identifiers', ['identifier_value'], unique=False, schema='core')

    # 4. Create core.patient_aliases
    op.create_table(
        'patient_aliases',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('patient_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('mpi_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('alias_first_name', sa.String(length=100), nullable=True),
        sa.Column('alias_last_name', sa.String(length=100), nullable=True),
        sa.Column('alias_type', sa.String(length=50), nullable=False, server_default='maiden_name', comment='Alias type: maiden_name, nickname, legal_alias'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('updated_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['mpi_id'], ['core.master_patient_index.id'], name=op.f('fk_patient_aliases_mpi_id_master_patient_index'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['patient_id'], ['core.patients.id'], name=op.f('fk_patient_aliases_patient_id_patients'), ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_patient_aliases')),
        schema='core',
    )
    op.create_index(op.f('idx_core_patient_aliases_patient_id'), 'patient_aliases', ['patient_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_patient_aliases_mpi_id'), 'patient_aliases', ['mpi_id'], unique=False, schema='core')

    # 5. Create core.patient_merge_history
    op.create_table(
        'patient_merge_history',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('target_mpi_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('source_mpi_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('target_patient_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('source_patient_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('merged_by_user_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('merge_reason', sa.Text(), nullable=False),
        sa.Column('confidence_score', sa.Float(), nullable=True),
        sa.Column('snapshot_data', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('status', sa.String(length=20), nullable=False, server_default='merged', comment='Status: merged, unmerged'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('updated_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['merged_by_user_id'], ['security.users.id'], name=op.f('fk_patient_merge_history_merged_by_user_id_users'), ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['source_mpi_id'], ['core.master_patient_index.id'], name=op.f('fk_patient_merge_history_source_mpi_id_master_patient_index'), ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['source_patient_id'], ['core.patients.id'], name=op.f('fk_patient_merge_history_source_patient_id_patients'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['target_mpi_id'], ['core.master_patient_index.id'], name=op.f('fk_patient_merge_history_target_mpi_id_master_patient_index'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['target_patient_id'], ['core.patients.id'], name=op.f('fk_patient_merge_history_target_patient_id_patients'), ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_patient_merge_history')),
        schema='core',
    )
    op.create_index(op.f('idx_core_patient_merge_history_target_mpi_id'), 'patient_merge_history', ['target_mpi_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_patient_merge_history_source_mpi_id'), 'patient_merge_history', ['source_mpi_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_patient_merge_history_target_patient_id'), 'patient_merge_history', ['target_patient_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_patient_merge_history_source_patient_id'), 'patient_merge_history', ['source_patient_id'], unique=False, schema='core')


def downgrade() -> None:
    op.drop_table('patient_merge_history', schema='core')
    op.drop_table('patient_aliases', schema='core')
    op.drop_table('patient_identifiers', schema='core')
    op.drop_constraint(op.f('fk_master_patient_index_primary_patient_id_patients'), 'master_patient_index', schema='core', type_='foreignkey')
    op.drop_table('patients', schema='core')
    op.drop_table('master_patient_index', schema='core')
