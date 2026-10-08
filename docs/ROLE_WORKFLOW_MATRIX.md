# Role-Based Workflow & Permission Matrix

**Platform:** AI-Powered Centralized Healthcare Platform  
**Documentation Version:** 2.0 (Post-Audit Implementation)

---

## 1. Overview

The platform implements rigorous Role-Based Access Control (RBAC) and Attribute-Based Access Control (ABAC). Users logging into different roles receive completely distinct workflows, dashboards, navigation structures, and data visibility scopes. Backend middleware validates every request against authenticated identity, role membership, and hospital or patient resource tenancy.

---

## 2. Role Workflow Specifications

### Role 1: Super Admin (`super_admin`)
- **Primary Function:** System-wide governance, infrastructure, security audit, and integration engine management.
- **Workflow Journey:**
  `Login` $\rightarrow$ `Admin Dashboard` $\rightarrow$ `Hospitals & Departments` $\rightarrow$ `User Management` $\rightarrow$ `Integration Engine & Connectors` $\rightarrow$ `Audit Trail` $\rightarrow$ `Platform Settings`
- **Frontend Page:** `AdminDashboardView.tsx`, `AuditLogs.tsx`, `Hospitals.tsx`, `IntegrationEngine.tsx`
- **Backend Endpoints:**
  - `GET /api/v1/users`, `POST /api/v1/users`
  - `GET /api/v1/hospitals`, `POST /api/v1/hospitals`
  - `GET /api/v1/audit/logs`
  - `GET /api/v1/connectors`, `POST /api/v1/connectors/{id}/sync`
- **Database Tables:** `security.users`, `security.audit_logs`, `integration.hospitals`, `integration.connectors`
- **Restrictions:** Super Admin does NOT act as a treating physician and does not possess direct prescription privileges.

---

### Role 2: Hospital Admin (`hospital_admin`)
- **Primary Function:** Facility-level administration scoped strictly to their assigned hospital.
- **Workflow Journey:**
  `Login` $\rightarrow$ `Hospital Dashboard` $\rightarrow$ `Hospital Doctors` $\rightarrow$ `Hospital Departments` $\rightarrow$ `Hospital Patients` $\rightarrow$ `Hospital Appointments` $\rightarrow$ `Facility Documents & PACS`
- **Frontend Page:** `HospitalDashboardView.tsx`, `Doctors.tsx`, `Appointments.tsx`, `MedicalDocuments.tsx`
- **Backend Endpoints:**
  - `GET /api/v1/hospitals/{own_hospital_id}`
  - `GET /api/v1/doctors?hospital_id={own_hospital_id}`
  - `GET /api/v1/appointments?hospital_id={own_hospital_id}`
- **Database Tables:** `integration.hospitals`, `integration.departments`, `core.appointments`, `core.patients`
- **Tenancy Boundary:** Hospital Admin A CANNOT query or view Hospital B's data (strictly multi-tenant isolated).

---

### Role 3: Doctor / Attending Physician (`doctor`)
- **Primary Function:** Comprehensive patient care, clinical notes, diagnostic orders, prescriptions, and AI CDS.
- **Workflow Journey:**
  `Login` $\rightarrow$ `Doctor Dashboard` $\rightarrow$ `My Patients` $\rightarrow$ `Encounters & SOAP Notes` $\rightarrow$ `Vitals & Diagnoses` $\rightarrow$ `Lab Orders & Results` $\rightarrow$ `Prescriptions` $\rightarrow$ `Medical Documents & OCR` $\rightarrow$ `PACS Imaging & AI Radiograph Analysis` $\rightarrow$ `Tabular AI Predictions`
- **Frontend Page:** `DoctorDashboardView.tsx`, `Patients.tsx`, `Appointments.tsx`, `MedicalDocuments.tsx`, `MedicalImaging.tsx`, `AiModule.tsx`
- **Backend Endpoints:**
  - `GET /api/v1/patients/`, `GET /api/v1/patients/{id}`
  - `POST /api/v1/encounters`, `POST /api/v1/soap-notes`
  - `POST /api/v1/prescriptions`, `POST /api/v1/lab-orders`
  - `POST /api/v1/predict/*` (Diabetes, Heart, Kidney, Liver, Vision)
  - `POST /api/v1/entity-extraction/*`
- **Database Tables:** `core.patients`, `core.encounters`, `core.soap_notes`, `core.diagnoses`, `core.vital_signs`, `core.prescriptions`, `core.imaging_studies`
- **Restrictions:** Cannot delete hospital organizations or access system-wide audit security logs.

---

### Role 4: Patient (`patient`)
- **Primary Function:** Patient Self-Service Portal for personal health records (PHR).
- **Workflow Journey:**
  `Login` $\rightarrow$ `Patient Portal Dashboard` $\rightarrow$ `My Health Profile` $\rightarrow$ `My Appointments` $\rightarrow$ `Book Appointment` $\rightarrow$ `My Care Team` $\rightarrow$ `My Clinical Trajectory` $\rightarrow$ `My Lab Results` $\rightarrow$ `My Prescriptions` $\rightarrow$ `My Documents` $\rightarrow$ `My Radiology Scans`
- **Frontend Page:** `PatientPortalDashboardView.tsx`, `Appointments.tsx`, `Patients.tsx` (Own Record Only)
- **Backend Endpoints:**
  - `GET /api/v1/patients/{own_patient_id}`
  - `GET /api/v1/timeline/{own_patient_id}`
  - `POST /api/v1/appointments` (Self-booking only)
  - `GET /api/v1/prescriptions` (Scoped to own patient ID)
- **Database Tables:** `core.patients`, `core.appointments`, `core.prescriptions`, `core.lab_results`, `core.medical_documents`
- **Strict Boundary:**
  - Patient 1 attempting `GET /api/v1/patients/{patient_2_id}` receives **403 Forbidden**.
  - Patient cannot access administrative portals, research cohorts, or other patients' records.

---

### Role 5: Clinical Researcher (`researcher`)
- **Primary Function:** IRB-cleared observational health studies on de-identified epidemiological cohorts.
- **Workflow Journey:**
  `Login` $\rightarrow$ `Research Dashboard` $\rightarrow$ `Approved Research Domains` $\rightarrow$ `Cohort Builder` $\rightarrow$ `De-identified Dataset Preview` $\rightarrow$ `Dataset Export (CSV/JSON)` $\rightarrow$ `Research Audit Trail`
- **Frontend Page:** `ResearcherDashboardView.tsx`, `ResearchCohortBuilder.tsx`
- **Backend Endpoints:**
  - `GET /api/v1/research/domains`
  - `POST /api/v1/research/datasets/preview`
  - `POST /api/v1/research/datasets/export`
- **Database Tables:** Synthetic query over `core.patients`, `core.diagnoses`, `core.lab_results`, with HMAC-SHA256 pseudonymization.
- **Zero-PII Guarantee:**
  - Researcher attempting `GET /api/v1/patients/` receives **403 Forbidden**.
  - Research dataset exports redact: Patient Name, Phone, Email, Street Address, Aadhaar/National ID, and MRN.

---

## 3. Comprehensive Feature & Security Verification Matrix

| Feature | Backend Route | Tables | Permitted Roles | Barred Roles | Test Suite | Result |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Demo Account Auth** | `/api/v1/auth/login` | `security.users` | All 5 Roles | Invalid Credentials | `test_role_based_access_control.py` | **PASSED** |
| **Patient Boundary** | `/api/v1/patients/{id}` | `core.patients` | Doctor, Super Admin, Self Patient | Other Patients (403), Researcher (403) | `test_role_based_access_control.py` | **PASSED** |
| **Multi-Tenant Isolation** | `/api/v1/hospitals/{id}` | `integration.hospitals` | Super Admin, Own Hosp Admin | Other Hosp Admins (403) | `test_role_based_access_control.py` | **PASSED** |
| **Appointment Booking** | `/api/v1/appointments` | `core.appointments` | Patient (self), Doctor, Hosp Admin | Researcher (403) | `test_role_based_access_control.py` | **PASSED** |
| **Conflict Detection** | `/api/v1/appointments` | `core.appointments` | Doctor, Hosp Admin | Overlapping Slots (409) | `test_role_based_access_control.py` | **PASSED** |
| **Tabular AI Prediction** | `/api/v1/predict/*` | Trained Models | Doctor, Super Admin | Patient (403), Researcher (403) | `test_platform_full_integrity.py` | **PASSED** |
| **TreeSHAP Attributions** | `/api/v1/predict/*` | `shap.TreeExplainer` | Doctor, Super Admin | Patient (403), Researcher (403) | `test_platform_full_integrity.py` | **PASSED** |
| **Radiograph Vision CNN** | `/api/v1/predict/image` | PyTorch ResNet | Doctor, Super Admin | Patient (403), Researcher (403) | `test_platform_full_integrity.py` | **PASSED** |
| **Grad-CAM Heatmaps** | `/api/v1/predict/image` | PyTorch Activations | Doctor, Super Admin | Patient (403), Researcher (403) | `test_platform_full_integrity.py` | **PASSED** |
| **OCR Text Recognition** | `/api/v1/ocr/upload` | `document.ocr_results`| Doctor, Hosp Admin | Unauthorized Users | `test_platform_full_integrity.py` | **PASSED** |
| **Entity Extraction** | `/api/v1/entity-extraction/extract` | `ai.entity_extraction_jobs` | Doctor, Hosp Admin | Unauthorized Users | `test_platform_full_integrity.py` | **PASSED** |
| **EHR Chart Integration** | `/api/v1/entity-extraction/{id}/apply` | `core.diagnoses`, `core.vital_signs`, `core.prescriptions` | Doctor | Patient, Researcher | `test_platform_full_integrity.py` | **PASSED** |
| **Research De-identification** | `/api/v1/research/datasets/preview` | HMAC-SHA256 Engine | Researcher, Super Admin | Patient (403), Doctor (403) | `test_platform_full_integrity.py` | **PASSED** |
