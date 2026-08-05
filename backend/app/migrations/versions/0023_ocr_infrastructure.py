"""Sprint 7 - OCR Infrastructure schema

Revision ID: 0023_ocr_infrastructure
Revises: 0022_medical_imaging_metadata
Create Date: 2026-08-05 14:40:00.000000

"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0023_ocr_infrastructure"
down_revision = "0022_medical_imaging_metadata"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Ensure document schema exists
    op.execute("CREATE SCHEMA IF NOT EXISTS document")

    # Create document.ocr_processing_results table
    op.create_table(
        "ocr_processing_results",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("job_id", sa.String(length=100), nullable=False, unique=True),
        sa.Column("document_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("core.medical_documents.id", ondelete="SET NULL"), nullable=True),
        sa.Column("file_name", sa.String(length=255), nullable=False),
        sa.Column("file_type", sa.String(length=50), nullable=False),
        sa.Column("status", sa.String(length=30), nullable=False, server_default="pending"),
        sa.Column("engine_used", sa.String(length=50), nullable=False, server_default="mock"),
        sa.Column("total_pages", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("full_text", sa.Text(), nullable=True),
        sa.Column("average_confidence", sa.Float(), nullable=True),
        sa.Column("processing_time_seconds", sa.Float(), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("pages_data", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("is_deleted", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "status IN ('pending', 'processing', 'completed', 'failed', 'cancelled')",
            name="ck_ocr_processing_results_status",
        ),
        sa.CheckConstraint(
            "average_confidence IS NULL OR (average_confidence >= 0.0 AND average_confidence <= 1.0)",
            name="ck_ocr_processing_results_confidence",
        ),
        schema="document",
    )

    # Indexes
    op.create_index("ix_document_ocr_processing_results_job_id", "ocr_processing_results", ["job_id"], schema="document")
    op.create_index("ix_document_ocr_processing_results_document_id", "ocr_processing_results", ["document_id"], schema="document")
    op.create_index("ix_document_ocr_processing_results_file_type", "ocr_processing_results", ["file_type"], schema="document")
    op.create_index("ix_document_ocr_processing_results_status", "ocr_processing_results", ["status"], schema="document")
    op.create_index("ix_document_ocr_processing_results_engine_used", "ocr_processing_results", ["engine_used"], schema="document")


def downgrade() -> None:
    op.drop_index("ix_document_ocr_processing_results_engine_used", table_name="ocr_processing_results", schema="document")
    op.drop_index("ix_document_ocr_processing_results_status", table_name="ocr_processing_results", schema="document")
    op.drop_index("ix_document_ocr_processing_results_file_type", table_name="ocr_processing_results", schema="document")
    op.drop_index("ix_document_ocr_processing_results_document_id", table_name="ocr_processing_results", schema="document")
    op.drop_index("ix_document_ocr_processing_results_job_id", table_name="ocr_processing_results", schema="document")
    op.drop_table("ocr_processing_results", schema="document")
