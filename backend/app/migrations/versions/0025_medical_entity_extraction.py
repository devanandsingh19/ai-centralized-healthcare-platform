"""Sprint 7 - Medical Entity Extraction schema

Revision ID: 0025_medical_entity_extraction
Revises: 0024_document_classification
Create Date: 2026-08-08 12:45:00.000000

"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0025_medical_entity_extraction"
down_revision = "0024_document_classification"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Ensure ai schema exists
    op.execute("CREATE SCHEMA IF NOT EXISTS ai")

    # Create ai.medical_entity_extraction_jobs table
    op.create_table(
        "medical_entity_extraction_jobs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("document_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("core.medical_documents.id", ondelete="SET NULL"), nullable=True),
        sa.Column("patient_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("core.patients.id", ondelete="SET NULL"), nullable=True),
        sa.Column("raw_text", sa.Text(), nullable=False),
        sa.Column("extractor_type", sa.String(length=50), nullable=False, server_default="rule_based"),
        sa.Column("status", sa.String(length=50), nullable=False, server_default="PENDING_REVIEW"),
        sa.Column("overall_confidence", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("total_entities_found", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("reviewed_by_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("security.users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("review_notes", sa.Text(), nullable=True),
        sa.Column("created_by", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("updated_by", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("is_deleted", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "overall_confidence >= 0.0 AND overall_confidence <= 1.0",
            name="ck_entity_extraction_job_confidence",
        ),
        schema="ai",
    )

    op.create_index("ix_ai_entity_job_doc_id", "medical_entity_extraction_jobs", ["document_id"], schema="ai")
    op.create_index("ix_ai_entity_job_patient_id", "medical_entity_extraction_jobs", ["patient_id"], schema="ai")
    op.create_index("ix_ai_entity_job_extractor_type", "medical_entity_extraction_jobs", ["extractor_type"], schema="ai")
    op.create_index("ix_ai_entity_job_status", "medical_entity_extraction_jobs", ["status"], schema="ai")
    op.create_index("ix_ai_entity_job_reviewed_by", "medical_entity_extraction_jobs", ["reviewed_by_id"], schema="ai")

    # Create ai.extracted_entities table
    op.create_table(
        "extracted_entities",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("job_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("ai.medical_entity_extraction_jobs.id", ondelete="CASCADE"), nullable=False),
        sa.Column("entity_type", sa.String(length=50), nullable=False),
        sa.Column("raw_value", sa.Text(), nullable=False),
        sa.Column("normalized_value", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("confidence_score", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("validation_status", sa.String(length=50), nullable=False, server_default="NEEDS_REVIEW"),
        sa.Column("validation_messages", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("review_status", sa.String(length=50), nullable=False, server_default="PENDING"),
        sa.Column("user_corrected_value", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("start_char", sa.Integer(), nullable=True),
        sa.Column("end_char", sa.Integer(), nullable=True),
        sa.Column("created_by", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("updated_by", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("is_deleted", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "confidence_score >= 0.0 AND confidence_score <= 1.0",
            name="ck_extracted_entity_confidence",
        ),
        schema="ai",
    )

    op.create_index("ix_ai_extracted_entity_job_id", "extracted_entities", ["job_id"], schema="ai")
    op.create_index("ix_ai_extracted_entity_type", "extracted_entities", ["entity_type"], schema="ai")
    op.create_index("ix_ai_extracted_entity_val_status", "extracted_entities", ["validation_status"], schema="ai")
    op.create_index("ix_ai_extracted_entity_rev_status", "extracted_entities", ["review_status"], schema="ai")


def downgrade() -> None:
    op.drop_index("ix_ai_extracted_entity_rev_status", table_name="extracted_entities", schema="ai")
    op.drop_index("ix_ai_extracted_entity_val_status", table_name="extracted_entities", schema="ai")
    op.drop_index("ix_ai_extracted_entity_type", table_name="extracted_entities", schema="ai")
    op.drop_index("ix_ai_extracted_entity_job_id", table_name="extracted_entities", schema="ai")
    op.drop_table("extracted_entities", schema="ai")

    op.drop_index("ix_ai_entity_job_reviewed_by", table_name="medical_entity_extraction_jobs", schema="ai")
    op.drop_index("ix_ai_entity_job_status", table_name="medical_entity_extraction_jobs", schema="ai")
    op.drop_index("ix_ai_entity_job_extractor_type", table_name="medical_entity_extraction_jobs", schema="ai")
    op.drop_index("ix_ai_entity_job_patient_id", table_name="medical_entity_extraction_jobs", schema="ai")
    op.drop_index("ix_ai_entity_job_doc_id", table_name="medical_entity_extraction_jobs", schema="ai")
    op.drop_table("medical_entity_extraction_jobs", schema="ai")
