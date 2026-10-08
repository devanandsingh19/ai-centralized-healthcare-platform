"""
Generate Manual Prediction Data Files and Documentation.

Creates:
- data/manual_prediction/diabetes.json (10+ realistic synthetic cases)
- data/manual_prediction/heart.json (10+ realistic synthetic cases)
- data/manual_prediction/kidney.json (10+ realistic synthetic cases)
- data/manual_prediction/liver.json (10+ realistic synthetic cases)
- docs/MANUAL_PREDICTION_DATA.md (comprehensive clinical demonstration guide)
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
import sys

# Ensure backend app in path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.schemas.ai.prediction import (
    DiabetesPredictionInput,
    HeartDiseasePredictionInput,
    KidneyDiseasePredictionInput,
    LiverDiseasePredictionInput,
)
from app.services.prediction.tabular.diabetes import DiabetesPredictor
from app.services.prediction.tabular.heart import HeartDiseasePredictor
from app.services.prediction.tabular.kidney import KidneyDiseasePredictor
from app.services.prediction.tabular.liver import LiverDiseasePredictor

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("manual_prediction_gen")

BASE_DIR = Path(__file__).resolve().parent.parent
REPO_DIR = BASE_DIR.parent
DATA_DIR = REPO_DIR / "data" / "manual_prediction"
DATA_DIR.mkdir(parents=True, exist_ok=True)
DOCS_DIR = REPO_DIR / "docs"
DOCS_DIR.mkdir(parents=True, exist_ok=True)


DIABETES_CASES = [
    {
        "case_id": "DM-001",
        "description": "Young adult healthy baseline control, asymptomatic",
        "input": {"glucose": 88.0, "bmi": 21.4, "age": 24.0, "blood_pressure": 72.0, "insulin": 45.0, "pregnancies": 0, "skin_thickness": 16.0, "hba1c": 5.1, "diabetes_pedigree_function": 0.22}
    },
    {
        "case_id": "DM-002",
        "description": "Middle-aged patient with mild impaired fasting glucose and overweight BMI",
        "input": {"glucose": 112.0, "bmi": 27.8, "age": 42.0, "blood_pressure": 82.0, "insulin": 92.0, "pregnancies": 1, "skin_thickness": 22.0, "hba1c": 5.8, "diabetes_pedigree_function": 0.38}
    },
    {
        "case_id": "DM-003",
        "description": "Adult with prediabetes, borderline hypertension, and maternal family history",
        "input": {"glucose": 126.0, "bmi": 29.5, "age": 49.0, "blood_pressure": 86.0, "insulin": 120.0, "pregnancies": 2, "skin_thickness": 26.0, "hba1c": 6.2, "diabetes_pedigree_function": 0.54}
    },
    {
        "case_id": "DM-004",
        "description": "Overt Type 2 Diabetes Mellitus with significant hyperglycemia and obesity",
        "input": {"glucose": 178.0, "bmi": 34.2, "age": 52.0, "blood_pressure": 88.0, "insulin": 165.0, "pregnancies": 3, "skin_thickness": 32.0, "hba1c": 7.9, "diabetes_pedigree_function": 0.72}
    },
    {
        "case_id": "DM-005",
        "description": "Senior patient with severe uncontrolled hyperglycemia and hyperinsulinemia",
        "input": {"glucose": 215.0, "bmi": 38.6, "age": 64.0, "blood_pressure": 94.0, "insulin": 240.0, "pregnancies": 4, "skin_thickness": 38.0, "hba1c": 9.4, "diabetes_pedigree_function": 1.15}
    },
    {
        "case_id": "DM-006",
        "description": "Athletic female adult, normal glucose tolerance and low BMI",
        "input": {"glucose": 82.0, "bmi": 20.1, "age": 31.0, "blood_pressure": 68.0, "insulin": 38.0, "pregnancies": 0, "skin_thickness": 14.0, "hba1c": 4.9, "diabetes_pedigree_function": 0.18}
    },
    {
        "case_id": "DM-007",
        "description": "Elderly patient with moderate metabolic syndrome",
        "input": {"glucose": 142.0, "bmi": 31.0, "age": 68.0, "blood_pressure": 84.0, "insulin": 110.0, "pregnancies": 2, "skin_thickness": 24.0, "hba1c": 6.6, "diabetes_pedigree_function": 0.45}
    },
    {
        "case_id": "DM-008",
        "description": "Young adult with elevated genetic pedigree but active lifestyle",
        "input": {"glucose": 96.0, "bmi": 23.8, "age": 28.0, "blood_pressure": 74.0, "insulin": 60.0, "pregnancies": 0, "skin_thickness": 18.0, "hba1c": 5.2, "diabetes_pedigree_function": 0.95}
    },
    {
        "case_id": "DM-009",
        "description": "Post-gestational female with persistent impaired glucose tolerance",
        "input": {"glucose": 138.0, "bmi": 32.4, "age": 36.0, "blood_pressure": 80.0, "insulin": 135.0, "pregnancies": 3, "skin_thickness": 28.0, "hba1c": 6.4, "diabetes_pedigree_function": 0.62}
    },
    {
        "case_id": "DM-010",
        "description": "Acute presentation of marked hyperosmolar hyperglycemia in elderly male",
        "input": {"glucose": 260.0, "bmi": 36.0, "age": 71.0, "blood_pressure": 96.0, "insulin": 310.0, "pregnancies": 0, "skin_thickness": 30.0, "hba1c": 11.2, "diabetes_pedigree_function": 0.88}
    }
]

HEART_CASES = [
    {
        "case_id": "CVD-001",
        "description": "Young asymptomatic female athlete with normal exercise tolerance",
        "input": {"age": 28.0, "sex": 0, "chest_pain_type": 0, "resting_bp": 110.0, "cholesterol": 165.0, "fasting_bs": 0, "resting_ecg": 0, "max_hr": 182.0, "exercise_angina": 0, "oldpeak": 0.0, "st_slope": 0}
    },
    {
        "case_id": "CVD-002",
        "description": "Middle-aged male with normal hemodynamics and mild borderline cholesterol",
        "input": {"age": 44.0, "sex": 1, "chest_pain_type": 1, "resting_bp": 120.0, "cholesterol": 205.0, "fasting_bs": 0, "resting_ecg": 0, "max_hr": 165.0, "exercise_angina": 0, "oldpeak": 0.2, "st_slope": 0}
    },
    {
        "case_id": "CVD-003",
        "description": "Adult female with atypical chest discomfort and non-ischemic stress test",
        "input": {"age": 51.0, "sex": 0, "chest_pain_type": 1, "resting_bp": 128.0, "cholesterol": 220.0, "fasting_bs": 0, "resting_ecg": 1, "max_hr": 152.0, "exercise_angina": 0, "oldpeak": 0.4, "st_slope": 1}
    },
    {
        "case_id": "CVD-004",
        "description": "Hypertensive male with exertional angina and positive ST depression",
        "input": {"age": 58.0, "sex": 1, "chest_pain_type": 3, "resting_bp": 148.0, "cholesterol": 265.0, "fasting_bs": 1, "resting_ecg": 1, "max_hr": 128.0, "exercise_angina": 1, "oldpeak": 2.2, "st_slope": 1}
    },
    {
        "case_id": "CVD-005",
        "description": "High-risk senior male with multi-vessel coronary presentation and severe ischemia",
        "input": {"age": 67.0, "sex": 1, "chest_pain_type": 3, "resting_bp": 165.0, "cholesterol": 298.0, "fasting_bs": 1, "resting_ecg": 2, "max_hr": 112.0, "exercise_angina": 1, "oldpeak": 3.4, "st_slope": 2}
    },
    {
        "case_id": "CVD-006",
        "description": "Normotensive adult male presenting with non-anginal musculoskeletal pain",
        "input": {"age": 39.0, "sex": 1, "chest_pain_type": 2, "resting_bp": 118.0, "cholesterol": 182.0, "fasting_bs": 0, "resting_ecg": 0, "max_hr": 172.0, "exercise_angina": 0, "oldpeak": 0.0, "st_slope": 0}
    },
    {
        "case_id": "CVD-007",
        "description": "Elderly female with left ventricular hypertrophy on ECG and exertional fatigue",
        "input": {"age": 72.0, "sex": 0, "chest_pain_type": 2, "resting_bp": 155.0, "cholesterol": 245.0, "fasting_bs": 0, "resting_ecg": 2, "max_hr": 130.0, "exercise_angina": 1, "oldpeak": 1.6, "st_slope": 1}
    },
    {
        "case_id": "CVD-008",
        "description": "Young adult with isolated hypercholesterolemia without ischemic symptoms",
        "input": {"age": 34.0, "sex": 1, "chest_pain_type": 0, "resting_bp": 122.0, "cholesterol": 280.0, "fasting_bs": 0, "resting_ecg": 0, "max_hr": 168.0, "exercise_angina": 0, "oldpeak": 0.1, "st_slope": 0}
    },
    {
        "case_id": "CVD-009",
        "description": "Middle-aged diabetic male with silent myocardial ischemia indicators",
        "input": {"age": 56.0, "sex": 1, "chest_pain_type": 3, "resting_bp": 140.0, "cholesterol": 250.0, "fasting_bs": 1, "resting_ecg": 1, "max_hr": 122.0, "exercise_angina": 1, "oldpeak": 2.6, "st_slope": 2}
    },
    {
        "case_id": "CVD-010",
        "description": "Post-menopausal female with atypical angina and moderate chronotropic incompetence",
        "input": {"age": 63.0, "sex": 0, "chest_pain_type": 3, "resting_bp": 138.0, "cholesterol": 235.0, "fasting_bs": 0, "resting_ecg": 1, "max_hr": 125.0, "exercise_angina": 1, "oldpeak": 1.8, "st_slope": 1}
    }
]

KIDNEY_CASES = [
    {
        "case_id": "CKD-001",
        "description": "Healthy young adult with normal renal clearance and negative proteinuria",
        "input": {"age": 26.0, "blood_pressure": 70.0, "specific_gravity": 1.025, "albumin": 0.0, "sugar": 0.0, "serum_creatinine": 0.8, "blood_urea": 22.0, "hemoglobin": 15.2, "blood_glucose_random": 92.0, "sodium": 142.0, "potassium": 4.1, "packed_cell_volume": 46.0, "white_blood_cell_count": 6800.0, "hypertension": 0, "diabetes_mellitus": 0}
    },
    {
        "case_id": "CKD-002",
        "description": "Middle-aged healthy adult, baseline serum creatinine 0.9 mg/dL",
        "input": {"age": 41.0, "blood_pressure": 76.0, "specific_gravity": 1.020, "albumin": 0.0, "sugar": 0.0, "serum_creatinine": 0.9, "blood_urea": 28.0, "hemoglobin": 14.5, "blood_glucose_random": 105.0, "sodium": 140.0, "potassium": 4.3, "packed_cell_volume": 43.0, "white_blood_cell_count": 7400.0, "hypertension": 0, "diabetes_mellitus": 0}
    },
    {
        "case_id": "CKD-003",
        "description": "Hypertensive adult with trace microalbuminuria and early renal hyperfiltration",
        "input": {"age": 48.0, "blood_pressure": 84.0, "specific_gravity": 1.018, "albumin": 1.0, "sugar": 0.0, "serum_creatinine": 1.2, "blood_urea": 38.0, "hemoglobin": 13.6, "blood_glucose_random": 118.0, "sodium": 138.0, "potassium": 4.4, "packed_cell_volume": 40.0, "white_blood_cell_count": 8100.0, "hypertension": 1, "diabetes_mellitus": 0}
    },
    {
        "case_id": "CKD-004",
        "description": "Stage 3 Chronic Kidney Disease with elevated creatinine and moderate anemia",
        "input": {"age": 62.0, "blood_pressure": 90.0, "specific_gravity": 1.012, "albumin": 2.0, "sugar": 1.0, "serum_creatinine": 2.4, "blood_urea": 62.0, "hemoglobin": 10.8, "blood_glucose_random": 145.0, "sodium": 134.0, "potassium": 5.1, "packed_cell_volume": 33.0, "white_blood_cell_count": 9200.0, "hypertension": 1, "diabetes_mellitus": 1}
    },
    {
        "case_id": "CKD-005",
        "description": "Stage 4-5 Advanced Diabetic Nephropathy with azotemia and hyperkalemia",
        "input": {"age": 70.0, "blood_pressure": 100.0, "specific_gravity": 1.008, "albumin": 4.0, "sugar": 2.0, "serum_creatinine": 4.6, "blood_urea": 118.0, "hemoglobin": 8.4, "blood_glucose_random": 190.0, "sodium": 130.0, "potassium": 5.8, "packed_cell_volume": 26.0, "white_blood_cell_count": 11400.0, "hypertension": 1, "diabetes_mellitus": 1}
    },
    {
        "case_id": "CKD-006",
        "description": "Elderly patient with benign age-related mild GFR attenuation",
        "input": {"age": 75.0, "blood_pressure": 78.0, "specific_gravity": 1.019, "albumin": 0.0, "sugar": 0.0, "serum_creatinine": 1.1, "blood_urea": 36.0, "hemoglobin": 13.1, "blood_glucose_random": 102.0, "sodium": 139.0, "potassium": 4.2, "packed_cell_volume": 39.0, "white_blood_cell_count": 6900.0, "hypertension": 0, "diabetes_mellitus": 0}
    },
    {
        "case_id": "CKD-007",
        "description": "Glomerulonephritis suspect with isolated nephrotic-range proteinuria",
        "input": {"age": 35.0, "blood_pressure": 86.0, "specific_gravity": 1.015, "albumin": 3.0, "sugar": 0.0, "serum_creatinine": 1.6, "blood_urea": 48.0, "hemoglobin": 12.0, "blood_glucose_random": 95.0, "sodium": 136.0, "potassium": 4.6, "packed_cell_volume": 36.0, "white_blood_cell_count": 8600.0, "hypertension": 1, "diabetes_mellitus": 0}
    },
    {
        "case_id": "CKD-008",
        "description": "Young adult with transient dehydration, normal electrolytes",
        "input": {"age": 22.0, "blood_pressure": 74.0, "specific_gravity": 1.028, "albumin": 0.0, "sugar": 0.0, "serum_creatinine": 1.0, "blood_urea": 34.0, "hemoglobin": 15.8, "blood_glucose_random": 88.0, "sodium": 143.0, "potassium": 4.0, "packed_cell_volume": 47.0, "white_blood_cell_count": 7200.0, "hypertension": 0, "diabetes_mellitus": 0}
    },
    {
        "case_id": "CKD-009",
        "description": "Longstanding hypertensive nephrosclerosis with fixed low specific gravity",
        "input": {"age": 64.0, "blood_pressure": 96.0, "specific_gravity": 1.010, "albumin": 2.0, "sugar": 0.0, "serum_creatinine": 2.1, "blood_urea": 58.0, "hemoglobin": 11.2, "blood_glucose_random": 110.0, "sodium": 135.0, "potassium": 4.9, "packed_cell_volume": 34.0, "white_blood_cell_count": 8900.0, "hypertension": 1, "diabetes_mellitus": 0}
    },
    {
        "case_id": "CKD-010",
        "description": "Diabetic patient with progressive albuminuria and normocytic anemia",
        "input": {"age": 57.0, "blood_pressure": 88.0, "specific_gravity": 1.014, "albumin": 3.0, "sugar": 2.0, "serum_creatinine": 2.8, "blood_urea": 74.0, "hemoglobin": 10.1, "blood_glucose_random": 165.0, "sodium": 133.0, "potassium": 5.2, "packed_cell_volume": 31.0, "white_blood_cell_count": 9800.0, "hypertension": 1, "diabetes_mellitus": 1}
    }
]

LIVER_CASES = [
    {
        "case_id": "HEP-001",
        "description": "Healthy young female, normal transaminases and bilirubin",
        "input": {"age": 25.0, "gender": "Female", "total_bilirubin": 0.7, "direct_bilirubin": 0.2, "alkaline_phosphotase": 140.0, "alamine_aminotransferase": 20.0, "aspartate_aminotransferase": 22.0, "total_proteins": 7.2, "albumin": 4.3, "albumin_and_globulin_ratio": 1.4}
    },
    {
        "case_id": "HEP-002",
        "description": "Healthy middle-aged male, baseline liver panel",
        "input": {"age": 38.0, "gender": "Male", "total_bilirubin": 0.9, "direct_bilirubin": 0.3, "alkaline_phosphotase": 165.0, "alamine_aminotransferase": 28.0, "aspartate_aminotransferase": 26.0, "total_proteins": 6.9, "albumin": 4.0, "albumin_and_globulin_ratio": 1.3}
    },
    {
        "case_id": "HEP-003",
        "description": "Mild benign non-alcoholic fatty liver changes with borderline transaminitis",
        "input": {"age": 45.0, "gender": "Male", "total_bilirubin": 1.2, "direct_bilirubin": 0.4, "alkaline_phosphotase": 210.0, "alamine_aminotransferase": 55.0, "aspartate_aminotransferase": 48.0, "total_proteins": 6.8, "albumin": 3.8, "albumin_and_globulin_ratio": 1.1}
    },
    {
        "case_id": "HEP-004",
        "description": "Acute viral hepatitis presentation with prominent ALT and AST spike",
        "input": {"age": 34.0, "gender": "Male", "total_bilirubin": 4.5, "direct_bilirubin": 2.1, "alkaline_phosphotase": 285.0, "alamine_aminotransferase": 420.0, "aspartate_aminotransferase": 360.0, "total_proteins": 6.5, "albumin": 3.6, "albumin_and_globulin_ratio": 1.0}
    },
    {
        "case_id": "HEP-005",
        "description": "Chronic hepatic cirrhosis with hypoalbuminemia, reversed A/G ratio, and jaundice",
        "input": {"age": 58.0, "gender": "Male", "total_bilirubin": 6.8, "direct_bilirubin": 3.4, "alkaline_phosphotase": 380.0, "alamine_aminotransferase": 115.0, "aspartate_aminotransferase": 140.0, "total_proteins": 5.4, "albumin": 2.4, "albumin_and_globulin_ratio": 0.7}
    },
    {
        "case_id": "HEP-006",
        "description": "Obstructive cholestatic injury with marked alkaline phosphatase elevation",
        "input": {"age": 52.0, "gender": "Female", "total_bilirubin": 5.2, "direct_bilirubin": 3.8, "alkaline_phosphotase": 620.0, "alamine_aminotransferase": 75.0, "aspartate_aminotransferase": 82.0, "total_proteins": 6.4, "albumin": 3.5, "albumin_and_globulin_ratio": 0.9}
    },
    {
        "case_id": "HEP-007",
        "description": "Elderly male with isolated mild elevation of alkaline phosphatase",
        "input": {"age": 72.0, "gender": "Male", "total_bilirubin": 0.8, "direct_bilirubin": 0.2, "alkaline_phosphotase": 230.0, "alamine_aminotransferase": 32.0, "aspartate_aminotransferase": 30.0, "total_proteins": 6.6, "albumin": 3.7, "albumin_and_globulin_ratio": 1.1}
    },
    {
        "case_id": "HEP-008",
        "description": "Asymptomatic Gilbert syndrome profile (isolated mild unconjugated bilirubin)",
        "input": {"age": 29.0, "gender": "Male", "total_bilirubin": 2.4, "direct_bilirubin": 0.3, "alkaline_phosphotase": 150.0, "alamine_aminotransferase": 24.0, "aspartate_aminotransferase": 22.0, "total_proteins": 7.0, "albumin": 4.2, "albumin_and_globulin_ratio": 1.4}
    },
    {
        "case_id": "HEP-009",
        "description": "Alcoholic liver disease suspect with AST > ALT transaminase ratio",
        "input": {"age": 49.0, "gender": "Male", "total_bilirubin": 3.2, "direct_bilirubin": 1.6, "alkaline_phosphotase": 310.0, "alamine_aminotransferase": 68.0, "aspartate_aminotransferase": 155.0, "total_proteins": 6.1, "albumin": 3.1, "albumin_and_globulin_ratio": 0.8}
    },
    {
        "case_id": "HEP-010",
        "description": "End-stage decompensated liver failure with severe synthetic compromise",
        "input": {"age": 65.0, "gender": "Male", "total_bilirubin": 12.5, "direct_bilirubin": 6.4, "alkaline_phosphotase": 440.0, "alamine_aminotransferase": 85.0, "aspartate_aminotransferase": 110.0, "total_proteins": 4.8, "albumin": 1.9, "albumin_and_globulin_ratio": 0.5}
    }
]


def run_and_save_cases() -> dict[str, list[dict]]:
    dp = DiabetesPredictor()
    hp = HeartDiseasePredictor()
    kp = KidneyDiseasePredictor()
    lp = LiverDiseasePredictor()

    results = {}

    # 1. Diabetes
    dm_augmented = []
    for case in DIABETES_CASES:
        inp = DiabetesPredictionInput(**case["input"])
        pred = dp.predict(inp)
        case_copy = dict(case)
        case_copy["empirical_model_output"] = {
            "prediction": pred.prediction,
            "confidence": pred.confidence,
            "probability": pred.explanation.get("disease_probability"),
            "top_risk_factor": pred.explanation.get("top_risk_factors", [None])[0],
        }
        dm_augmented.append(case_copy)
    (DATA_DIR / "diabetes.json").write_text(json.dumps(dm_augmented, indent=2))
    results["diabetes"] = dm_augmented

    # 2. Heart
    heart_augmented = []
    for case in HEART_CASES:
        inp = HeartDiseasePredictionInput(**case["input"])
        pred = hp.predict(inp)
        case_copy = dict(case)
        case_copy["empirical_model_output"] = {
            "prediction": pred.prediction,
            "confidence": pred.confidence,
            "probability": pred.explanation.get("disease_probability"),
            "top_risk_factor": pred.explanation.get("top_risk_factors", [None])[0],
        }
        heart_augmented.append(case_copy)
    (DATA_DIR / "heart.json").write_text(json.dumps(heart_augmented, indent=2))
    results["heart"] = heart_augmented

    # 3. Kidney
    kidney_augmented = []
    for case in KIDNEY_CASES:
        inp = KidneyDiseasePredictionInput(**case["input"])
        pred = kp.predict(inp)
        case_copy = dict(case)
        case_copy["empirical_model_output"] = {
            "prediction": pred.prediction,
            "confidence": pred.confidence,
            "probability": pred.explanation.get("disease_probability"),
            "top_risk_factor": pred.explanation.get("top_risk_factors", [None])[0],
        }
        kidney_augmented.append(case_copy)
    (DATA_DIR / "kidney.json").write_text(json.dumps(kidney_augmented, indent=2))
    results["kidney"] = kidney_augmented

    # 4. Liver
    liver_augmented = []
    for case in LIVER_CASES:
        inp = LiverDiseasePredictionInput(**case["input"])
        pred = lp.predict(inp)
        case_copy = dict(case)
        case_copy["empirical_model_output"] = {
            "prediction": pred.prediction,
            "confidence": pred.confidence,
            "probability": pred.explanation.get("disease_probability"),
            "top_risk_factor": pred.explanation.get("top_risk_factors", [None])[0],
        }
        liver_augmented.append(case_copy)
    (DATA_DIR / "liver.json").write_text(json.dumps(liver_augmented, indent=2))
    results["liver"] = liver_augmented

    return results


def build_markdown_guide(results: dict[str, list[dict]]) -> None:
    doc = """# Manual AI Disease Prediction Test Dataset & Demonstration Guide

This guide documents the standardized synthetic clinical test cases designed for manual demonstration, quality assurance, and verification of the AI Disease Prediction pipelines.

All inputs match the exact Pydantic schemas enforced by the backend API and frontend interactive forms.

---

## Quick Reference: Prediction Endpoints

| Disease Target | REST Endpoint | Model Architecture | Machine-Readable Dataset |
| :--- | :--- | :--- | :--- |
| **Diabetes** | `POST /predict/diabetes` | `RandomForestClassifier` (Pima Indians) | [`data/manual_prediction/diabetes.json`](../data/manual_prediction/diabetes.json) |
| **Heart Disease** | `POST /predict/heart` | `GradientBoostingClassifier` (UCI Cleveland) | [`data/manual_prediction/heart.json`](../data/manual_prediction/heart.json) |
| **Kidney Disease** | `POST /predict/kidney` | `RandomForestClassifier` (UCI CKD) | [`data/manual_prediction/kidney.json`](../data/manual_prediction/kidney.json) |
| **Liver Disease** | `POST /predict/liver` | `RandomForestClassifier` (ILPD OpenML) | [`data/manual_prediction/liver.json`](../data/manual_prediction/liver.json) |
| **Chest X-ray** | `POST /predict/image` | `MedicalVisionCNN` (PyTorch + Grad-CAM) | [`data/imaging/test_images/`](../data/imaging/test_images/) |

---

## How to Test

### 1. Via Swagger UI
1. Navigate to: `http://localhost:8000/docs`
2. Scroll to the **AI Disease & Imaging Prediction** section.
3. Click on the target endpoint (`/predict/diabetes`, `/predict/heart`, `/predict/kidney`, or `/predict/liver`).
4. Click **Try it out**.
5. Copy and paste any of the JSON payloads below into the request body.
6. Click **Execute** and review the HTTP 200 response containing `prediction`, `confidence`, and full `explanation.feature_attributions`.

### 2. Via Frontend Web App
1. Log in to the application at `http://localhost:3000`.
2. Navigate to the **AI Diagnostic Engine** page (`/ai`).
3. Select the target tab (**Type 2 Diabetes**, **Cardiovascular**, **Kidney Disease**, or **Liver Disease**).
4. Enter the feature values corresponding to any test case below.
5. Click **Run Diagnostic Assessment** to visualize the live model inference and SHAP explainability chart.

---

## 1. Type 2 Diabetes Mellitus Test Cases (`diabetes.json`)

"""
    for c in results["diabetes"]:
        out = c["empirical_model_output"]
        doc += f"""### Case `{c['case_id']}`: {c['description']}
- **Empirical Model Output:** `{out['prediction']}` (Confidence: {out['confidence']*100:.1f}%, Probability: {out['probability']:.3f})
- **Top Attributed Factor:** `{out['top_risk_factor']}`
```json
{json.dumps(c['input'], indent=2)}
```

"""

    doc += """---

## 2. Cardiovascular / Heart Disease Test Cases (`heart.json`)

"""
    for c in results["heart"]:
        out = c["empirical_model_output"]
        doc += f"""### Case `{c['case_id']}`: {c['description']}
- **Empirical Model Output:** `{out['prediction']}` (Confidence: {out['confidence']*100:.1f}%, Probability: {out['probability']:.3f})
- **Top Attributed Factor:** `{out['top_risk_factor']}`
```json
{json.dumps(c['input'], indent=2)}
```

"""

    doc += """---

## 3. Chronic Kidney Disease (CKD) Test Cases (`kidney.json`)

"""
    for c in results["kidney"]:
        out = c["empirical_model_output"]
        doc += f"""### Case `{c['case_id']}`: {c['description']}
- **Empirical Model Output:** `{out['prediction']}` (Confidence: {out['confidence']*100:.1f}%, Probability: {out['probability']:.3f})
- **Top Attributed Factor:** `{out['top_risk_factor']}`
```json
{json.dumps(c['input'], indent=2)}
```

"""

    doc += """---

## 4. Hepatic / Liver Disease Test Cases (`liver.json`)

"""
    for c in results["liver"]:
        out = c["empirical_model_output"]
        doc += f"""### Case `{c['case_id']}`: {c['description']}
- **Empirical Model Output:** `{out['prediction']}` (Confidence: {out['confidence']*100:.1f}%, Probability: {out['probability']:.3f})
- **Top Attributed Factor:** `{out['top_risk_factor']}`
```json
{json.dumps(c['input'], indent=2)}
```

"""

    (DOCS_DIR / "MANUAL_PREDICTION_DATA.md").write_text(doc, encoding="utf-8")
    logger.info("Successfully generated docs/MANUAL_PREDICTION_DATA.md")


def main() -> None:
    results = run_and_save_cases()
    build_markdown_guide(results)
    logger.info("Generated manual prediction files in data/manual_prediction/ and docs/MANUAL_PREDICTION_DATA.md")


if __name__ == "__main__":
    main()
