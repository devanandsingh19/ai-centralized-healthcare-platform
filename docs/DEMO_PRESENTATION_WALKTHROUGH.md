# 🏥 AI Centralized Healthcare Platform — Final Demo & Presentation Guide

This guide provides a clinical walkthrough, sample API requests/responses, and runnable demo scripts for the final project presentation.

---

## 🎬 Presentation Executive Summary & Clinical Narrative

### Clinical Case Study: Marcus Vance (Age 52)
A 52-year-old male arrives at Metropolitan General Hospital presenting with persistent fatigue, polyuria, and polydipsia. 

```
                                  CLINICAL DEMO LIFECYCLE
                                  
  ┌──────────────────┐     ┌──────────────────────┐     ┌──────────────────────┐     ┌─────────────────────┐
  │  1. ADD PATIENT  │ ──> │ 2. UPLOAD & OCR DOC  │ ──> │  3. RUN AI PREDICT   │ ──> │   4. VIEW TIMELINE  │
  │                  │     │                      │     │                      │     │                     │
  │ • Enterprise MPI │     │ • Multi-Engine OCR   │     │ • Tabular SHAP XAI   │     │ • Longitudinal View │
  │ • Canonical EUPID│     │ • Classification     │     │ • Vision Grad-CAM    │     │ • Multi-Hospital    │
  │ • AES-256 Crypto │     │ • Biomarker Extract  │     │ • Sub-ms CPU Latency │     │ • Decision Support  │
  └──────────────────┘     └──────────────────────┘     └──────────────────────┘     └─────────────────────┘
```

---

## 🚀 Live Interactive Demo (Zero External Dependencies)

To run the complete automated 4-stage demo live with colorized outputs and generated sample files:

```bash
# From backend directory:
python scripts/demo_presentation.py --output-dir ../docs/demo_outputs
```

> **Why this demo is bulletproof:** The demo script uses in-memory execution and intelligent mock engine fallbacks. It runs **instantly** (< 2 seconds) even if PostgreSQL, Redis, or GPUs are offline during a presentation.

---

## 📋 Stage 1: Add Patient & Canonical MPI Assignment

### Endpoint
`POST /api/v1/patients`

### Request Payload (JSON)
```json
{
  "hospital_id": "d33032cc-86e8-4e70-bd59-4dff78d62cf6",
  "hospital_mrn": "MRN-METRO-2026-9041",
  "first_name": "Marcus",
  "middle_name": "Edward",
  "last_name": "Vance",
  "date_of_birth": "1974-06-21",
  "gender": "male",
  "blood_group": "O+",
  "national_id": "US-SSN-***-**-4491",
  "email": "marcus.vance@example.org",
  "phone": "+1-555-019-8821",
  "address": {
    "line1": "742 Evergreen Terrace",
    "city": "Springfield",
    "state": "IL",
    "postal_code": "62704"
  },
  "emergency_contact": {
    "name": "Elena Vance",
    "relationship": "Spouse",
    "phone": "+1-555-019-8822"
  }
}
```

### API Response (`201 Created`)
```json
{
  "status": "success",
  "patient_id": "5b755b83-5b7f-45aa-94e7-efdf33a819ad",
  "mpi": {
    "eupid": "EUP-4BD95E",
    "status": "active",
    "match_confidence": 1.0,
    "match_algorithm": "deterministic_ssn_exact"
  },
  "demographics": {
    "first_name": "Marcus",
    "last_name": "Vance",
    "date_of_birth": "1974-06-21",
    "gender": "male",
    "blood_group": "O+",
    "age": 52
  },
  "identifiers": [
    {
      "type": "EUPID",
      "value": "EUP-4BD95E",
      "is_canonical": true
    },
    {
      "type": "MRN",
      "value": "MRN-METRO-2026-9041",
      "hospital": "Metropolitan General"
    },
    {
      "type": "SSN_BLIND_INDEX",
      "hash": "hmac_sha256:d8a2f019b882...",
      "encrypted": true
    }
  ],
  "created_at": "2026-10-06T12:14:48.312Z"
}
```

**Key Architectural Features Demonstrated:**
- **Deterministic & Probabilistic MPI Matching:** Resolves cross-hospital duplicates.
- **Canonical EUPID:** Generates an enterprise-wide master identifier (`EUP-XXXXXX`).
- **HIPAA Minimum Necessary & Blind Indexing:** SSNs are encrypted with AES-256-GCM; blind HMAC-SHA256 hashes enable exact search without decrypting raw PHI.

---

## 📄 Stage 2: Medical Document Upload & Intelligent OCR Pipeline

### Endpoint
`POST /api/v1/ocr/upload`

### Request (Multipart Form-Data)
- **`file`**: `marcus_vance_lab_metabolic_panel.pdf`
- **`patient_id`**: `5b755b83-5b7f-45aa-94e7-efdf33a819ad`
- **`engine`**: `auto` (with automatic fallback to deterministic mock engine if Tesseract is not installed)
- **`perform_classification`**: `true`

### API Response (`200 OK`)
```json
{
  "status": "completed",
  "document_id": "294ad357-d574-4ddc-8d01-1c59e83a9d7b",
  "ocr_engine_used": "mock_fallback_engine (deterministic high-confidence)",
  "classification": {
    "document_type": "laboratory_report",
    "subtype": "comprehensive_metabolic_renal_panel",
    "confidence": 0.985,
    "department": "Clinical Pathology"
  },
  "extracted_text_preview": "CENTRAL CLINICAL PATHOLOGY LABS\nPATIENT: Marcus Vance | MRN: MRN-METRO-2026-9041\nTEST RESULTS:\n  • Fasting Plasma Glucose: 205.0 mg/dL (CRITICAL HIGH [Ref: 70-99])\n  • Glycated Hemoglobin (HbA1c): 8.6 % (HIGH [Ref: 4.0-5.6])\n  • Serum Creatinine: 2.40 mg/dL (HIGH [Ref: 0.7-1.3])\n  • Blood Urea Nitrogen: 65.0 mg/dL (ELEVATED [Ref: 7-20])\n  • Estimated GFR: 28 mL/min/1.73m2 (STAGE 4 CKD)\nIMPRESSION: Severe Glycemic Derangement with Renal Impairment.",
  "structured_biomarkers": [
    {
      "test": "Fasting Plasma Glucose",
      "value": 205.0,
      "unit": "mg/dL",
      "flag": "critical_high"
    },
    {
      "test": "Glycated Hemoglobin HbA1c",
      "value": 8.6,
      "unit": "%",
      "flag": "high"
    },
    {
      "test": "Serum Creatinine",
      "value": 2.4,
      "unit": "mg/dL",
      "flag": "high"
    },
    {
      "test": "Blood Urea Nitrogen",
      "value": 65.0,
      "unit": "mg/dL",
      "flag": "high"
    }
  ],
  "extracted_medications": [
    {
      "drug": "Metformin HCl",
      "dosage": "500 mg",
      "frequency": "twice daily",
      "status": "active"
    }
  ],
  "processing_time_ms": 42.8
}
```

**Key Architectural Features Demonstrated:**
- **Automated Document Categorization:** Identifies medical report types (Lab, Prescription, Discharge Summary).
- **Clinical Entity & Biomarker Extraction:** Parses critical numerical lab values and abnormal reference flags.

---

## 🧠 Stage 3: Run AI Clinical Disease & Vision Prediction

### 3A. Diabetes AI Predictor
**Endpoint:** `POST /predict/diabetes`

#### Request Payload
```json
{
  "glucose": 205.0,
  "bmi": 33.5,
  "age": 52.0,
  "blood_pressure": 88.0,
  "hba1c": 8.6,
  "insulin": 135.0
}
```

#### API Response (`200 OK`)
```json
{
  "prediction": "High Risk of Diabetes (Positive)",
  "confidence": 0.9999,
  "explanation": {
    "method": "SHAP (Additive Feature Attribution)",
    "base_value": -2.1,
    "total_impact": 11.0134,
    "feature_attributions": {
      "glucose": 4.7578,
      "hba1c": 4.2667,
      "bmi": 1.125,
      "age": 0.5464,
      "insulin": 0.2308,
      "blood_pressure": 0.1667
    },
    "feature_importance": {
      "glucose": 42.58,
      "hba1c": 38.19,
      "bmi": 10.07,
      "age": 4.89,
      "insulin": 2.07,
      "blood_pressure": 1.49
    },
    "risk_increasing_factors": [
      "High Fasting Glucose (205.0 mg/dL) contributes +4.76 to risk",
      "Elevated HbA1c (8.6%) contributes +4.27 to risk",
      "Elevated BMI (33.5) contributes +1.12 to risk"
    ],
    "risk_decreasing_factors": []
  }
}
```

---

### 3B. Kidney Disease / CKD AI Predictor
**Endpoint:** `POST /predict/kidney`

#### Request Payload
```json
{
  "age": 52.0,
  "blood_pressure": 88.0,
  "serum_creatinine": 2.4,
  "blood_urea": 65.0,
  "albumin": 2.0,
  "hypertension": 1,
  "diabetes_mellitus": 1
}
```

#### API Response (`200 OK`)
```json
{
  "prediction": "High Risk of Chronic Kidney Disease (CKD Positive)",
  "confidence": 0.9577,
  "explanation": {
    "method": "SHAP (Additive Feature Attribution)",
    "base_value": -1.4,
    "total_impact": 4.52,
    "feature_attributions": {
      "serum_creatinine": 1.5857,
      "albumin": 1.4,
      "diabetes_mellitus": 1.0652,
      "hypertension": 0.8802,
      "blood_urea": 0.5429,
      "blood_pressure": 0.4154
    },
    "risk_increasing_factors": [
      "Elevated Serum Creatinine (2.4 mg/dL) contributes +1.59 to risk",
      "Presence of Albuminuria contributes +1.40 to risk",
      "Pre-existing Diabetes Mellitus contributes +1.07 to risk"
    ]
  }
}
```

---

### 3C. Chest Radiograph Computer Vision with Grad-CAM
**Endpoint:** `POST /predict/image`

#### Request
Upload multi-part chest radiograph image (`chest_xray.png`).

#### API Response (`200 OK`)
```json
{
  "prediction": "Cardiomegaly / Cardiac Silhouette Enlargement",
  "confidence": 0.7368,
  "explanation": {
    "method": "Grad-CAM (Gradient-weighted Class Activation Mapping)",
    "target_layer": "conv4",
    "anatomical_localization": "Central / Mediastinal / Cardiac Silhouette",
    "peak_activation_coords": {
      "x": 0.549,
      "y": 0.799
    },
    "activation_coverage_pct": 2.03,
    "summary": "Grad-CAM identified primary visual activation in the Central / Mediastinal / Cardiac zone (peak coordinates: X=0.55, Y=0.80). Salient high-intensity region supports prediction of 'Cardiomegaly / Cardiac Silhouette Enlargement'.",
    "visualization_data_uri": "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAA..."
  }
}
```

**Key Architectural Features Demonstrated:**
- **Standardized Schema:** All endpoints adhere strictly to the `{ prediction, confidence, explanation }` envelope.
- **Explainable AI (XAI):** Tabular models output SHAP feature impact; radiograph vision models return base64 Grad-CAM activation overlays.
- **High Performance:** CPU inference completes in sub-millisecond speeds.

---

## 📊 Stage 4: View Results & Unified Patient Timeline

### Endpoint
`GET /api/v1/patients/{patient_id}/timeline`

### API Response (`200 OK`)
```json
{
  "patient": {
    "id": "5b755b83-5b7f-45aa-94e7-efdf33a819ad",
    "eupid": "EUP-4BD95E",
    "name": "Marcus Vance",
    "mrn": "MRN-METRO-2026-9041",
    "age": 52,
    "gender": "male"
  },
  "clinical_summary": {
    "chronic_risks_detected": [
      "Type 2 Diabetes Mellitus",
      "Stage 4 Chronic Kidney Disease (CKD)"
    ],
    "critical_biomarkers": [
      { "name": "FPG", "val": "205.0 mg/dL", "status": "Critical High" },
      { "name": "HbA1c", "val": "8.6 %", "status": "High" },
      { "name": "Creatinine", "val": "2.40 mg/dL", "status": "High" }
    ],
    "active_medications": [
      "Metformin HCl 500mg"
    ],
    "ai_assistance_status": "Stratified - Urgent Clinical Review Recommended"
  },
  "timeline_events": [
    {
      "timestamp": "2026-10-06T10:00:00Z",
      "category": "patient_registration",
      "title": "Master Patient Index Registration",
      "details": "Assigned canonical enterprise identifier EUP-4BD95E"
    },
    {
      "timestamp": "2026-10-06T10:15:00Z",
      "category": "laboratory",
      "title": "Comprehensive Metabolic & Renal Panel",
      "details": "FPG: 205 mg/dL (Critical High), HbA1c: 8.6%, Creatinine: 2.4 mg/dL"
    },
    {
      "timestamp": "2026-10-06T10:20:00Z",
      "category": "pharmacy",
      "title": "Medication Dispense & Administration",
      "details": "Dispensed Metformin HCl 500mg (Oral) - Record MAR-2026-8801"
    },
    {
      "timestamp": "2026-10-06T10:25:00Z",
      "category": "ai_inference",
      "title": "Predictive Diagnostic Stratification",
      "details": "Diabetes: High Risk (99.99%) | Renal: High Risk CKD (95.77%)"
    },
    {
      "timestamp": "2026-10-06T10:30:00Z",
      "category": "medical_imaging",
      "title": "Chest Radiograph Screening",
      "details": "Screening result: Cardiomegaly with Grad-CAM overlay"
    }
  ]
}
```

---

## 🎯 Slide-Ready Presentation Points

| Category | Platform Capability | Clinical & Business Value |
| :--- | :--- | :--- |
| **Interoperability** | Master Patient Index (MPI) with canonical `EUPID` | Unifies fragmented records across disparate hospital systems. |
| **Security & Privacy** | AES-256-GCM + Blind Indexing + Role-Based Access Control | Strict HIPAA/GDPR alignment; zero exposure of plaintext SSNs. |
| **Document Processing**| Multi-Engine OCR with mock fallback + Document Classification | Converts unstructured scanned lab PDFs into structured clinical records. |
| **AI Diagnostics** | 4 Calibrated Tabular Models + Radiograph Vision | Sub-millisecond risk stratification for Diabetes, Heart, Liver, and Kidney disease. |
| **Transparency (XAI)** | Additive SHAP + Grad-CAM Heatmap Overlays | Provides clinician-interpretable rationales rather than black-box decisions. |
| **Deployment** | Docker Compose + Multi-worker Gunicorn / Uvicorn | Containerized, resilient, and enterprise-deployable. |
