"""
Unit and Integration Tests for AI Disease & Medical Image Predictions.

Verifies:
1. Tabular Disease Models:
   - Diabetes (high risk, low risk, SHAP explainability)
   - Heart Disease (high risk, low risk, SHAP explainability)
   - Liver Disease (high risk, low risk, SHAP explainability)
   - Kidney Disease / CKD (high risk, low risk, SHAP explainability)
2. Standardized Output Format:
   - Root keys: "prediction", "confidence", "explanation"
3. Input Validation:
   - Missing fields, out-of-range boundaries (HTTP 422)
   - Unsupported disease identifiers (HTTP 400)
4. Image-Based Prediction & Grad-CAM:
   - Radiograph upload handling
   - Activation map generation, coordinates, lung field localization, Base64 PNG overlay
   - Corrupted/empty image rejection (HTTP 400)
5. Execution Performance:
   - Lightweight execution with no heavy training or external downloads
"""

from __future__ import annotations

import io
import time
import uuid
from unittest.mock import AsyncMock, MagicMock

import pytest
from httpx import ASGITransport, AsyncClient
from PIL import Image

from app.core.application import create_application
from app.database import get_db
from app.security import get_current_active_user, get_current_user
from app.services.prediction.service import get_disease_prediction_service


@pytest.fixture
def app():
    """Create fresh FastAPI test app instance with authenticated clinician session."""
    application = create_application()

    mock_user = MagicMock()
    mock_user.id = uuid.uuid4()
    mock_user.email = "physician@hospital.org"
    mock_user.is_active = True
    mock_user.roles = ["doctor"]
    mock_user.role_names = ["doctor"]

    mock_session = AsyncMock()
    mock_session.add = MagicMock()
    mock_session.commit = AsyncMock()
    mock_session.flush = AsyncMock()
    mock_session.refresh = AsyncMock()

    application.dependency_overrides[get_current_active_user] = lambda: mock_user
    application.dependency_overrides[get_current_user] = lambda: mock_user
    application.dependency_overrides[get_db] = lambda: mock_session

    return application


@pytest.fixture
async def client(app):
    """Async test client."""
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://testserver",
    ) as ac:
        yield ac


def create_test_image_bytes(width: int = 224, height: int = 224, color: str = "gray") -> bytes:
    """Generate in-memory synthetic image bytes for testing."""
    if color == "gray":
        img = Image.new("L", (width, height), color=128)
    else:
        img = Image.new("RGB", (width, height), color=(100, 150, 200))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


# ── 1. Tabular Model Service Tests ──────────────────────────────────────────────


def test_diabetes_predictor_high_risk():
    """Verify DiabetesPredictor flags severe hyperglycemia and high BMI with SHAP explainability."""
    service = get_disease_prediction_service()
    payload = {
        "glucose": 215.0,
        "bmi": 36.5,
        "age": 58.0,
        "blood_pressure": 92.0,
        "hba1c": 8.4,
    }
    result = service.predict_disease("diabetes", payload)

    assert "High Risk" in result.prediction or "Positive" in result.prediction
    assert 0.50 <= result.confidence <= 1.0
    assert "TreeSHAP" in result.explanation["method"]
    assert "glucose" in result.explanation["feature_attributions"]
    assert result.explanation["feature_attributions"]["glucose"] > 0
    assert len(result.explanation["risk_increasing_factors"]) > 0
    assert "summary" in result.explanation


def test_diabetes_predictor_low_risk():
    """Verify DiabetesPredictor classifies healthy biomarkers as low risk."""
    service = get_disease_prediction_service()
    payload = {
        "glucose": 82.0,
        "bmi": 21.0,
        "age": 26.0,
        "blood_pressure": 72.0,
        "hba1c": 4.9,
    }
    result = service.predict_disease("diabetes", payload)

    assert "Low Risk" in result.prediction
    assert 0.50 <= result.confidence <= 1.0
    assert result.explanation["feature_attributions"]["glucose"] < 0
    assert len(result.explanation["protective_factors"]) > 0


def test_heart_disease_predictor_high_risk():
    """Verify HeartDiseasePredictor flags severe angina and ischemic depression."""
    service = get_disease_prediction_service()
    payload = {
        "age": 65.0,
        "sex": 1,
        "chest_pain_type": 0,
        "resting_bp": 170.0,
        "cholesterol": 320.0,
        "max_hr": 110.0,
        "exercise_angina": 1,
        "oldpeak": 4.0,
        "st_slope": 2,
    }
    result = service.predict_disease("heart", payload)

    assert "High Risk" in result.prediction
    assert 0.60 <= result.confidence <= 1.0
    assert result.explanation["method"] == "TreeSHAP (Additive Feature Attribution)"
    assert result.explanation["feature_attributions"]["exercise_angina"] > 0
    assert result.explanation["feature_attributions"]["oldpeak"] > 0


def test_heart_disease_predictor_low_risk():
    """Verify HeartDiseasePredictor classifies healthy cardiovascular indicators."""
    service = get_disease_prediction_service()
    payload = {
        "age": 25.0,
        "sex": 0,
        "chest_pain_type": 2,
        "resting_bp": 105.0,
        "cholesterol": 150.0,
        "max_hr": 180.0,
        "exercise_angina": 0,
        "oldpeak": 0.0,
        "st_slope": 0,
    }
    result = service.predict_disease("heart", payload)

    assert "Low Risk" in result.prediction
    assert 0.60 <= result.confidence <= 1.0


def test_liver_disease_predictor_high_risk():
    """Verify LiverDiseasePredictor detects elevated transaminases and bilirubin."""
    service = get_disease_prediction_service()
    payload = {
        "age": 52.0,
        "gender": "Male",
        "total_bilirubin": 7.8,
        "direct_bilirubin": 3.6,
        "alkaline_phosphotase": 420.0,
        "alamine_aminotransferase": 240.0,
        "aspartate_aminotransferase": 280.0,
        "albumin": 2.2,
        "albumin_and_globulin_ratio": 0.65,
    }
    result = service.predict_disease("liver", payload)

    assert "High Risk" in result.prediction
    assert 0.60 <= result.confidence <= 1.0
    assert result.explanation["feature_attributions"]["alamine_aminotransferase"] > 0
    assert result.explanation["feature_attributions"]["total_bilirubin"] > 0


def test_liver_disease_predictor_low_risk():
    """Verify LiverDiseasePredictor classifies normal liver function tests."""
    service = get_disease_prediction_service()
    payload = {
        "age": 22.0,
        "gender": "Female",
        "total_bilirubin": 0.4,
        "direct_bilirubin": 0.1,
        "alkaline_phosphotase": 55.0,
        "alamine_aminotransferase": 14.0,
        "aspartate_aminotransferase": 16.0,
        "total_proteins": 7.2,
        "albumin": 4.8,
        "albumin_and_globulin_ratio": 1.6,
    }
    result = service.predict_disease("liver", payload)

    assert "Low Risk" in result.prediction
    assert 0.50 <= result.confidence <= 1.0


def test_kidney_disease_predictor_high_risk():
    """Verify KidneyDiseasePredictor detects severe proteinuria and azotemia."""
    service = get_disease_prediction_service()
    payload = {
        "age": 62.0,
        "blood_pressure": 150.0,
        "specific_gravity": 1.008,
        "albumin": 4.0,
        "sugar": 2.0,
        "serum_creatinine": 4.8,
        "blood_urea": 115.0,
        "hemoglobin": 8.2,
        "hypertension": 1,
        "diabetes_mellitus": 1,
    }
    result = service.predict_disease("kidney", payload)

    assert "High Risk" in result.prediction or "CKD Positive" in result.prediction
    assert 0.70 <= result.confidence <= 1.0
    assert result.explanation["feature_attributions"]["serum_creatinine"] > 0
    assert result.explanation["feature_attributions"]["albumin"] > 0


def test_kidney_disease_predictor_low_risk():
    """Verify KidneyDiseasePredictor classifies normal renal biomarkers."""
    service = get_disease_prediction_service()
    payload = {
        "age": 32.0,
        "blood_pressure": 75.0,
        "specific_gravity": 1.022,
        "albumin": 0.0,
        "sugar": 0.0,
        "serum_creatinine": 0.85,
        "blood_urea": 28.0,
        "hemoglobin": 14.8,
        "hypertension": 0,
        "diabetes_mellitus": 0,
    }
    result = service.predict_disease("kidney", payload)

    assert "Low Risk" in result.prediction
    assert 0.60 <= result.confidence <= 1.0


# ── 2. Standardized REST API Endpoints Tests ────────────────────────────────────


@pytest.mark.asyncio
async def test_predict_disease_standardized_output_format(client):
    """Verify POST /predict/{disease} returns exact standardized schema contract."""
    payload = {
        "glucose": 190.0,
        "bmi": 32.0,
        "age": 48.0,
        "blood_pressure": 85.0,
    }
    response = await client.post("/predict/diabetes", json=payload)
    assert response.status_code == 200
    data = response.json()

    # Exact required top-level keys
    assert "prediction" in data
    assert "confidence" in data
    assert "explanation" in data
    assert isinstance(data["prediction"], str)
    assert isinstance(data["confidence"], (int, float))
    assert 0.0 <= data["confidence"] <= 1.0
    assert isinstance(data["explanation"], dict)


@pytest.mark.asyncio
async def test_predict_disease_aliases(client):
    """Verify endpoint resolves aliases like heart-disease, ckd, and hepatic."""
    # Test ckd alias
    ckd_payload = {
        "age": 45.0,
        "blood_pressure": 80.0,
        "serum_creatinine": 1.1,
    }
    resp_ckd = await client.post("/predict/ckd", json=ckd_payload)
    assert resp_ckd.status_code == 200

    # Test heart-disease alias
    heart_payload = {
        "age": 50.0,
        "sex": 1,
        "chest_pain_type": 1,
        "resting_bp": 120.0,
        "cholesterol": 200.0,
        "max_hr": 150.0,
    }
    resp_heart = await client.post("/predict/heart-disease", json=heart_payload)
    assert resp_heart.status_code == 200


@pytest.mark.asyncio
async def test_predict_disease_unsupported_error(client):
    """Verify POST /predict/{unknown} returns 400 Bad Request with supported list."""
    response = await client.post("/predict/malaria", json={"fever": True})
    assert response.status_code == 400
    assert "Unsupported disease 'malaria'" in response.json()["error"]["message"]


@pytest.mark.asyncio
async def test_predict_disease_validation_error(client):
    """Verify invalid biomarker values trigger 422 Unprocessable Entity."""
    # Negative glucose
    invalid_payload = {
        "glucose": -50.0,
        "bmi": 25.0,
        "age": 30.0,
    }
    response = await client.post("/predict/diabetes", json=invalid_payload)
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_supported_diseases_discovery(client):
    """Verify GET /predict/supported lists all integrated models."""
    response = await client.get("/predict/supported")
    assert response.status_code == 200
    data = response.json()
    assert "diabetes" in data["supported_diseases"]
    assert "heart" in data["supported_diseases"]
    assert "liver" in data["supported_diseases"]
    assert "kidney" in data["supported_diseases"]
    assert "/predict/image" in data["endpoints"]["image"]


# ── 3. Image Prediction & Grad-CAM Tests ────────────────────────────────────────


@pytest.mark.asyncio
async def test_predict_image_endpoint_and_gradcam(client):
    """Verify POST /predict/image performs inference and returns Grad-CAM explainability."""
    image_bytes = create_test_image_bytes(224, 224, color="gray")

    files = {"file": ("chest_xray.png", image_bytes, "image/png")}
    response = await client.post("/predict/image", files=files)

    assert response.status_code == 200
    data = response.json()

    # Standardized format
    assert "prediction" in data
    assert "confidence" in data
    assert "explanation" in data
    assert 0.0 <= data["confidence"] <= 1.0

    # Grad-CAM explanation validation
    explanation = data["explanation"]
    assert explanation["method"] == "Grad-CAM (Gradient-weighted Class Activation Mapping)"
    assert explanation["target_layer"] == "conv4"
    assert "anatomical_localization" in explanation
    assert "peak_activation_coords" in explanation
    assert "x" in explanation["peak_activation_coords"]
    assert "y" in explanation["peak_activation_coords"]
    assert "visualization_data_uri" in explanation
    assert explanation["visualization_data_uri"].startswith("data:image/png;base64,")
    assert "summary" in explanation


@pytest.mark.asyncio
async def test_predict_image_empty_file_rejected(client):
    """Verify empty image upload returns HTTP 400."""
    files = {"file": ("empty.png", b"", "image/png")}
    response = await client.post("/predict/image", files=files)
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_predict_image_corrupted_file_rejected(client):
    """Verify corrupted non-image binary returns HTTP 400."""
    files = {"file": ("fake.png", b"NOT_A_REAL_PNG_IMAGE_FILE", "image/png")}
    response = await client.post("/predict/image", files=files)
    assert response.status_code == 400


# ── 4. Lightweight Execution Performance ────────────────────────────────────────


def test_lightweight_execution_speed():
    """Verify tabular model executes inference in under 50 milliseconds."""
    service = get_disease_prediction_service()
    payload = {
        "glucose": 145.0,
        "bmi": 28.0,
        "age": 42.0,
    }
    start = time.perf_counter()
    res = service.predict_disease("diabetes", payload)
    duration_ms = (time.perf_counter() - start) * 1000.0

    assert res.prediction is not None
    assert duration_ms < 50.0, f"Inference took {duration_ms:.2f}ms, expected < 50ms"
