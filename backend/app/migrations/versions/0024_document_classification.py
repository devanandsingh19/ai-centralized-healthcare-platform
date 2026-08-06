"""Sprint 7 - Medical Document Classification schema

Revision ID: 0024_document_classification
Revises: 0023_ocr_infrastructure
Create Date: 2026-08-05 14:48:00.000000

"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0024_document_classification"
down_revision = "0023_ocr_infrastructure"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Ensure document schema exists
    op.execute("CREATE SCHEMA IF NOT EXISTS document")

    # Create document.document_classification_history table
    op.create_table(
        "document_classification_history",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("document_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("core.medical_documents.id", ondelete="SET NULL"), nullable=True),
        sa.Column("job_id", sa.String(length=100), nullable=True),
        sa.Column("classified_category", sa.String(length=50), nullable=False),
        sa.Column("confidence_score", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("classifier_used", sa.String(length=50), nullable=False, server_default="rule_based"),
        sa.Column("extracted_metadata", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("rule_matches", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("is_deleted", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "confidence_score >= 0.0 AND confidence_score <= 1.0",
            name="ck_doc_class_history_confidence",
        ),
        schema="document",
    )

    # Indexes
    op.create_index("ix_document_doc_class_hist_doc_id", "document_classification_history", ["document_id"], schema="document")
    op.create_index("ix_document_doc_class_hist_job_id", "document_classification_history", ["job_id"], schema="document")
    op.create_index("ix_document_doc_class_hist_category", "document_classification_history", ["classified_category"], schema="document")
    op.create_index("ix_document_doc_class_hist_classifier", "document_classification_history", ["classifier_used"], schema="document")


def downgrade() -> None:
    op.drop_index("ix_document_doc_class_hist_classifier", table_name="document_classification_history", schema="document")
    op.drop_index("ix_document_doc_class_hist_category", table_name="document_classification_history", schema="document")
    op.drop_index("ix_document_doc_class_hist_job_id", table_name="document_classification_history", schema="document")
    op.drop_index("ix_document_doc_class_hist_doc_id", table_name="document_classification_history", schema="document")
    op.drop_table("document_classification_history", schema="document")
