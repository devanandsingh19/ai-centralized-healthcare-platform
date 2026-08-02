"""Sprint 5: Allergies and Immunizations database schema.

Revision ID: 0014_allergies_and_immunizations
Revises: 0013_diagnosis_management
Create Date: 2026-08-02 12:30:00.000000

"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '0014_allergies_and_immunizations'
down_revision = '0013_diagnosis_management'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # 1. Create core.allergies
    op.create_table(
        'allergies',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('patient_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('encounter_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('allergy_type', sa.String(length=30), nullable=False, comment='Type: drug, food, environmental, biologic, other'),
        sa.Column('allergen', sa.String(length=200), nullable=False),
        sa.Column('substance_code', sa.String(length=50), nullable=True),
        sa.Column('severity', sa.String(length=20), nullable=False, server_default='moderate', comment='Severity: mild, moderate, severe, life_threatening'),
        sa.Column('status', sa.String(length=20), nullable=False, server_default='active', comment='Status: active, inactive, resolved, refuted'),
        sa.Column('onset_date', sa.Date(), nullable=True),
        sa.Column('recorded_date', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('recorded_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('updated_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("allergy_type IN ('drug', 'food', 'environmental', 'biologic', 'other')", name=op.f('ck_allergies_allergy_type')),
        sa.CheckConstraint("severity IN ('mild', 'moderate', 'severe', 'life_threatening')", name=op.f('ck_allergies_severity')),
        sa.CheckConstraint("status IN ('active', 'inactive', 'resolved', 'refuted')", name=op.f('ck_allergies_status')),
        sa.ForeignKeyConstraint(['patient_id'], ['core.patients.id'], name=op.f('fk_allergies_patient_id_patients'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['encounter_id'], ['core.encounters.id'], name=op.f('fk_allergies_encounter_id_encounters'), ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['recorded_by'], ['security.users.id'], name=op.f('fk_allergies_recorded_by_users'), ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_allergies')),
        schema='core',
    )
    op.create_index(op.f('idx_core_allergies_patient_id'), 'allergies', ['patient_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_allergies_encounter_id'), 'allergies', ['encounter_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_allergies_allergy_type'), 'allergies', ['allergy_type'], unique=False, schema='core')
    op.create_index(op.f('idx_core_allergies_allergen'), 'allergies', ['allergen'], unique=False, schema='core')
    op.create_index(op.f('idx_core_allergies_severity'), 'allergies', ['severity'], unique=False, schema='core')
    op.create_index(op.f('idx_core_allergies_status'), 'allergies', ['status'], unique=False, schema='core')
    op.create_index(op.f('idx_core_allergies_recorded_by'), 'allergies', ['recorded_by'], unique=False, schema='core')

    # 2. Create core.allergy_reactions
    op.create_table(
        'allergy_reactions',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('allergy_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('reaction_description', sa.String(length=200), nullable=False),
        sa.Column('reaction_code', sa.String(length=50), nullable=True),
        sa.Column('severity', sa.String(length=20), nullable=True, comment='Severity: mild, moderate, severe, life_threatening'),
        sa.Column('onset_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('updated_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("severity IS NULL OR severity IN ('mild', 'moderate', 'severe', 'life_threatening')", name=op.f('ck_allergy_reactions_severity')),
        sa.ForeignKeyConstraint(['allergy_id'], ['core.allergies.id'], name=op.f('fk_allergy_reactions_allergy_id_allergies'), ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_allergy_reactions')),
        schema='core',
    )
    op.create_index(op.f('idx_core_allergy_reactions_allergy_id'), 'allergy_reactions', ['allergy_id'], unique=False, schema='core')

    # 3. Create core.vaccines
    op.create_table(
        'vaccines',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('code', sa.String(length=50), nullable=False, comment='Vaccine code (CVX, CPT, or unique code)'),
        sa.Column('name', sa.String(length=200), nullable=False),
        sa.Column('trade_name', sa.String(length=200), nullable=True),
        sa.Column('target_disease', sa.String(length=200), nullable=False),
        sa.Column('manufacturer', sa.String(length=200), nullable=True),
        sa.Column('dose_quantity', sa.String(length=50), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('updated_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_vaccines')),
        sa.UniqueConstraint('code', name=op.f('uq_vaccines_code')),
        schema='core',
    )
    op.create_index(op.f('idx_core_vaccines_code'), 'vaccines', ['code'], unique=True, schema='core')
    op.create_index(op.f('idx_core_vaccines_name'), 'vaccines', ['name'], unique=False, schema='core')
    op.create_index(op.f('idx_core_vaccines_is_active'), 'vaccines', ['is_active'], unique=False, schema='core')

    # 4. Create core.immunizations
    op.create_table(
        'immunizations',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('patient_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('encounter_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('vaccine_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('vaccine_name', sa.String(length=200), nullable=False),
        sa.Column('cvx_code', sa.String(length=20), nullable=True),
        sa.Column('dose_number', sa.Integer(), nullable=True),
        sa.Column('total_doses', sa.Integer(), nullable=True),
        sa.Column('administration_date', sa.Date(), nullable=False),
        sa.Column('expiration_date', sa.Date(), nullable=True),
        sa.Column('lot_number', sa.String(length=100), nullable=True),
        sa.Column('site', sa.String(length=50), nullable=True),
        sa.Column('route', sa.String(length=50), nullable=True),
        sa.Column('status', sa.String(length=20), nullable=False, server_default='completed', comment='Status: completed, entered_in_error, not_done'),
        sa.Column('administered_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('updated_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("status IN ('completed', 'entered_in_error', 'not_done')", name=op.f('ck_immunizations_status')),
        sa.ForeignKeyConstraint(['patient_id'], ['core.patients.id'], name=op.f('fk_immunizations_patient_id_patients'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['encounter_id'], ['core.encounters.id'], name=op.f('fk_immunizations_encounter_id_encounters'), ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['vaccine_id'], ['core.vaccines.id'], name=op.f('fk_immunizations_vaccine_id_vaccines'), ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['administered_by'], ['security.users.id'], name=op.f('fk_immunizations_administered_by_users'), ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_immunizations')),
        schema='core',
    )
    op.create_index(op.f('idx_core_immunizations_patient_id'), 'immunizations', ['patient_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_immunizations_encounter_id'), 'immunizations', ['encounter_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_immunizations_vaccine_id'), 'immunizations', ['vaccine_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_immunizations_vaccine_name'), 'immunizations', ['vaccine_name'], unique=False, schema='core')
    op.create_index(op.f('idx_core_immunizations_administration_date'), 'immunizations', ['administration_date'], unique=False, schema='core')
    op.create_index(op.f('idx_core_immunizations_status'), 'immunizations', ['status'], unique=False, schema='core')
    op.create_index(op.f('idx_core_immunizations_administered_by'), 'immunizations', ['administered_by'], unique=False, schema='core')

    # 5. Create core.immunization_history
    op.create_table(
        'immunization_history',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('immunization_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('changed_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('previous_status', sa.String(length=20), nullable=True),
        sa.Column('new_status', sa.String(length=20), nullable=False),
        sa.Column('change_reason', sa.Text(), nullable=True),
        sa.Column('changed_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('updated_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['immunization_id'], ['core.immunizations.id'], name=op.f('fk_immunization_history_immunization_id_immunizations'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['changed_by'], ['security.users.id'], name=op.f('fk_immunization_history_changed_by_users'), ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_immunization_history')),
        schema='core',
    )
    op.create_index(op.f('idx_core_immunization_history_immunization_id'), 'immunization_history', ['immunization_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_immunization_history_changed_by'), 'immunization_history', ['changed_by'], unique=False, schema='core')


def downgrade() -> None:
    # 5. Drop core.immunization_history
    op.drop_index(op.f('idx_core_immunization_history_changed_by'), table_name='immunization_history', schema='core')
    op.drop_index(op.f('idx_core_immunization_history_immunization_id'), table_name='immunization_history', schema='core')
    op.drop_table('immunization_history', schema='core')

    # 4. Drop core.immunizations
    op.drop_index(op.f('idx_core_immunizations_administered_by'), table_name='immunizations', schema='core')
    op.drop_index(op.f('idx_core_immunizations_status'), table_name='immunizations', schema='core')
    op.drop_index(op.f('idx_core_immunizations_administration_date'), table_name='immunizations', schema='core')
    op.drop_index(op.f('idx_core_immunizations_vaccine_name'), table_name='immunizations', schema='core')
    op.drop_index(op.f('idx_core_immunizations_vaccine_id'), table_name='immunizations', schema='core')
    op.drop_index(op.f('idx_core_immunizations_encounter_id'), table_name='immunizations', schema='core')
    op.drop_index(op.f('idx_core_immunizations_patient_id'), table_name='immunizations', schema='core')
    op.drop_table('immunizations', schema='core')

    # 3. Drop core.vaccines
    op.drop_index(op.f('idx_core_vaccines_is_active'), table_name='vaccines', schema='core')
    op.drop_index(op.f('idx_core_vaccines_name'), table_name='vaccines', schema='core')
    op.drop_index(op.f('idx_core_vaccines_code'), table_name='vaccines', schema='core')
    op.drop_table('vaccines', schema='core')

    # 2. Drop core.allergy_reactions
    op.drop_index(op.f('idx_core_allergy_reactions_allergy_id'), table_name='allergy_reactions', schema='core')
    op.drop_table('allergy_reactions', schema='core')

    # 1. Drop core.allergies
    op.drop_index(op.f('idx_core_allergies_recorded_by'), table_name='allergies', schema='core')
    op.drop_index(op.f('idx_core_allergies_status'), table_name='allergies', schema='core')
    op.drop_index(op.f('idx_core_allergies_severity'), table_name='allergies', schema='core')
    op.drop_index(op.f('idx_core_allergies_allergen'), table_name='allergies', schema='core')
    op.drop_index(op.f('idx_core_allergies_allergy_type'), table_name='allergies', schema='core')
    op.drop_index(op.f('idx_core_allergies_encounter_id'), table_name='allergies', schema='core')
    op.drop_index(op.f('idx_core_allergies_patient_id'), table_name='allergies', schema='core')
    op.drop_table('allergies', schema='core')
