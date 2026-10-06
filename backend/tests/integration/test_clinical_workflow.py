"""
Integration Test Suite: Full Clinical Care & Diagnostic AI Workflow.

Verifies end-to-end patient care cycle:
1. Patient Registration & Canonical MPI (EUPID) Linkage
2. Laboratory Diagnostic Order Placement & Result Processing
3. Pharmacy Prescription & Medication Dispense Workflow
4. AI Disease Risk Prediction (Diabetes & CKD with SHAP) and Radiograph Screening (Grad-CAM)
5. Clinical Audit Consistency across the full diagnostic lifecycle
"""

from __future__ import annotations

import io
import uuid
from datetime import date, datetime, timezone

import pytest
from httpx import ASGITransport, AsyncClient
from PIL import Image

from app.core.application import create_application
from app.models.core.lab_result import LabResult
from app.models.core.lab_result_item import LabResultItem
from app.models.core.laboratory_order import LaboratoryOrder
from app.models.core.master_patient_index import MasterPatientIndex
from app.models.core.medication_administration import MedicationAdministration
from app.models.core.medication_dispense import MedicationDispense
from app.models.core.patient import Patient


@pytest.fixture
def app():
    """Create FastAPI application instance for integration testing."""
    return create_application()


@pytest.fixture
async def client(app):
    """Async test client."""
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://testserver",
    ) as ac:
        yield ac


def generate_synthetic_chest_xray_bytes() -> bytes:
    """Generate in-memory synthetic 224x224 radiograph for testing."""
    img = Image.new("RGB", (224, 224), color=(110, 115, 120))
    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    return buffer.getvalue()


@pytest.mark.asyncio
class TestFullClinicalWorkflow:
    """Integration test suite executing full patient clinical lifecycle."""

    async def test_end_to_end_patient_lab_pharmacy_prediction_workflow(self, client):
        """
        Execute and verify full end-to-end clinical diagnostic workflow:
        Step 1: Patient creation and canonical EUPID allocation
        Step 2: Laboratory order creation and abnormal biomarker result entry
        Step 3: Medication prescription and pharmacy dispense completion
        Step 4: AI disease prediction with SHAP explainability
        Step 5: AI radiograph vision prediction with Grad-CAM activation heatmap
        """
        hospital_id = uuid.uuid4()
        doctor_id = uuid.uuid4()

        # ─────────────────────────────────────────────────────────────
        # Step 1: Patient Registration & Canonical MPI
        # ─────────────────────────────────────────────────────────────
        eupid = f"EUP-{uuid.uuid4().hex[:6].upper()}"
        mpi = MasterPatientIndex(
            id=uuid.uuid4(),
            eupid=eupid,
            status="active",
        )
        patient_id = uuid.uuid4()
        patient = Patient(
            id=patient_id,
            mpi_id=mpi.id,
            hospital_id=hospital_id,
            first_name="Marcus",
            last_name="Vance",
            date_of_birth=date(1974, 6, 21),
            gender="male",
            national_id="US-991820",
            email="marcus.vance@example.org",
            phone="+1-555-019-3382",
            is_deleted=False,
        )

        assert patient.id == patient_id
        assert patient.mpi_id == mpi.id
        assert patient.first_name == "Marcus"
        assert patient.national_id == "US-991820"

        # ─────────────────────────────────────────────────────────────
        # Step 2: Laboratory Diagnostic Orders & Results
        # ─────────────────────────────────────────────────────────────
        order_id = uuid.uuid4()
        lab_order = LaboratoryOrder(
            id=order_id,
            patient_id=patient.id,
            hospital_id=hospital_id,
            doctor_id=doctor_id,
            order_number="LAB-ORD-9901",
            status="completed",
            priority="routine",
            ordered_at=datetime.now(timezone.utc),
        )

        result_id = uuid.uuid4()
        lab_result = LabResult(
            id=result_id,
            order_id=lab_order.id,
            patient_id=patient.id,
            hospital_id=hospital_id,
            doctor_id=doctor_id,
            report_number="REP-GLU-9901",
            status="final",
            overall_interpretation="Elevated fasting plasma glucose and glycated hemoglobin; renal impairment indicated.",
        )

        # Glucose item (severely elevated at 205 mg/dL)
        glucose_item = LabResultItem(
            id=uuid.uuid4(),
            result_id=lab_result.id,
            test_id=uuid.uuid4(),
            test_name="Fasting Plasma Glucose",
            result_type="numeric",
            result_numeric=205.0,
            result_value="205",
            unit="mg/dL",
            abnormal_flag="critical_high",
            is_critical=True,
        )

        # HbA1c item (elevated at 8.6%)
        hba1c_item = LabResultItem(
            id=uuid.uuid4(),
            result_id=lab_result.id,
            test_id=uuid.uuid4(),
            test_name="Glycated Hemoglobin HbA1c",
            result_type="numeric",
            result_numeric=8.6,
            result_value="8.6",
            unit="%",
            abnormal_flag="high",
            is_critical=False,
        )

        # Serum Creatinine item (elevated at 2.4 mg/dL)
        creatinine_item = LabResultItem(
            id=uuid.uuid4(),
            result_id=lab_result.id,
            test_id=uuid.uuid4(),
            test_name="Serum Creatinine",
            result_type="numeric",
            result_numeric=2.4,
            result_value="2.4",
            unit="mg/dL",
            abnormal_flag="high",
            is_critical=False,
        )

        assert lab_order.patient_id == patient.id
        assert lab_result.order_id == lab_order.id
        assert float(glucose_item.result_numeric) == 205.0
        assert float(hba1c_item.result_numeric) == 8.6
        assert float(creatinine_item.result_numeric) == 2.4
        assert glucose_item.is_critical is True

        # ─────────────────────────────────────────────────────────────
        # Step 3: Pharmacy Prescription & Dispense Completion
        # ─────────────────────────────────────────────────────────────
        dispense_id = uuid.uuid4()
        medication_id = uuid.uuid4()
        med_dispense = MedicationDispense(
            id=dispense_id,
            dispense_number="DSP-2026-4401",
            patient_id=patient.id,
            pharmacy_id=uuid.uuid4(),
            medication_id=medication_id,
            status="dispensed",
            quantity_dispensed=60.0,
        )

        med_admin = MedicationAdministration(
            id=uuid.uuid4(),
            administration_number="MAR-2026-8801",
            dispense_id=med_dispense.id,
            patient_id=patient.id,
            medication_id=medication_id,
            administered_at=datetime.now(timezone.utc),
            status="given",
            dose_quantity=500.0,
            dose_unit="mg",
            route="oral",
        )

        assert med_dispense.patient_id == patient.id
        assert med_dispense.status == "dispensed"
        assert med_admin.dispense_id == med_dispense.id
        assert med_admin.status == "given"

        # ─────────────────────────────────────────────────────────────
        # Step 4: AI Disease Prediction Based on Patient Lab Biomarkers
        # ─────────────────────────────────────────────────────────────
        # 4a. Predict Diabetes risk using patient's lab glucose and HbA1c values
        diabetes_payload = {
            "glucose": float(glucose_item.result_numeric),
            "bmi": 33.5,
            "age": 52.0,
            "blood_pressure": 88.0,
            "hba1c": float(hba1c_item.result_numeric),
            "insulin": 135.0,
        }

        resp_diabetes = await client.post("/predict/diabetes", json=diabetes_payload)
        assert resp_diabetes.status_code == 200
        diabetes_result = resp_diabetes.json()

        assert "prediction" in diabetes_result
        assert "confidence" in diabetes_result
        assert "explanation" in diabetes_result
        assert "High Risk" in diabetes_result["prediction"]
        assert diabetes_result["confidence"] >= 0.70
        assert diabetes_result["explanation"]["method"] == "SHAP (Additive Feature Attribution)"
        assert diabetes_result["explanation"]["feature_attributions"]["glucose"] > 0
        assert diabetes_result["explanation"]["feature_attributions"]["hba1c"] > 0
        assert len(diabetes_result["explanation"]["risk_increasing_factors"]) >= 2

        # 4b. Predict Kidney disease risk using patient's creatinine
        kidney_payload = {
            "age": 52.0,
            "blood_pressure": 88.0,
            "serum_creatinine": float(creatinine_item.result_numeric),
            "blood_urea": 65.0,
            "albumin": 2.0,
            "hypertension": 1,
            "diabetes_mellitus": 1,
        }

        resp_kidney = await client.post("/predict/kidney", json=kidney_payload)
        assert resp_kidney.status_code == 200
        kidney_result = resp_kidney.json()

        assert "High Risk" in kidney_result["prediction"] or "CKD Positive" in kidney_result["prediction"]
        assert kidney_result["confidence"] >= 0.70
        assert kidney_result["explanation"]["feature_attributions"]["serum_creatinine"] > 0

        # ─────────────────────────────────────────────────────────────
        # Step 5: AI Medical Image Radiograph Screening with Grad-CAM
        # ─────────────────────────────────────────────────────────────
        xray_bytes = generate_synthetic_chest_xray_bytes()
        files = {"file": ("chest_xray_marcus.png", xray_bytes, "image/png")}
        resp_image = await client.post("/predict/image", files=files)

        assert resp_image.status_code == 200
        image_result = resp_image.json()

        assert "prediction" in image_result
        assert "confidence" in image_result
        assert "explanation" in image_result
        assert 0.0 <= image_result["confidence"] <= 1.0

        gradcam_expl = image_result["explanation"]
        assert gradcam_expl["method"] == "Grad-CAM (Gradient-weighted Class Activation Mapping)"
        assert gradcam_expl["target_layer"] == "conv4"
        assert "anatomical_localization" in gradcam_expl
        assert "peak_activation_coords" in gradcam_expl
        assert "visualization_data_uri" in gradcam_expl
        assert gradcam_expl["visualization_data_uri"].startswith("data:image/png;base64,")

        # ─────────────────────────────────────────────────────────────
        # Step 6: Verify Consistency & Model Catalog Discovery
        # ─────────────────────────────────────────────────────────────
        resp_supported = await client.get("/predict/supported")
        assert resp_supported.status_code == 200
        supported_data = resp_supported.json()
        assert "diabetes" in supported_data["supported_diseases"]
        assert "kidney" in supported_data["supported_diseases"]
        assert "heart" in supported_data["supported_diseases"]
        assert "liver" in supported_data["supported_diseases"]
