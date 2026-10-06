# Real Development Demo Accounts

This document details the fictional local demo accounts seeded into the platform database (`backend/healthcare.db` / PostgreSQL).
These accounts are for **LOCAL DEVELOPMENT AND SYSTEM DEMONSTRATION ONLY**.

> [!IMPORTANT]
> All credentials listed here are generated development fixtures stored as bcrypt hashes in the local application database.
> They are strictly isolated and contain no real person or third-party credentials.

---

## Demo Accounts Credentials Matrix

| Role | Username / Email | Role Name | Development Password | Default Portal URL | Allowed Functional Domains |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **System Super Admin** | `admin1` or `admin1@centralhealth.local` | `super_admin` | `AdminDemo#2026!Secure` | `http://localhost:3000/login` | System Dashboard, Hospital Onboarding, User Management, Integration Connectors, Security & Audit Logs |
| **Attending Physician** | `doctor1` or `doctor1@centralhealth.local` | `doctor` | `DoctorDemo#2026!Care` | `http://localhost:3000/login` | Patient Census, Clinical Trajectory, Encounters, SOAP Notes, Medical Document OCR, Imaging AI Analysis, AI Disease Risk CDS |
| **Clinical Researcher** | `researcher1` or `researcher1@centralhealth.local` | `researcher` | `ResearchDemo#2026!Study` | `http://localhost:3000/login` | Research Cohort Query, HMAC-SHA256 Keyed Pseudonymization, PII Redaction Filter, CSV/JSON Research Dataset Export |
| **Hospital Administrator** | `hospitaladmin1` or `hospitaladmin1@centralhealth.local` | `hospital_admin` | `HospAdmin#Sync2026!Net` | `http://localhost:3000/login` | Hospital Profile, Department Registry, Bed Allocation, Integration Sync Pipeline, Edge Agent Connectivity |

---

## Detailed Account Profiles & RBAC Scopes

### 1. System Administrator (`admin1`)
- **Username:** `admin1`
- **Email:** `admin1@centralhealth.local`
- **Password:** `AdminDemo#2026!Secure`
- **Assigned Role:** `super_admin`
- **Hospital Affiliation:** All India Central Medical Institute (`AIIMS-DELHI`)
- **Access Scope:**
  - Full read/write access to all platform organizations and hospitals.
  - Connector configuration and integration engine supervision.
  - Full security event audit trail inspection (`/api/v1/audit/logs`).
  - User onboarding and RBAC role assignment (`/api/v1/users`).

### 2. Attending Physician (`doctor1`)
- **Username:** `doctor1`
- **Email:** `doctor1@centralhealth.local`
- **Password:** `DoctorDemo#2026!Care`
- **Assigned Role:** `doctor`
- **Hospital Affiliation:** All India Central Medical Institute (`AIIMS-DELHI`), Dept of Internal Medicine & Cardiology
- **Access Scope:**
  - Complete longitudinal electronic health records: Aarav Sharma, Priya Patel, Rajesh Kumar, Sunita Rao, Mohammed Farooq, Lakshmi Narayanan.
  - Clinical encounters, diagnoses (ICD-10 coded), vital signs observations.
  - Laboratory orders and validated test results (Fasting Glucose, HbA1c, Serum Creatinine).
  - Medical document OCR uploading and structured FHIR extraction.
  - Medical imaging study inspection (Chest Radiographs) and PyTorch CNN + Grad-CAM inference.
  - Clinical Decision Support (CDS) AI disease risk predictions (Diabetes, Heart Disease, Kidney Disease, Liver Disease) with feature importance explanations.

### 3. Clinical Researcher (`researcher1`)
- **Username:** `researcher1`
- **Email:** `researcher1@centralhealth.local`
- **Password:** `ResearchDemo#2026!Study`
- **Assigned Role:** `researcher`
- **Affiliation:** Central Healthcare Research Institute
- **Access Scope:**
  - Authorized research domains (Endocrinology, Cardiology, Nephrology, Pulmonology).
  - Guaranteed Zero Direct PII: Patient names, telephone numbers, emails, and Aadhaar numbers are cryptographically removed before display or export.
  - Consistent Longitudinal Linkage: Stable pseudonymous identifier (`EUP-PSEUDO-...`) derived via HMAC-SHA256 with an isolated backend salt secret.
  - Custom dataset filtering and automated CSV/JSON download with real audit trail generation.

### 4. Hospital Administrator (`hospitaladmin1`)
- **Username:** `hospitaladmin1`
- **Email:** `hospitaladmin1@centralhealth.local`
- **Password:** `HospAdmin#Sync2026!Net`
- **Assigned Role:** `hospital_admin`
- **Hospital Affiliation:** All India Central Medical Institute (`AIIMS-DELHI`)
- **Access Scope:**
  - Facility operational status, department management, and practitioner staff roster.
  - Integration engine status: HL7v2, FHIR R4, LIS Database, and DICOM-Web connector health monitoring.
  - Edge Agent synchronization log inspection.

---

## How to Re-Seed Demo Accounts
If the database is reset or initialized from scratch, run:

```bash
cd backend
.\.venv\Scripts\python.exe scripts/seed_demo_accounts.py
```
