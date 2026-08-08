"""Sprint 7 - Complete Document Processing Pipeline schema

Revision ID: 0028_document_processing_pipeline
Revises: 0027_ai_assisted_validation
Create Date: 2026-08-08 13:10:00.000000

"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0028_document_processing_pipeline"
down_revision = "0027_ai_assisted_validation"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Ensure ai schema exists
    op.execute("CREATE SCHEMA IF NOT EXISTS ai")

    # Create ai.document_processing_pipeline_jobs table
    op.create_table(
        "document_processing_pipeline_jobs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("document_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("core.medical_documents.id", ondelete="SET NULL"), nullable=True),
        sa.Column("patient_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("core.patients.id", ondelete="SET NULL"), nullable=True),
        sa.Column("status", sa.String(length=50), nullable=False, server_default="QUEUED"),
        sa.Column("current_stage", sa.String(length=50), nullable=False, server_default="UPLOAD"),
        sa.Column("progress_percent", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("total_stages_count", sa.Integer(), nullable=False, server_default="8"),
        sa.Column("completed_stages_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("overall_confidence_score", sa.Float(), nullable=True),
        sa.Column("quality_score", sa.Float(), nullable=True),
        sa.Column("review_required", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column("retry_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("max_retries", sa.Integer(), nullable=False, server_default="3"),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("error_details", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("metadata_json", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("ocr_job_id", sa.String(length=100), nullable=True),
        sa.Column("entity_job_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("validation_report_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("structured_job_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("reviewed_by_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("security.users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_by", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("updated_by", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("is_deleted", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "progress_percent >= 0.0 AND progress_percent <= 100.0",
            name="ck_pipeline_job_progress",
        ),
        schema="ai",
    )

    op.create_index("ix_ai_pip_job_doc_id", "document_processing_pipeline_jobs", ["document_id"], schema="ai")
    op.create_index("ix_ai_pip_job_pat_id", "document_processing_pipeline_jobs", ["patient_id"], schema="ai")
    op.create_index("ix_ai_pip_job_status", "document_processing_pipeline_jobs", ["status"], schema="ai")
    op.create_index("ix_ai_pip_job_stage", "document_processing_pipeline_jobs", ["current_stage"], schema="ai")
    op.create_index("ix_ai_pip_job_rev_req", "document_processing_pipeline_jobs", ["review_required"], schema="ai")

    # Create ai.pipeline_stage_executions table
    op.create_table(
        "pipeline_stage_executions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("pipeline_job_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("ai.document_processing_pipeline_jobs.id", ondelete="CASCADE"), nullable=False),
        sa.Column("stage_name", sa.String(length=50), nullable=False),
        sa.Column("stage_status", sa.String(length=50), nullable=False, server_default="NOT_STARTED"),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("execution_duration_ms", sa.Integer(), nullable=True),
        sa.Column("retry_attempt", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("stage_output", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("created_by", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("updated_by", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("is_deleted", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        schema="ai",
    )

    op.create_index("ix_ai_pip_stage_job_id", "pipeline_stage_executions", ["pipeline_job_id"], schema="ai")
    op.create_index("ix_ai_pip_stage_name", "pipeline_stage_executions", ["stage_name"], schema="ai")
    op.create_index("ix_ai_pip_stage_status", "pipeline_stage_executions", ["stage_status"], schema="ai")


def downgrade() -> None:
    op.drop_index("ix_ai_pip_stage_status", table_name="pipeline_stage_executions", schema="ai")
    op.drop_index("ix_ai_pip_stage_name", table_name="pipeline_stage_executions", schema="ai")
    op.drop_index("ix_ai_pip_stage_job_id", table_name="pipeline_stage_executions", schema="ai")
    op.drop_table("pipeline_stage_executions", schema="ai")

    op.drop_index("ix_ai_pip_job_rev_req", table_name="document_processing_pipeline_jobs", schema="ai")
    op.drop_index("ix_ai_pip_job_stage", table_name="document_processing_pipeline_jobs", schema="ai")
    op.drop_index("ix_ai_pip_job_status", table_name="document_processing_pipeline_jobs", schema="ai")
    op.drop_index("ix_ai_pip_job_pat_id", table_name="document_processing_pipeline_jobs", schema="ai")
    op.drop_index("ix_ai_pip_job_doc_id", table_name="document_processing_pipeline_jobs", schema="ai")
    op.drop_table("document_processing_pipeline_jobs", schema="ai")
