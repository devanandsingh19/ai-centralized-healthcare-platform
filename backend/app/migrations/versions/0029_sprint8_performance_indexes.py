"""Sprint 8 - Backend Database Query Performance Indexes

Revision ID: 0029_sprint8_performance_indexes
Revises: 0028_document_processing_pipeline
Create Date: 2026-10-06 10:00:00.000000

"""

from alembic import op
import sqlalchemy as sa

revision = "0029_sprint8_performance_indexes"
down_revision = "0028_document_processing_pipeline"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # ── 1. Core Patient Composite & Search Indexes ──────────────────────
    op.create_index(
        "ix_patients_hospital_deleted",
        "patients",
        ["hospital_id", "is_deleted"],
        schema="core",
        if_not_exists=True,
    )
    op.create_index(
        "ix_patients_hospital_name",
        "patients",
        ["hospital_id", "last_name", "first_name"],
        schema="core",
        if_not_exists=True,
    )
    op.create_index(
        "ix_patients_dob_gender",
        "patients",
        ["date_of_birth", "gender"],
        schema="core",
        if_not_exists=True,
    )

    # ── 2. Core Encounter Performance Indexes ───────────────────────────
    op.create_index(
        "ix_encounters_patient_admission",
        "encounters",
        ["patient_id", "admission_date"],
        schema="core",
        if_not_exists=True,
    )
    op.create_index(
        "ix_encounters_hospital_status",
        "encounters",
        ["hospital_id", "status"],
        schema="core",
        if_not_exists=True,
    )

    # ── 3. Clinical Data Indexes ─────────────────────────────────────────
    op.create_index(
        "ix_observations_patient_observed",
        "observations",
        ["patient_id", "observed_at"],
        schema="core",
        if_not_exists=True,
    )
    op.create_index(
        "ix_lab_results_patient_result",
        "lab_results",
        ["patient_id", "result_date"],
        schema="core",
        if_not_exists=True,
    )
    op.create_index(
        "ix_prescriptions_patient_prescribed",
        "prescriptions",
        ["patient_id", "prescribed_date"],
        schema="core",
        if_not_exists=True,
    )

    # ── 4. AI Document Processing Pipeline Indexes ───────────────────────
    op.create_index(
        "ix_pipeline_jobs_patient_status",
        "document_processing_pipeline_jobs",
        ["patient_id", "status"],
        schema="ai",
        if_not_exists=True,
    )
    op.create_index(
        "ix_pipeline_jobs_document_status",
        "document_processing_pipeline_jobs",
        ["document_id", "status"],
        schema="ai",
        if_not_exists=True,
    )


def downgrade() -> None:
    op.drop_index("ix_pipeline_jobs_document_status", table_name="document_processing_pipeline_jobs", schema="ai", if_exists=True)
    op.drop_index("ix_pipeline_jobs_patient_status", table_name="document_processing_pipeline_jobs", schema="ai", if_exists=True)
    op.drop_index("ix_prescriptions_patient_prescribed", table_name="prescriptions", schema="core", if_exists=True)
    op.drop_index("ix_lab_results_patient_result", table_name="lab_results", schema="core", if_exists=True)
    op.drop_index("ix_observations_patient_observed", table_name="observations", schema="core", if_exists=True)
    op.drop_index("ix_encounters_hospital_status", table_name="encounters", schema="core", if_exists=True)
    op.drop_index("ix_encounters_patient_admission", table_name="encounters", schema="core", if_exists=True)
    op.drop_index("ix_patients_dob_gender", table_name="patients", schema="core", if_exists=True)
    op.drop_index("ix_patients_hospital_name", table_name="patients", schema="core", if_exists=True)
    op.drop_index("ix_patients_hospital_deleted", table_name="patients", schema="core", if_exists=True)
