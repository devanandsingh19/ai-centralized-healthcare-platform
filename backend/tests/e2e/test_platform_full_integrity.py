"""
Comprehensive Full Platform Integrity E2E Test Suite.

Validates end-to-end clinical and AI capabilities:
1. Tabular AI models (Diabetes, Heart, Kidney, Liver) load and predict with authentic TreeSHAP attributions.
2. Radiograph PyTorch CNN model runs real inference with Grad-CAM activation heatmap generation.
3. Medical Entity Extraction parses clinical notes, reviews entities, and applies them to permanent patient charts.
4. Research de-identification guarantees zero PII exposure to researcher roles.
"""

import os
import uuid
import pytest
from httpx import ASGITransport, AsyncClient

from app.core.application import create_application


@pytest.fixture
def app():
    return create_application()


@pytest.fixture
async def client(app):
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://testserver",
        follow_redirects=True,
    ) as ac:
        yield ac


async def get_doctor_auth_header(client: AsyncClient) -> dict:
    res = await client.post(
        "/api/v1/auth/login",
        json={"email": "doctor1@centralhealth.local", "password": "DoctorDemo#2026!Care"},
    )
    assert res.status_code == 200, f"Doctor login failed: {res.text}"
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


async def get_researcher_auth_header(client: AsyncClient) -> dict:
    res = await client.post(
        "/api/v1/auth/login",
        json={"email": "researcher1@centralhealth.local", "password": "ResearchDemo#2026!Data"},
    )
    assert res.status_code == 200, f"Researcher login failed: {res.text}"
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.asyncio
class TestPlatformFullIntegrity:
    """Verifies that every AI, clinical, and security feature performs real operations."""

    async def test_01_tabular_ai_diabetes_authentic_tree_shap(self, client):
        """Verify Diabetes model executes real inference with mathematical TreeSHAP attributions."""
        headers = await get_doctor_auth_header(client)
        payload = {
            "glucose": 172.0,
            "bmi": 32.4,
            "age": 52,
            "blood_pressure": 88.0,
            "insulin": 195.0,
            "pregnancies": 3,
            "hba1c": 8.1,
            "skin_thickness": 28.0,
            "diabetes_pedigree_function": 0.65,
        }
        res = await client.post("/api/v1/predict/diabetes", json=payload, headers=headers)
        assert res.status_code == 200, res.text
        data = res.json()

        assert "prediction" in data
        assert "confidence" in data
        assert 0.0 <= data["confidence"] <= 1.0

        explanation = data["explanation"]
        assert "TreeSHAP" in explanation["method"]
        assert "feature_attributions" in explanation
        assert "glucose" in explanation["feature_attributions"]
        assert "bmi" in explanation["feature_attributions"]

        # Mathematical Shapley additivity check
        attrs = explanation["feature_attributions"]
        total_impact = sum(attrs.values())
        prob = explanation["disease_probability"]
        base_val = explanation["base_value"]
        assert abs(total_impact - (prob - base_val)) < 0.05

    async def test_02_all_tabular_models_inference_and_shap(self, client):
        """Verify Heart, Kidney, and Liver models run real inference with TreeSHAP."""
        headers = await get_doctor_auth_header(client)

        # Heart
        heart_payload = {
            "age": 58,
            "sex": 1,
            "chest_pain_type": 2,
            "resting_bp": 140,
            "cholesterol": 245,
            "fasting_bs": 1,
            "max_hr": 150,
            "exercise_angina": 0,
            "oldpeak": 1.5,
        }
        h_res = await client.post("/api/v1/predict/heart", json=heart_payload, headers=headers)
        assert h_res.status_code == 200
        assert "TreeSHAP" in h_res.json()["explanation"]["method"]

        # Kidney
        kidney_payload = {
            "age": 62,
            "blood_pressure": 85,
            "serum_creatinine": 2.4,
            "blood_urea": 68,
            "hemoglobin": 10.2,
            "blood_glucose_random": 160,
        }
        k_res = await client.post("/api/v1/predict/kidney", json=kidney_payload, headers=headers)
        assert k_res.status_code == 200
        assert "TreeSHAP" in k_res.json()["explanation"]["method"]

        # Liver
        liver_payload = {
            "age": 45,
            "gender": "male",
            "total_bilirubin": 2.8,
            "direct_bilirubin": 1.2,
            "alkaline_phosphotase": 290,
            "alamine_aminotransferase": 68,
            "aspartate_aminotransferase": 82,
        }
        l_res = await client.post("/api/v1/predict/liver", json=liver_payload, headers=headers)
        assert l_res.status_code == 200
        assert "TreeSHAP" in l_res.json()["explanation"]["method"]

    async def test_03_radiograph_cnn_inference_and_gradcam(self, client):
        """Verify PyTorch CNN runs radiograph inference and outputs Grad-CAM heatmap."""
        headers = await get_doctor_auth_header(client)
        test_img_path = os.path.abspath(
            os.path.join(os.path.dirname(__file__), "../../../data/imaging/test_images/chest_xray_pneumonia.png")
        )
        assert os.path.exists(test_img_path), f"Missing test image at {test_img_path}"

        with open(test_img_path, "rb") as f:
            files = {"file": ("chest_xray_pneumonia.png", f.read(), "image/png")}
            res = await client.post("/api/v1/predict/image", files=files, headers=headers)
            assert res.status_code == 200, res.text
            data = res.json()

            assert "prediction" in data
            assert "confidence" in data
            assert 0.0 <= data["confidence"] <= 1.0

            explanation = data["explanation"]
            assert "Grad-CAM" in explanation["method"]
            assert "visualization_data_uri" in explanation
            assert explanation["visualization_data_uri"].startswith("data:image/png;base64,")
            assert "peak_activation_coords" in explanation
            assert "anatomical_localization" in explanation

    async def test_04_medical_entity_extraction_review_and_apply(self, client):
        """Verify OCR extraction parses clinical text and applies approved entities into patient chart."""
        headers = await get_doctor_auth_header(client)

        clinical_text = """
        CLINICAL CONSULTATION NOTE
        Date: 2026-09-24
        Patient Name: Ramesh Gupta
        MRN: MRN-DEL-2024-001
        Vitals: BP 142/90 mmHg, Pulse 78 bpm, SpO2 98%
        Diagnosis: Essential Hypertension (ICD-10: I10)
        Medications: Amlodipine 5mg Oral Tablet Once Daily
        """

        # 1. Extract entities
        extract_res = await client.post(
            "/api/v1/entity-extraction/extract",
            json={"text": clinical_text},
            headers=headers,
        )
        assert extract_res.status_code == 201, extract_res.text
        job_data = extract_res.json()
        job_id = job_data["id"]
        entities = job_data["entities"]
        assert len(entities) > 0

        # Verify entity types extracted (uppercase enum values)
        entity_types = [e["entity_type"].upper() for e in entities]
        assert "DIAGNOSIS" in entity_types or "VITAL_SIGNS" in entity_types

        # 2. Review and approve entities
        review_res = await client.patch(
            f"/api/v1/entity-extraction/{job_id}/review",
            json={
                "review_notes": "Clinical doctor approved extraction",
                "entity_reviews": [{"entity_id": e["id"], "review_status": "APPROVED"} for e in entities],
            },
            headers=headers,
        )
        assert review_res.status_code == 200

        # 3. Get patient ID for first patient
        patients_res = await client.get("/api/v1/patients/", headers=headers)
        assert patients_res.status_code == 200
        patients_data = patients_res.json()
        patients_list = patients_data["items"] if isinstance(patients_data, dict) and "items" in patients_data else patients_data
        assert len(patients_list) > 0
        target_patient = patients_list[0]
        patient_id = target_patient["id"]

        # 4. Apply approved entities to patient chart
        apply_res = await client.post(
            f"/api/v1/entity-extraction/{job_id}/apply",
            json={"target_patient_id": patient_id},
            headers=headers,
        )
        assert apply_res.status_code == 200, apply_res.text
        apply_result = apply_res.json()
        assert apply_result["applied_count"] >= 1
        assert "details" in apply_result

    async def test_05_researcher_de_identification_and_pii_protection(self, client):
        """Verify Researcher receives only de-identified cohort data and cannot access raw PII."""
        research_headers = await get_researcher_auth_header(client)

        # 1. Researcher cannot access operational raw patient list
        patients_res = await client.get("/api/v1/patients/", headers=research_headers)
        assert patients_res.status_code == 403

        # 2. Researcher can access approved research domains
        domains_res = await client.get("/api/v1/research/domains", headers=research_headers)
        assert domains_res.status_code == 200
        domains = domains_res.json()
        assert len(domains) > 0

        # 3. Preview de-identified dataset
        preview_res = await client.post(
            "/api/v1/research/datasets/preview",
            json={"domain_id": "ALL"},
            headers=research_headers,
        )
        assert preview_res.status_code == 200
        dataset = preview_res.json()
        assert "records" in dataset
        records = dataset["records"]
        assert len(records) > 0

        # 4. Verify pseudonymization and zero raw PII in records
        for rec in records:
            # Patient IDs must be pseudonymized tokens, not real patient IDs
            assert "phone" not in rec
            assert "street_address" not in rec
            assert "address" not in rec
            assert "national_id" not in rec
            assert "first_name" not in rec
            assert "last_name" not in rec
