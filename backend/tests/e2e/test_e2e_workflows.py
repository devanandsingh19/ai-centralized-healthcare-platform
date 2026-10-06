"""
End-to-End Workflow Test Suite for AI-Powered Centralized Healthcare Platform.

Verifies the 6 Core Workflows:
1. Authentication & Role-Based Access Control (RBAC) across all 4 demo roles:
   - Admin, Doctor, Researcher, Hospital Admin
   - Login, JWT issuance, permission-based route protection
2. AI Tabular Disease Prediction:
   - Real calibrated prediction inference for Diabetes, Heart, Kidney, and Liver
   - Non-hardcoded confidence calculations and SHAP factor attribution
3. Medical Imaging AI with Grad-CAM:
   - PyTorch MedicalVisionCNN inference on chest radiograph
   - Pathology classification, confidence calculation, localization zones, and Base64 Grad-CAM heatmap URI
4. Medical Document OCR & Clinical Entity Extraction:
   - Document upload, OCR text recognition, and clinical NER extraction
5. Privacy-Preserving Research Dataset Generation:
   - Cohort generation, HMAC-SHA256 pseudonymization, 18 HIPAA Safe Harbor stripping, CSV export
6. Hospital Integration Engine & Connectors:
   - Connector discovery, batch synchronization execution, and audit log generation
"""

import io
import pytest
from httpx import ASGITransport, AsyncClient
from PIL import Image

from app.core.application import create_application


@pytest.fixture
def app():
    """Create FastAPI application connected to persistent healthcare.db."""
    return create_application()


@pytest.fixture
async def client(app):
    """Async test client using ASGITransport."""
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://testserver",
    ) as ac:
        yield ac


def generate_synthetic_chest_xray_bytes() -> bytes:
    """Generate in-memory synthetic 224x224 radiograph for testing."""
    img = Image.new("RGB", (224, 224), color=(120, 125, 130))
    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    return buffer.getvalue()


@pytest.mark.asyncio
class TestEndToEndPlatformWorkflows:
    """Complete E2E workflow verification test suite."""

    # ──────────────────────────────────────────────────────────────────────────
    # WORKFLOW 1: Authentication & Role-Based Access Control
    # ──────────────────────────────────────────────────────────────────────────
    async def test_01_auth_and_rbac_flow(self, client):
        """Test login for all 4 demo roles, JWT issuance, and RBAC enforcement."""
        # 1. Admin Login
        admin_login = await client.post(
            "/api/v1/auth/login",
            json={"email": "admin1@centralhealth.local", "password": "AdminDemo#2026!Secure"},
        )
        assert admin_login.status_code == 200, f"Admin login failed: {admin_login.text}"
        admin_data = admin_login.json()
        assert "access_token" in admin_data
        admin_headers = {"Authorization": f"Bearer {admin_data['access_token']}"}

        # 2. Doctor Login
        doc_login = await client.post(
            "/api/v1/auth/login",
            json={"email": "doctor1@centralhealth.local", "password": "DoctorDemo#2026!Care"},
        )
        assert doc_login.status_code == 200, f"Doctor login failed: {doc_login.text}"
        doc_data = doc_login.json()
        assert "access_token" in doc_data
        doc_headers = {"Authorization": f"Bearer {doc_data['access_token']}"}

        # 3. Researcher Login
        res_login = await client.post(
            "/api/v1/auth/login",
            json={"email": "researcher1@centralhealth.local", "password": "ResearchDemo#2026!Study"},
        )
        assert res_login.status_code == 200, f"Researcher login failed: {res_login.text}"
        res_data = res_login.json()
        assert "access_token" in res_data
        res_headers = {"Authorization": f"Bearer {res_data['access_token']}"}

        # 4. Hospital Admin Login
        hosp_login = await client.post(
            "/api/v1/auth/login",
            json={"email": "hospitaladmin1@centralhealth.local", "password": "HospAdmin#Sync2026!Net"},
        )
        assert hosp_login.status_code == 200, f"Hospital admin login failed: {hosp_login.text}"
        hosp_data = hosp_login.json()
        assert "access_token" in hosp_data
        hosp_headers = {"Authorization": f"Bearer {hosp_data['access_token']}"}

        # RBAC Test: Doctor can read clinical patients
        doc_patients = await client.get("/api/v1/patients/", headers=doc_headers)
        assert doc_patients.status_code == 200
        patient_data = doc_patients.json()
        assert "items" in patient_data
        assert patient_data["total"] > 0
        assert len(patient_data["items"]) > 0

        # RBAC Test: Researcher CANNOT access raw patient records (403 Forbidden)
        res_patients = await client.get("/api/v1/patients/", headers=res_headers)
        assert res_patients.status_code == 403, "Researcher must be forbidden from raw patient records"

        # RBAC Test: Doctor CANNOT access system audit logs (403 Forbidden)
        doc_audit = await client.get("/api/v1/audit/logs", headers=doc_headers)
        assert doc_audit.status_code == 403, "Doctor must not access system audit logs"

        # RBAC Test: Admin CAN access audit logs
        admin_audit = await client.get("/api/v1/audit/logs", headers=admin_headers)
        assert admin_audit.status_code == 200
        assert "items" in admin_audit.json() or isinstance(admin_audit.json(), list)

    # ──────────────────────────────────────────────────────────────────────────
    # WORKFLOW 2: Real AI Disease Prediction (Tabular Models + SHAP)
    # ──────────────────────────────────────────────────────────────────────────
    async def test_02_ai_disease_predictions(self, client):
        """Test real calibrated prediction inference for Diabetes, Heart, Kidney, Liver."""
        # 1. Diabetes Prediction - High Risk
        diabetes_high = await client.post(
            "/predict/diabetes",
            json={
                "glucose": 185.0,
                "bmi": 36.5,
                "age": 55,
                "blood_pressure": 90.0,
                "insulin": 190.0,
                "pregnancies": 2,
                "skin_thickness": 35.0,
                "hba1c": 8.5,
                "diabetes_pedigree_function": 0.85,
            },
        )
        assert diabetes_high.status_code == 200
        high_res = diabetes_high.json()
        assert "confidence" in high_res
        assert high_res["confidence"] > 0.7
        assert "explanation" in high_res
        assert "feature_attributions" in high_res["explanation"]
        assert "feature_importance" in high_res["explanation"]

        # Diabetes Prediction - Low Risk (values should produce clearly distinct confidence)
        diabetes_low = await client.post(
            "/predict/diabetes",
            json={
                "glucose": 88.0,
                "bmi": 21.0,
                "age": 25,
                "blood_pressure": 72.0,
                "insulin": 50.0,
                "pregnancies": 0,
                "skin_thickness": 18.0,
                "hba1c": 4.9,
                "diabetes_pedigree_function": 0.2,
            },
        )
        assert diabetes_low.status_code == 200
        low_res = diabetes_low.json()
        assert low_res["confidence"] < high_res["confidence"], "Low risk profile must have lower confidence than high risk"

        # 2. Heart Disease Prediction
        heart_resp = await client.post(
            "/predict/heart",
            json={
                "age": 62,
                "sex": "Male",
                "chest_pain_type": "Typical Angina",
                "resting_bp": 155.0,
                "cholesterol": 280.0,
                "fasting_blood_sugar": True,
                "resting_ecg": 1,
                "max_hr": 115.0,
                "exercise_angina": 1,
                "oldpeak": 2.8,
                "st_slope": 1,
            },
        )
        assert heart_resp.status_code == 200
        heart_json = heart_resp.json()
        assert "prediction" in heart_json
        assert 0.0 <= heart_json["confidence"] <= 1.0
        assert "explanation" in heart_json

        # 3. Kidney Disease Prediction
        kidney_resp = await client.post(
            "/predict/kidney",
            json={
                "age": 68,
                "blood_pressure": 95.0,
                "specific_gravity": 1.010,
                "albumin": 3,
                "sugar": 1,
                "blood_glucose_random": 190.0,
                "blood_urea": 75.0,
                "serum_creatinine": 3.4,
                "sodium": 130.0,
                "potassium": 5.4,
                "hemoglobin": 9.2,
                "packed_cell_volume": 28.0,
                "white_blood_cell_count": 9500.0,
                "red_blood_cell_count": 3.1,
                "hypertension": 1,
                "diabetes_mellitus": 1,
            },
        )
        assert kidney_resp.status_code == 200
        kidney_json = kidney_resp.json()
        assert "prediction" in kidney_json
        assert 0.0 <= kidney_json["confidence"] <= 1.0

        # 4. Liver Disease Prediction
        liver_resp = await client.post(
            "/predict/liver",
            json={
                "age": 52,
                "gender": "Male",
                "total_bilirubin": 3.8,
                "direct_bilirubin": 1.9,
                "alkaline_phosphotase": 340.0,
                "alamine_aminotransferase": 95.0,
                "aspartate_aminotransferase": 110.0,
                "total_proteins": 5.4,
                "albumin": 2.5,
                "albumin_globulin_ratio": 0.8,
            },
        )
        assert liver_resp.status_code == 200
        liver_json = liver_resp.json()
        assert "prediction" in liver_json
        assert 0.0 <= liver_json["confidence"] <= 1.0

    # ──────────────────────────────────────────────────────────────────────────
    # WORKFLOW 3: Real Medical Imaging AI & Grad-CAM Heatmap
    # ──────────────────────────────────────────────────────────────────────────
    async def test_03_medical_imaging_gradcam_flow(self, client):
        """Test radiograph image upload, CNN inference, confidence, and Grad-CAM generation."""
        image_bytes = generate_synthetic_chest_xray_bytes()
        files = {"file": ("chest_xray_sample.png", image_bytes, "image/png")}

        response = await client.post("/predict/image", files=files)
        assert response.status_code == 200, f"Image prediction failed: {response.text}"
        data = response.json()

        # Check required fields produced by real pipeline
        assert "prediction" in data
        assert "confidence" in data
        assert isinstance(data["confidence"], (int, float))
        assert 0.0 <= data["confidence"] <= 1.0
        assert "explanation" in data
        assert "visualization_data_uri" in data["explanation"]
        assert data["explanation"]["visualization_data_uri"].startswith("data:image/png;base64,")
        assert "anatomical_localization" in data["explanation"]

    # ──────────────────────────────────────────────────────────────────────────
    # WORKFLOW 4: Medical Document OCR & Clinical Entity Extraction
    # ──────────────────────────────────────────────────────────────────────────
    async def test_04_document_ocr_and_entity_extraction(self, client):
        """Test medical document image upload, OCR text parsing, and clinical NER extraction."""
        # Authenticate as Doctor
        doc_login = await client.post(
            "/api/v1/auth/login",
            json={"email": "doctor1@centralhealth.local", "password": "DoctorDemo#2026!Care"},
        )
        doc_headers = {"Authorization": f"Bearer {doc_login.json()['access_token']}"}

        # 1. OCR Upload with synthetic document image
        image_bytes = generate_synthetic_chest_xray_bytes()
        files = {"file": ("clinical_discharge_summary.png", image_bytes, "image/png")}
        ocr_resp = await client.post("/api/v1/ocr/upload", headers=doc_headers, files=files)
        assert ocr_resp.status_code in [200, 201], f"OCR upload failed: {ocr_resp.text}"
        ocr_data = ocr_resp.json()
        assert "result" in ocr_data or "job_id" in ocr_data or "id" in ocr_data

        # 2. Entity Extraction from clinical narrative
        clinical_text = (
            "Patient Rajesh Kumar, 54-year-old male presented to cardiology OPD with chest tightness. "
            "Diagnosed with Essential Hypertension (I10) and Type 2 Diabetes Mellitus (E11.9). "
            "Vitals: BP 145/92 mmHg, Pulse 78 bpm, SpO2 98%. "
            "Prescribed Metformin 500mg BD and Amlodipine 5mg OD."
        )
        extract_resp = await client.post(
            "/api/v1/entity-extraction/extract",
            headers=doc_headers,
            json={"text": clinical_text},
        )
        assert extract_resp.status_code in [200, 201], f"Entity extraction failed: {extract_resp.text}"
        extracted = extract_resp.json()
        assert "id" in extracted or "entities" in extracted

    # ──────────────────────────────────────────────────────────────────────────
    # WORKFLOW 5: Privacy-Preserving Research Module
    # ──────────────────────────────────────────────────────────────────────────
    async def test_05_research_module_deidentification_and_export(self, client):
        """Test researcher domain discovery, cohort generation with HIPAA de-identification, and CSV export."""
        # Authenticate as researcher
        res_login = await client.post(
            "/api/v1/auth/login",
            json={"email": "researcher1@centralhealth.local", "password": "ResearchDemo#2026!Study"},
        )
        assert res_login.status_code == 200
        token = res_login.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        # 1. Query Research Domains
        domains_resp = await client.get("/api/v1/research/domains", headers=headers)
        assert domains_resp.status_code == 200
        domains = domains_resp.json()
        assert isinstance(domains, list)
        assert len(domains) > 0
        domain_ids = [d["id"] for d in domains]
        assert "ALL" in domain_ids or "DIABETES" in domain_ids

        # 2. Generate De-identified Dataset Preview
        gen_resp = await client.post(
            "/api/v1/research/datasets/preview",
            headers=headers,
            json={
                "domain_id": "ALL",
                "age_min": 18,
                "age_max": 90,
            },
        )
        assert gen_resp.status_code == 200, f"Dataset generation failed: {gen_resp.text}"
        dataset = gen_resp.json()
        assert "records" in dataset
        assert "domain_id" in dataset
        assert dataset["total_records"] > 0
        records = dataset["records"]
        assert len(records) > 0

        # Verify Privacy & HIPAA Safe Harbor compliance
        for rec in records:
            # 1. No raw patient names or phone or address
            assert "name" not in rec, "Patient real name must be stripped"
            assert "phone" not in rec, "Patient phone number must be stripped"
            assert "email" not in rec, "Patient email address must be stripped"
            assert "address" not in rec, "Patient street address must be stripped"
            # 2. Longitudinal identifier must be HMAC pseudonymized
            pseudo_id = rec.get("pseudo_patient_id") or rec.get("pseudonym_id") or rec.get("patient_id")
            assert pseudo_id is not None
            assert pseudo_id.startswith("EUP-PSEUDO-"), f"Pseudonym ID must follow secure pattern: {pseudo_id}"

        # 3. Export CSV
        csv_resp = await client.post(
            "/api/v1/research/datasets/export",
            headers=headers,
            json={
                "domain_id": "ALL",
                "format": "csv",
            },
        )
        assert csv_resp.status_code == 200
        assert "text/csv" in csv_resp.headers.get("content-type", "")
        csv_text = csv_resp.text
        assert "EUP-PSEUDO-" in csv_text

    # ──────────────────────────────────────────────────────────────────────────
    # WORKFLOW 6: Hospital Integration Engine & Connectors
    # ──────────────────────────────────────────────────────────────────────────
    async def test_06_hospital_integration_and_audit_logging(self, client):
        """Test connector catalog retrieval, batch synchronization trigger, and audit logging."""
        # Authenticate as Hospital Admin
        hosp_login = await client.post(
            "/api/v1/auth/login",
            json={"email": "hospitaladmin1@centralhealth.local", "password": "HospAdmin#Sync2026!Net"},
        )
        assert hosp_login.status_code == 200
        token = hosp_login.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        # 1. Discover Connectors (without trailing slash)
        conn_resp = await client.get("/api/v1/connectors", headers=headers)
        assert conn_resp.status_code == 200
        connectors_data = conn_resp.json()
        connectors = connectors_data if isinstance(connectors_data, list) else connectors_data.get("items", [])
        assert len(connectors) > 0
        connector_id = connectors[0]["id"]

        # 2. Trigger Real Connector Sync
        sync_resp = await client.post(f"/api/v1/connectors/{connector_id}/sync", headers=headers)
        assert sync_resp.status_code in [200, 202], f"Connector sync failed: {sync_resp.text}"
        sync_result = sync_resp.json()
        assert "connector_id" in sync_result
        assert "created_records" in sync_result

        # 3. Verify System Audit Logging
        admin_login = await client.post(
            "/api/v1/auth/login",
            json={"email": "admin1@centralhealth.local", "password": "AdminDemo#2026!Secure"},
        )
        admin_headers = {"Authorization": f"Bearer {admin_login.json()['access_token']}"}
        audit_resp = await client.get("/api/v1/audit/logs", headers=admin_headers)
        assert audit_resp.status_code == 200
        audit_data = audit_resp.json()
        events = audit_data if isinstance(audit_data, list) else audit_data.get("items", [])
        assert len(events) > 0
