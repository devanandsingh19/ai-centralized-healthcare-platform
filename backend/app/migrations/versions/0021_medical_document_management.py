"""Sprint 6: Medical Document Management database schema.

Revision ID: 0021_medical_document_management
Revises: 0020_pharmacy_module
Create Date: 2026-08-05 19:30:00.000000

"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '0021_medical_document_management'
down_revision = '0020_pharmacy_module'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # 1. Create core.document_categories
    op.create_table(
        'document_categories',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('name', sa.String(length=100), nullable=False, comment='Category display name'),
        sa.Column('code', sa.String(length=50), nullable=False, comment='Unique category code'),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('updated_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_document_categories')),
        sa.UniqueConstraint('code', name=op.f('uq_document_categories_code')),
        schema='core',
    )
    op.create_index(op.f('idx_core_doc_cats_code'), 'document_categories', ['code'], unique=True, schema='core')
    op.create_index(op.f('idx_core_doc_cats_name'), 'document_categories', ['name'], unique=False, schema='core')
    op.create_index(op.f('idx_core_doc_cats_active'), 'document_categories', ['is_active'], unique=False, schema='core')

    # 2. Create core.medical_documents
    op.create_table(
        'medical_documents',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('document_number', sa.String(length=50), nullable=False, comment='Unique document identifier'),
        sa.Column('title', sa.String(length=255), nullable=False, comment='Document title'),
        sa.Column('patient_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('encounter_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('category_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('hospital_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('author_id', postgresql.UUID(as_uuid=True), nullable=True, comment='Author Practitioner User ID'),
        sa.Column('file_type', sa.String(length=30), nullable=False, comment='Format: pdf, image, word, scanned_report, dicom, other'),
        sa.Column('mime_type', sa.String(length=100), nullable=False, comment='MIME type'),
        sa.Column('file_size_bytes', sa.BigInteger(), nullable=False, server_default='0', comment='File size in bytes'),
        sa.Column('file_path', sa.String(length=500), nullable=False, comment='Storage URI or path reference'),
        sa.Column('file_hash', sa.String(length=128), nullable=True, comment='File integrity hash'),
        sa.Column('current_version', sa.Integer(), nullable=False, server_default='1'),
        sa.Column('status', sa.String(length=30), nullable=False, server_default='active', comment='Status: draft, active, archived, superseded, deleted'),
        sa.Column('confidentiality_level', sa.String(length=30), nullable=False, server_default='normal', comment='Access level: normal, restricted, very_restricted'),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('updated_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("file_type IN ('pdf', 'image', 'word', 'scanned_report', 'dicom', 'other')", name=op.f('ck_medical_docs_file_type')),
        sa.CheckConstraint("status IN ('draft', 'active', 'archived', 'superseded', 'deleted')", name=op.f('ck_medical_docs_status')),
        sa.CheckConstraint("confidentiality_level IN ('normal', 'restricted', 'very_restricted')", name=op.f('ck_medical_docs_confidentiality')),
        sa.CheckConstraint('file_size_bytes >= 0', name=op.f('ck_medical_docs_file_size')),
        sa.ForeignKeyConstraint(['patient_id'], ['core.patients.id'], name=op.f('fk_medical_documents_patient_id_patients'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['encounter_id'], ['core.encounters.id'], name=op.f('fk_medical_documents_encounter_id_encounters'), ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['category_id'], ['core.document_categories.id'], name=op.f('fk_medical_documents_category_id_document_categories'), ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['hospital_id'], ['integration.hospitals.id'], name=op.f('fk_medical_documents_hospital_id_hospitals'), ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['author_id'], ['security.users.id'], name=op.f('fk_medical_documents_author_id_users'), ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_medical_documents')),
        sa.UniqueConstraint('document_number', name=op.f('uq_medical_documents_document_number')),
        schema='core',
    )
    op.create_index(op.f('idx_core_med_docs_num'), 'medical_documents', ['document_number'], unique=True, schema='core')
    op.create_index(op.f('idx_core_med_docs_title'), 'medical_documents', ['title'], unique=False, schema='core')
    op.create_index(op.f('idx_core_med_docs_patient_id'), 'medical_documents', ['patient_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_med_docs_encounter_id'), 'medical_documents', ['encounter_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_med_docs_category_id'), 'medical_documents', ['category_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_med_docs_hosp_id'), 'medical_documents', ['hospital_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_med_docs_author_id'), 'medical_documents', ['author_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_med_docs_type'), 'medical_documents', ['file_type'], unique=False, schema='core')
    op.create_index(op.f('idx_core_med_docs_status'), 'medical_documents', ['status'], unique=False, schema='core')
    op.create_index(op.f('idx_core_med_docs_confidentiality'), 'medical_documents', ['confidentiality_level'], unique=False, schema='core')

    # 3. Create core.document_versions
    op.create_table(
        'document_versions',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('document_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('version_number', sa.Integer(), nullable=False, comment='Sequential version number'),
        sa.Column('file_path', sa.String(length=500), nullable=False),
        sa.Column('file_size_bytes', sa.BigInteger(), nullable=False, server_default='0'),
        sa.Column('mime_type', sa.String(length=100), nullable=False),
        sa.Column('file_hash', sa.String(length=128), nullable=True),
        sa.Column('change_summary', sa.Text(), nullable=True),
        sa.Column('created_by_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('updated_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint('version_number >= 1', name=op.f('ck_doc_versions_version_number')),
        sa.CheckConstraint('file_size_bytes >= 0', name=op.f('ck_doc_versions_file_size')),
        sa.ForeignKeyConstraint(['document_id'], ['core.medical_documents.id'], name=op.f('fk_document_versions_document_id_medical_documents'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['created_by_id'], ['security.users.id'], name=op.f('fk_document_versions_created_by_id_users'), ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_document_versions')),
        schema='core',
    )
    op.create_index(op.f('idx_core_doc_vers_doc_id'), 'document_versions', ['document_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_doc_vers_num'), 'document_versions', ['version_number'], unique=False, schema='core')
    op.create_index(op.f('idx_core_doc_vers_created_by'), 'document_versions', ['created_by_id'], unique=False, schema='core')

    # 4. Create core.document_tags
    op.create_table(
        'document_tags',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('document_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('tag_name', sa.String(length=100), nullable=False, comment='Tag key/name'),
        sa.Column('tag_value', sa.String(length=100), nullable=True, comment='Tag value'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('updated_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['document_id'], ['core.medical_documents.id'], name=op.f('fk_document_tags_document_id_medical_documents'), ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_document_tags')),
        schema='core',
    )
    op.create_index(op.f('idx_core_doc_tags_doc_id'), 'document_tags', ['document_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_doc_tags_name'), 'document_tags', ['tag_name'], unique=False, schema='core')
    op.create_index(op.f('idx_core_doc_tags_val'), 'document_tags', ['tag_value'], unique=False, schema='core')

    # 5. Create core.document_access_logs
    op.create_table(
        'document_access_logs',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('document_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('access_type', sa.String(length=30), nullable=False, comment='Action: view, download, print, update, share, delete'),
        sa.Column('accessed_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('ip_address', sa.String(length=50), nullable=True),
        sa.Column('user_agent', sa.String(length=255), nullable=True),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('updated_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("access_type IN ('view', 'download', 'print', 'update', 'share', 'delete')", name=op.f('ck_doc_access_type')),
        sa.ForeignKeyConstraint(['document_id'], ['core.medical_documents.id'], name=op.f('fk_document_access_logs_document_id_medical_documents'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['user_id'], ['security.users.id'], name=op.f('fk_document_access_logs_user_id_users'), ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_document_access_logs')),
        schema='core',
    )
    op.create_index(op.f('idx_core_doc_access_doc_id'), 'document_access_logs', ['document_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_doc_access_user_id'), 'document_access_logs', ['user_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_doc_access_type'), 'document_access_logs', ['access_type'], unique=False, schema='core')
    op.create_index(op.f('idx_core_doc_access_time'), 'document_access_logs', ['accessed_at'], unique=False, schema='core')

    # 6. Create core.document_shares
    op.create_table(
        'document_shares',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('document_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('shared_by_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('shared_with_user_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('shared_with_email', sa.String(length=255), nullable=True),
        sa.Column('permission_level', sa.String(length=30), nullable=False, server_default='view', comment='Permission: view, download, edit, admin'),
        sa.Column('shared_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('access_passcode', sa.String(length=100), nullable=True),
        sa.Column('is_revoked', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('revoked_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('revoked_by_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('updated_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("permission_level IN ('view', 'download', 'edit', 'admin')", name=op.f('ck_doc_shares_permission_level')),
        sa.ForeignKeyConstraint(['document_id'], ['core.medical_documents.id'], name=op.f('fk_document_shares_document_id_medical_documents'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['shared_by_id'], ['security.users.id'], name=op.f('fk_document_shares_shared_by_id_users'), ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['shared_with_user_id'], ['security.users.id'], name=op.f('fk_document_shares_shared_with_user_id_users'), ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['revoked_by_id'], ['security.users.id'], name=op.f('fk_document_shares_revoked_by_id_users'), ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_document_shares')),
        schema='core',
    )
    op.create_index(op.f('idx_core_doc_shares_doc_id'), 'document_shares', ['document_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_doc_shares_by'), 'document_shares', ['shared_by_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_doc_shares_with_user'), 'document_shares', ['shared_with_user_id'], unique=False, schema='core')
    op.create_index(op.f('idx_core_doc_shares_with_email'), 'document_shares', ['shared_with_email'], unique=False, schema='core')
    op.create_index(op.f('idx_core_doc_shares_perm'), 'document_shares', ['permission_level'], unique=False, schema='core')
    op.create_index(op.f('idx_core_doc_shares_time'), 'document_shares', ['shared_at'], unique=False, schema='core')
    op.create_index(op.f('idx_core_doc_shares_exp'), 'document_shares', ['expires_at'], unique=False, schema='core')
    op.create_index(op.f('idx_core_doc_shares_revoked'), 'document_shares', ['is_revoked'], unique=False, schema='core')


def downgrade() -> None:
    op.drop_table('document_shares', schema='core')
    op.drop_table('document_access_logs', schema='core')
    op.drop_table('document_tags', schema='core')
    op.drop_table('document_versions', schema='core')
    op.drop_table('medical_documents', schema='core')
    op.drop_table('document_categories', schema='core')
