"""Sprint 5: Clinical Observations database schema.

Revision ID: 0015_clinical_observations
Revises: 0014_allergies_and_immunizations
Create Date: 2026-08-02 13:00:00.000000

"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '0015_clinical_observations'
down_revision = '0014_allergies_and_immunizations'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # 1. Create core.observation_categories
    op.create_table(
        'observation_categories',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('code', sa.String(length=50), nullable=False, comment='Category code (e.g. vital_signs, exam, procedure, social_history, survey, custom)'),
        sa.Column('name', sa.String(length=100), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('updated_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_observation_categories')),
        sa.UniqueConstraint('code', name=op.f('uq_observation_categories_code')),
        schema='core',
    )
    op.create_index(op.f('idx_core_obs_categories_code'), 'observation_categories', ['code'], unique=True, schema='core')
    op.create_index(op.f('idx_core_obs_categories_is_active'), 'observation_categories', ['is_active'], unique=False, schema='core')

    # 2. Create core.observation_reference_ranges
    op.create_table(
        'observation_reference_ranges',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('observation_code', sa.String(length=50), nullable=False),
        sa.Column('observation_name', sa.String(length=200), nullable=False),
        sa.Column('unit', sa.String(length=50), nullable=True),
        sa.Column('low_val', sa.Numeric(precision=18, scale=6), nullable=True),
        sa.Column('high_val', sa.Numeric(precision=18, scale=6), nullable=True),
        sa.Column('critical_low_val', sa.Numeric(precision=18, scale=6), nullable=True),
        sa.Column('critical_high_val', sa.Numeric(precision=18, scale=6), nullable=True),
        sa.Column('gender', sa.String(length=20), nullable=True, server_default='all', comment='Gender: male, female, other, all'),
        sa.Column('age_min', sa.Integer(), nullable=True),
        sa.Column('age_max', sa.Integer(), nullable=True),
        sa.Column('range_text', sa.String(length=200), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('updated_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("gender IS NULL OR gender IN ('male', 'female', 'other', 'all')", name=op.f('ck_obs_ref_ranges_gender')),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_observation_reference_ranges')),
        schema='core',
    )
    op.create_index(op.f('idx_core_obs_ref_ranges_code'), 'observation_reference_ranges', ['observation_code'], unique=False, schema='core')
    op.create_index(op.f('idx_core_obs_ref_ranges_name'), 'observation_reference_ranges', ['observation_name'], unique=False, schema='core')

    # 3. Create core.vital_signs
    op.create_table(
        'vital_signs',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('patient_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('encounter_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('recorded_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('recorded_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('systolic_bp', sa.Integer(), nullable=True),
        sa.Column('diastolic_bp', sa.Integer(), nullable=True),
        sa.Column('heart_rate', sa.Integer(), nullable=True),
        sa.Column('respiratory_rate', sa.Integer(), nullable=True),
        sa.Column('temperature', sa.Numeric(precision=5, scale=2), nullable=True),
        sa.Column('temperature_unit', sa.String(length=10), nullable=True, server_default='C'),
        sa.Column('weight', sa.Numeric(precision=6, scale=2), nullable=True),
        sa.Column('weight_unit', sa.String(length=10), nullable=True, server_default='kg'),
        sa.Column('height', sa.Numeric(precision=5, scale=2), nullable=True),
        sa.Column('height_unit', sa.String(length=10), nullable=True, server_default='cm'),
        sa.Column('bmi', sa.Numeric(precision=5, scale=2), nullable=True),
        sa.Column('blood_sugar', sa.Numeric(precision=6, scale=2), nullable=True),
        sa.Column('blood_sugar_context', sa.String(length=30), nullable=True),
        sa.Column('oxygen_saturation', sa.Numeric(precision=5, scale=2), nullable=True),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('updated_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("temperature_unit IS NULL OR temperature_unit IN ('C', 'F')", name=op.f('ck_vital_signs_temperature_unit')),
        sa.CheckConstraint("weight_unit IS NULL OR weight_unit IN ('kg', 'lbs')", name=op.f('ck_vital_signs_weight_unit')),
        sa.CheckConstraint("height_unit IS NULL OR height_unit IN ('cm', 'inches')", name=op.f('ck_vital_signs_height_unit')),
        sa.CheckConstraint("blood_sugar_context IS NULL OR blood_sugar_context IN ('fasting', 'random', 'post_prandial')", name=op.f('ck_vital_signs_blood_sugar_context')),
        sa.ForeignKeyConstraint(['patient_id'], ['core.patients.id'], name=op.f('fk_vital_signs_patient_id_patients'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['encounter_id'], ['core.encounters.id'], name=op.f('fk_vital_signs_encounter_id_encounters'), ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['recorded_by'], ['security.users.id'], name=op.f('fk_vital_signs_recorded_by_users'), ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_vital_signs')),
        schema='core',
    )
    op.create_index(op.f('idx_core_vital_signs_patient_id'), 'vital_signs', ['patient_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_vital_signs_encounter_id'), 'vital_signs', ['encounter_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_vital_signs_recorded_by'), 'vital_signs', ['recorded_by'], unique=False, schema='core')
    op.create_index(op.f('idx_core_vital_signs_recorded_at'), 'vital_signs', ['recorded_at'], unique=False, schema='core')

    # 4. Create core.observations
    op.create_table(
        'observations',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('patient_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('encounter_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('doctor_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('category_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('vital_signs_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('category', sa.String(length=50), nullable=False, server_default='vital_signs', comment='Category: vital_signs, exam, procedure, social_history, survey, custom'),
        sa.Column('observation_code', sa.String(length=50), nullable=True),
        sa.Column('observation_name', sa.String(length=200), nullable=False),
        sa.Column('value_string', sa.String(length=500), nullable=True),
        sa.Column('value_numeric', sa.Numeric(precision=18, scale=6), nullable=True),
        sa.Column('value_boolean', sa.Boolean(), nullable=True),
        sa.Column('unit', sa.String(length=50), nullable=True),
        sa.Column('reference_range', sa.String(length=200), nullable=True),
        sa.Column('interpretation', sa.String(length=50), nullable=True, comment='Interpretation: normal, low, high, critical_low, critical_high, abnormal'),
        sa.Column('observed_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('body_site', sa.String(length=100), nullable=True),
        sa.Column('method', sa.String(length=100), nullable=True),
        sa.Column('status', sa.String(length=20), nullable=False, server_default='final', comment='Status: registered, preliminary, final, amended, cancelled'),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('updated_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("interpretation IS NULL OR interpretation IN ('normal', 'low', 'high', 'critical_low', 'critical_high', 'abnormal')", name=op.f('ck_observations_interpretation')),
        sa.CheckConstraint("status IN ('registered', 'preliminary', 'final', 'amended', 'cancelled')", name=op.f('ck_observations_status')),
        sa.ForeignKeyConstraint(['patient_id'], ['core.patients.id'], name=op.f('fk_observations_patient_id_patients'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['encounter_id'], ['core.encounters.id'], name=op.f('fk_observations_encounter_id_encounters'), ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['doctor_id'], ['security.users.id'], name=op.f('fk_observations_doctor_id_users'), ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['category_id'], ['core.observation_categories.id'], name=op.f('fk_observations_category_id_observation_categories'), ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['vital_signs_id'], ['core.vital_signs.id'], name=op.f('fk_observations_vital_signs_id_vital_signs'), ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_observations')),
        schema='core',
    )
    op.create_index(op.f('idx_core_observations_patient_id'), 'observations', ['patient_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_observations_encounter_id'), 'observations', ['encounter_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_observations_doctor_id'), 'observations', ['doctor_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_observations_category_id'), 'observations', ['category_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_observations_vital_signs_id'), 'observations', ['vital_signs_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_observations_category'), 'observations', ['category'], unique=False, schema='core')
    op.create_index(op.f('idx_core_observations_observation_code'), 'observations', ['observation_code'], unique=False, schema='core')
    op.create_index(op.f('idx_core_observations_observation_name'), 'observations', ['observation_name'], unique=False, schema='core')
    op.create_index(op.f('idx_core_observations_observed_at'), 'observations', ['observed_at'], unique=False, schema='core')
    op.create_index(op.f('idx_core_observations_status'), 'observations', ['status'], unique=False, schema='core')


def downgrade() -> None:
    # 4. Drop core.observations
    op.drop_index(op.f('idx_core_observations_status'), table_name='observations', schema='core')
    op.drop_index(op.f('idx_core_observations_observed_at'), table_name='observations', schema='core')
    op.drop_index(op.f('idx_core_observations_observation_name'), table_name='observations', schema='core')
    op.drop_index(op.f('idx_core_observations_observation_code'), table_name='observations', schema='core')
    op.drop_index(op.f('idx_core_observations_category'), table_name='observations', schema='core')
    op.drop_index(op.f('idx_core_observations_vital_signs_id'), table_name='observations', schema='core')
    op.drop_index(op.f('idx_core_observations_category_id'), table_name='observations', schema='core')
    op.drop_index(op.f('idx_core_observations_doctor_id'), table_name='observations', schema='core')
    op.drop_index(op.f('idx_core_observations_encounter_id'), table_name='observations', schema='core')
    op.drop_index(op.f('idx_core_observations_patient_id'), table_name='observations', schema='core')
    op.drop_table('observations', schema='core')

    # 3. Drop core.vital_signs
    op.drop_index(op.f('idx_core_vital_signs_recorded_at'), table_name='vital_signs', schema='core')
    op.drop_index(op.f('idx_core_vital_signs_recorded_by'), table_name='vital_signs', schema='core')
    op.drop_index(op.f('idx_core_vital_signs_encounter_id'), table_name='vital_signs', schema='core')
    op.drop_index(op.f('idx_core_vital_signs_patient_id'), table_name='vital_signs', schema='core')
    op.drop_table('vital_signs', schema='core')

    # 2. Drop core.observation_reference_ranges
    op.drop_index(op.f('idx_core_obs_ref_ranges_name'), table_name='observation_reference_ranges', schema='core')
    op.drop_index(op.f('idx_core_obs_ref_ranges_code'), table_name='observation_reference_ranges', schema='core')
    op.drop_table('observation_reference_ranges', schema='core')

    # 1. Drop core.observation_categories
    op.drop_index(op.f('idx_core_obs_categories_is_active'), table_name='observation_categories', schema='core')
    op.drop_index(op.f('idx_core_obs_categories_code'), table_name='observation_categories', schema='core')
    op.drop_table('observation_categories', schema='core')
