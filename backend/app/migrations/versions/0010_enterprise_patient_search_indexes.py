"""Sprint 4: Enterprise Patient Search performance indexes.

Revision ID: 0010_enterprise_patient_search_indexes
Revises: 0009_patient_support_information
Create Date: 2026-08-01 21:15:00.000000

"""

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = '0010_enterprise_patient_search_indexes'
down_revision = '0009_patient_support_information'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # 1. Create composite and single-column b-tree indexes on core.patients
    op.create_index(op.f('idx_core_patients_hosp_del'), 'patients', ['hospital_id', 'is_deleted'], unique=False, schema='core')
    op.create_index(op.f('idx_core_patients_first_last_name'), 'patients', ['first_name', 'last_name'], unique=False, schema='core')
    op.create_index(op.f('idx_core_patients_blood_group'), 'patients', ['blood_group'], unique=False, schema='core')
    op.create_index(op.f('idx_core_patients_gender'), 'patients', ['gender'], unique=False, schema='core')
    op.create_index(op.f('idx_core_patients_dob'), 'patients', ['date_of_birth'], unique=False, schema='core')
    op.create_index(op.f('idx_core_patients_national_id'), 'patients', ['national_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_patients_phone'), 'patients', ['phone'], unique=False, schema='core')
    op.create_index(op.f('idx_core_patients_email'), 'patients', ['email'], unique=False, schema='core')


def downgrade() -> None:
    op.drop_index(op.f('idx_core_patients_email'), table_name='patients', schema='core')
    op.drop_index(op.f('idx_core_patients_phone'), table_name='patients', schema='core')
    op.drop_index(op.f('idx_core_patients_national_id'), table_name='patients', schema='core')
    op.drop_index(op.f('idx_core_patients_dob'), table_name='patients', schema='core')
    op.drop_index(op.f('idx_core_patients_gender'), table_name='patients', schema='core')
    op.drop_index(op.f('idx_core_patients_blood_group'), table_name='patients', schema='core')
    op.drop_index(op.f('idx_core_patients_first_last_name'), table_name='patients', schema='core')
    op.drop_index(op.f('idx_core_patients_hosp_del'), table_name='patients', schema='core')
