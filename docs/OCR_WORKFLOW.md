# Optical Character Recognition & Clinical Entity Extraction Workflow

**Platform:** AI-Powered Centralized Healthcare Platform  
**Documentation Version:** 2.0 (Post-Audit Implementation)

---

## 1. Overview

The Optical Character Recognition (OCR) and Natural Language Processing (NLP) pipeline transforms unstructured medical documents (scanned consultation notes, discharge summaries, laboratory reports, prescription slips) into structured, validated, and longitudinal EHR entries.

The process enforces a **Human-in-the-Loop** model: extractions are staged for review and applied to permanent patient charts only upon clinician confirmation.

---

## 2. End-to-End Processing Architecture

```text
Uploaded Document (PDF / PNG / JPEG / TIFF)
       ↓
File Validation & Antivirus / Integrity Checks
       ↓
OCR Text Recognition Engine (Tesseract / EasyOCR / PyPDF)
       ↓
Raw Clinical Transcript Generation
       ↓
Clinical Named Entity Recognition (NER) & Schema Normalization
       ↓
Extraction Job Staged (Status: PENDING_REVIEW)
       ↓
Human Review: Clinician Inspects Entities & Transcript
       ↓
Patient Matching & Selection (Target Patient ID)
       ↓
Clinician Clicks "Confirm & Apply to Patient Timeline"
       ↓
Database Records Created:
   ├── core.encounters (Consultation Visit)
   ├── core.diagnoses (ICD-10 Coded Diagnoses)
   ├── core.vital_signs (Blood Pressure, Heart Rate, SpO2)
   ├── core.prescriptions (Drug Name, Dosage, Frequency)
   └── core.medical_documents (Archived OCR Transcript Reference)
       ↓
Patient Longitudinal Timeline & Charts Instantly Updated
```

---

## 3. Supported Extracted Clinical Entities

The NLP extraction service extracts 11 standardized clinical entity types:

| Entity Type | Extracted Attributes | Normalization & Standardization | Target DB Table |
| :--- | :--- | :--- | :--- |
| **PATIENT_NAME** | Given Name, Family Name | Title-cased canonical string | `core.patients` match |
| **MRN / UHID** | Medical Record Number | Uppercase alphanumeric identifier | `core.patient_identifiers` |
| **DOCTOR_NAME** | Attending Physician Name | Prefixed with "Dr.", matched to practitioner | `security.users` |
| **HOSPITAL_NAME** | Facility / Institution | Linked to registered organization | `integration.hospitals` |
| **ENCOUNTER_DATE** | Date of visit / admission | ISO-8601 Date (`YYYY-MM-DD`) | `core.encounters` |
| **DIAGNOSIS** | Condition description, ICD-10 code | Standardized ICD-10 code (e.g. E11.40, I10) | `core.diagnoses` |
| **MEDICATIONS** | Drug name, dosage, route, frequency | Structured prescription payload | `core.prescriptions` |
| **VITAL_SIGNS** | Systolic BP, Diastolic BP, HR, Temp, SpO2 | Numeric values with units | `core.vital_signs` |
| **LAB_VALUES** | Analyte name, value, unit, reference range | Coded lab result entry | `core.lab_results` |
| **AGE / GENDER** | Biological age, sex | Demographics verification | `core.patients` |
| **PROCEDURES** | Surgical or diagnostic procedure | Clinical intervention record | `core.encounters` |

---

## 4. API Endpoints

1. **Upload Document for OCR:**
   - `POST /api/v1/ocr/upload`
   - Form-data: `file`, `async_processing`
   - Returns: OCR job ID, average confidence, extracted text transcript.

2. **Extract Clinical Entities from Text:**
   - `POST /api/v1/entity-extraction/extract`
   - Payload: `{"text": "...", "extractor_type": "hybrid"}`
   - Returns: `job_id`, `entities` array with confidence scores and validation status.

3. **Clinician Review & Entity Approval:**
   - `PATCH /api/v1/entity-extraction/{job_id}/review`
   - Payload: `{"review_notes": "...", "entity_reviews": [{"entity_id": "...", "review_status": "APPROVED"}]}`

4. **Apply Approved Entities to Patient Chart:**
   - `POST /api/v1/entity-extraction/{job_id}/apply`
   - Payload: `{"target_patient_id": "UUID"}`
   - Result: Inserts diagnoses, vitals, and prescriptions into database; returns applied counts.

5. **Register Document Metadata:**
   - `POST /api/v1/documents`
   - Persists document header, OCR transcript in `notes`, and entity summary in `description`.

---

## 5. Medical Document Inspector

In the **Medical Documents** screen:
- Users can inspect any ingested document to view its complete extracted OCR transcript.
- Monospace viewer with one-click copy enables auditability and clinician cross-checking.
- Metadata panel shows attending practitioner, ingestion timestamp, revision version, and HIPAA audit ID.
- Static placeholder messages have been eliminated.
