"""Sprint 7 - AI-Assisted Clinical Validation schema

Revision ID: 0027_ai_assisted_validation
Revises: 0026_structured_medical_extraction
Create Date: 2026-08-08 13:05:00.000000

"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0027_ai_assisted_validation"
down_revision = "0026_structured_medical_extraction"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Ensure ai schema exists
    op.execute("CREATE SCHEMA IF NOT EXISTS ai")

    # Create ai.clinical_validation_reports table
    op.create_table(
        "clinical_validation_reports",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("target_type", sa.String(length=50), nullable=False, server_default="RAW_TEXT"),
        sa.Column("target_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("overall_quality_score", sa.Float(), nullable=False, server_default="1.0"),
        sa.Column("confidence_score", sa.Float(), nullable=False, server_default="1.0"),
        sa.Column("validation_status", sa.String(length=50), nullable=False, server_default="PASSED"),
        sa.Column("review_required", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("total_issues_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("impossible_values_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("missing_values_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("invalid_dates_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("duplicate_fields_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("conflicting_values_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("summary_notes", sa.Text(), nullable=True),
        sa.Column("reviewed_by_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("security.users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_by", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("updated_by", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("is_deleted", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "overall_quality_score >= 0.0 AND overall_quality_score <= 1.0",
            name="ck_clinical_val_report_quality",
        ),
        sa.CheckConstraint(
            "confidence_score >= 0.0 AND confidence_score <= 1.0",
            name="ck_clinical_val_report_confidence",
        ),
        schema="ai",
    )

    op.create_index("ix_ai_val_rep_target_type", "clinical_validation_reports", ["target_type"], schema="ai")
    op.create_index("ix_ai_val_rep_target_id", "clinical_validation_reports", ["target_id"], schema="ai")
    op.create_index("ix_ai_val_rep_status", "clinical_validation_reports", ["validation_status"], schema="ai")
    op.create_index("ix_ai_val_rep_rev_req", "clinical_validation_reports", ["review_required"], schema="ai")

    # Create ai.clinical_validation_issues table
    op.create_table(
        "clinical_validation_issues",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("report_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("ai.clinical_validation_reports.id", ondelete="CASCADE"), nullable=False),
        sa.Column("anomaly_type", sa.String(length=50), nullable=False),
        sa.Column("severity", sa.String(length=20), nullable=False, server_default="MEDIUM"),
        sa.Column("field_name", sa.String(length=100), nullable=False),
        sa.Column("raw_value", sa.Text(), nullable=True),
        sa.Column("normalized_value", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("suggested_action", sa.Text(), nullable=True),
        sa.Column("is_flagged_for_review", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column("resolution_status", sa.String(length=50), nullable=False, server_default="UNRESOLVED"),
        sa.Column("created_by", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("updated_by", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("is_deleted", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        schema="ai",
    )

    op.create_index("ix_ai_val_issue_rep_id", "clinical_validation_issues", ["report_id"], schema="ai")
    op.create_index("ix_ai_val_issue_anomaly_type", "clinical_validation_issues", ["anomaly_type"], schema="ai")
    op.create_index("ix_ai_val_issue_severity", "clinical_validation_issues", ["severity"], schema="ai")
    op.create_index("ix_ai_val_issue_flagged", "clinical_validation_issues", ["is_flagged_for_review"], schema="ai")
    op.create_index("ix_ai_val_issue_res_status", "clinical_validation_issues", ["resolution_status"], schema="ai")


def downgrade() -> None:
    op.drop_index("ix_ai_val_issue_res_status", table_name="clinical_validation_issues", schema="ai")
    op.drop_index("ix_ai_val_issue_flagged", table_name="clinical_validation_issues", schema="ai")
    op.drop_index("ix_ai_val_issue_severity", table_name="clinical_validation_issues", schema="ai")
    op.drop_index("ix_ai_val_issue_anomaly_type", table_name="clinical_validation_issues", schema="ai")
    op.drop_index("ix_ai_val_issue_rep_id", table_name="clinical_validation_issues", schema="ai")
    op.drop_table("clinical_validation_issues", schema="ai")

    op.drop_index("ix_ai_val_rep_rev_req", table_name="clinical_validation_reports", schema="ai")
    op.drop_index("ix_ai_val_rep_status", table_name="clinical_validation_reports", schema="ai")
    op.drop_index("ix_ai_val_rep_target_id", table_name="clinical_validation_reports", schema="ai")
    op.drop_index("ix_ai_val_rep_target_type", table_name="clinical_validation_reports", schema="ai")
    op.drop_table("clinical_validation_reports", schema="ai")
