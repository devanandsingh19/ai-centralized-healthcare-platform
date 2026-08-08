"""Sprint 7 - Structured Medical Data Extraction schema

Revision ID: 0026_structured_medical_extraction
Revises: 0025_medical_entity_extraction
Create Date: 2026-08-08 13:00:00.000000

"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0026_structured_medical_extraction"
down_revision = "0025_medical_entity_extraction"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Ensure ai schema exists
    op.execute("CREATE SCHEMA IF NOT EXISTS ai")

    # Create ai.structured_medical_extractions table
    op.create_table(
        "structured_medical_extractions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("document_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("core.medical_documents.id", ondelete="SET NULL"), nullable=True),
        sa.Column("patient_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("core.patients.id", ondelete="SET NULL"), nullable=True),
        sa.Column("ocr_job_id", sa.String(length=100), nullable=True),
        sa.Column("raw_text", sa.Text(), nullable=False),
        sa.Column("overall_confidence", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("status", sa.String(length=50), nullable=False, server_default="PENDING_REVIEW"),
        sa.Column("total_records_mapped", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("missing_fields_summary", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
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
            name="ck_structured_extraction_job_confidence",
        ),
        schema="ai",
    )

    op.create_index("ix_ai_struct_job_doc_id", "structured_medical_extractions", ["document_id"], schema="ai")
    op.create_index("ix_ai_struct_job_patient_id", "structured_medical_extractions", ["patient_id"], schema="ai")
    op.create_index("ix_ai_struct_job_ocr_id", "structured_medical_extractions", ["ocr_job_id"], schema="ai")
    op.create_index("ix_ai_struct_job_status", "structured_medical_extractions", ["status"], schema="ai")
    op.create_index("ix_ai_struct_job_reviewed_by", "structured_medical_extractions", ["reviewed_by_id"], schema="ai")

    # Create ai.structured_extraction_records table
    op.create_table(
        "structured_extraction_records",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("job_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("ai.structured_medical_extractions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("target_entity_type", sa.String(length=50), nullable=False),
        sa.Column("mapped_data", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("confidence_score", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("validation_status", sa.String(length=50), nullable=False, server_default="NEEDS_REVIEW"),
        sa.Column("validation_messages", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("missing_fields", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("review_status", sa.String(length=50), nullable=False, server_default="PENDING"),
        sa.Column("user_override_data", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("created_by", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("updated_by", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("is_deleted", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "confidence_score >= 0.0 AND confidence_score <= 1.0",
            name="ck_structured_record_confidence",
        ),
        schema="ai",
    )

    op.create_index("ix_ai_struct_rec_job_id", "structured_extraction_records", ["job_id"], schema="ai")
    op.create_index("ix_ai_struct_rec_target_type", "structured_extraction_records", ["target_entity_type"], schema="ai")
    op.create_index("ix_ai_struct_rec_val_status", "structured_extraction_records", ["validation_status"], schema="ai")
    op.create_index("ix_ai_struct_rec_rev_status", "structured_extraction_records", ["review_status"], schema="ai")


def downgrade() -> None:
    op.drop_index("ix_ai_struct_rec_rev_status", table_name="structured_extraction_records", schema="ai")
    op.drop_index("ix_ai_struct_rec_val_status", table_name="structured_extraction_records", schema="ai")
    op.drop_index("ix_ai_struct_rec_target_type", table_name="structured_extraction_records", schema="ai")
    op.drop_index("ix_ai_struct_rec_job_id", table_name="structured_extraction_records", schema="ai")
    op.drop_table("structured_extraction_records", schema="ai")

    op.drop_index("ix_ai_struct_job_reviewed_by", table_name="structured_medical_extractions", schema="ai")
    op.drop_index("ix_ai_struct_job_status", table_name="structured_medical_extractions", schema="ai")
    op.drop_index("ix_ai_struct_job_ocr_id", table_name="structured_medical_extractions", schema="ai")
    op.drop_index("ix_ai_struct_job_patient_id", table_name="structured_medical_extractions", schema="ai")
    op.drop_index("ix_ai_struct_job_doc_id", table_name="structured_medical_extractions", schema="ai")
    op.drop_table("structured_medical_extractions", schema="ai")
