# Final Role Feature & Access Control Matrix

This document provides a comprehensive mapping of all platform features, UI navigation items, route guards, and backend API authorization policies across all 5 authenticated system roles.

---

## 1. Role Definitions & Access Principles

| Role Key | Name | Hierarchy Level | Multi-Tenant Scope | Primary Principle |
|---|---|---|---|---|
| `super_admin` | Platform Administrator | 100 | Cross-Tenant (All Nodes) | Full platform governance, cross-hospital topology, audit trail, connector management. |
| `hospital_admin` | Hospital Administrator | 80 | Facility-Scoped (Single Hospital) | Facility operations, local doctor staff, facility appointment queue, local patients. Isolated from other hospitals. |
| `doctor` | Attending Physician | 60 | Department & Hospital Scoped | Clinical care for assigned patients, appointments, encounters/SOAP notes, prescriptions, AI CDS models. |
| `patient` | Registered Patient | 10 | Personal Health Record (Self) | Self-service patient portal. View own records, lab results, prescriptions, and book consultations. Strictly barred from other patients and clinical tools. |
| `researcher` | Clinical Data Scientist | 30 | De-Identified Safe Harbor Scope | Pseudonymized research datasets, cohort builder, variable filtering, and dataset exports. Zero access to raw clinical records or PII. |

---

## 2. Feature & Navigation Access Matrix

| Feature / Page | Route | `super_admin` | `hospital_admin` | `doctor` | `patient` | `researcher` | Frontend Guard & UI Behavior |
|---|---|:---:|:---:|:---:|:---:|:---:|---|
| **Dashboard** | `/` | **Admin Command Center** | **Hospital Ops Command** | **Physician Care Portal** | **Patient PHR Portal** | **Research Workspace** | Dynamic component dispatch based on `user.role`. Shows only role-relevant KPIs, schedules, and actions. |
| **Hospital Management** | `/hospitals` | Allowed (Full CRUD) | Allowed (View/Edit Own) | **BLOCKED** | **BLOCKED** | **BLOCKED** | Guard: `RoleRoute(['super_admin', 'hospital_admin'])`. Redirects unauthorized roles to `/`. |
| **Doctor Staff Directory** | `/doctors` | Allowed (Full CRUD) | Allowed (Manage Facility Staff) | Allowed (View Directory) | **BLOCKED** | **BLOCKED** | Guard: `RoleRoute(['super_admin', 'hospital_admin', 'doctor'])`. |
| **Master Patient Index (MPI)** | `/patients` | Allowed (All Patients) | Allowed (Facility Patients Only) | Allowed (Hospital/Assigned Patients) | **BLOCKED** | **BLOCKED** | Guard: `RoleRoute(['super_admin', 'hospital_admin', 'doctor'])`. Patients view own records in PHR; researchers strictly denied. |
| **Appointments & Scheduling** | `/appointments` | Allowed (All Schedules) | Allowed (Facility Schedules) | Allowed (Doctor's Schedule) | Allowed (Book/View Self) | **BLOCKED** | Guard: `RoleRoute(['super_admin', 'hospital_admin', 'doctor', 'patient'])`. Patient modal locks patient selector to self. Doctor overlap conflict check enforced. |
| **Medical Records (SOAP)** | `/medical-records` | Allowed (All Records) | Allowed (Facility Records) | Allowed (Author SOAP & Read) | Allowed (Read Own Only) | **BLOCKED** | Guard: `RoleRoute(['super_admin', 'hospital_admin', 'doctor', 'patient'])`. SOAP authoring restricted to clinicians. |
| **Laboratory Diagnostic Orders** | `/laboratory` | Allowed (All Labs) | Allowed (Facility Labs) | Allowed (Order & View) | Allowed (Read Own Results) | **BLOCKED** | Guard: `RoleRoute(['super_admin', 'hospital_admin', 'doctor', 'patient'])`. Order creation restricted to clinical staff. |
| **Prescriptions & Pharmacy** | `/prescriptions` | Allowed (All Rx) | Allowed (Facility Rx) | Allowed (Issue Rx) | Allowed (Read Own Rx) | **BLOCKED** | Guard: `RoleRoute(['super_admin', 'hospital_admin', 'doctor', 'patient'])`. Prescription issuance restricted to physicians. |
| **Medical Documents** | `/medical-documents` | Allowed (All Docs) | Allowed (Facility Docs) | Allowed (Upload & View) | Allowed (Read Own Docs) | **BLOCKED** | Guard: `RoleRoute(['super_admin', 'hospital_admin', 'doctor', 'patient'])`. Upload restricted to clinical staff. |
| **Medical Imaging** | `/medical-imaging` | Allowed (All Studies) | Allowed (Facility Studies) | Allowed (View & Diagnose) | Allowed (Read Own Studies) | **BLOCKED** | Guard: `RoleRoute(['super_admin', 'hospital_admin', 'doctor', 'patient'])`. Image upload restricted to clinicians. |
| **HL7/FHIR Integration Engine** | `/integration` | Allowed (All Connectors) | Allowed (Facility Connectors) | **BLOCKED** | **BLOCKED** | **BLOCKED** | Guard: `RoleRoute(['super_admin', 'hospital_admin'])`. |
| **Clinical AI Decision Support** | `/ai` | Allowed (Evaluation) | Allowed (Auditing) | Allowed (Clinical Inferences) | **BLOCKED** | **BLOCKED** | Guard: `RoleRoute(['super_admin', 'hospital_admin', 'doctor'])`. Direct access returns HTTP 403 Forbidden. |
| **Clinical Research Cohorts** | `/research` | Allowed (Governance) | **BLOCKED** | **BLOCKED** | **BLOCKED** | Allowed (Export Cohorts) | Guard: `RoleRoute(['super_admin', 'researcher'])`. Clinicians, hospital admins, and patients are blocked. |
| **Security & RBAC Controls** | `/security` | Allowed (Platform RBAC) | Allowed (Facility Users) | **BLOCKED** | **BLOCKED** | **BLOCKED** | Guard: `RoleRoute(['super_admin', 'hospital_admin'])`. Hospital admins restricted to facility staff. |
| **Audit Logs** | `/audit-logs` | Allowed (Full System Audit) | Allowed (Facility Audit) | **BLOCKED** | **BLOCKED** | Allowed (Own Research Audit) | Guard: `RoleRoute(['super_admin', 'hospital_admin', 'researcher'])`. |
| **Account Settings** | `/settings` | Allowed | Allowed | Allowed | Allowed | Allowed | All authenticated users can manage profile and MFA settings. |

---

## 3. Backend Enforcement Architecture

### A. RBAC & ABAC Verification Helper (`backend/app/security/rbac.py`)
- Unwraps `AuthenticatedUserProxy` using `raw_user = getattr(user, "_user", user)`.
- Validates role flags: `is_super_admin()`, `is_hospital_admin()`, `is_doctor()`, `is_patient()`, `is_researcher()`.
- ABAC Patient Scoping: `verify_patient_access(user, patient_id, db)`:
  - Super Admin: Granted.
  - Hospital Admin: Granted if `patient.hospital_id == user.hospital_id`.
  - Doctor: Granted if patient belongs to doctor's hospital or has an active encounter/appointment.
  - Patient: Granted strictly if `user.patient_id == patient_id`.
  - Others: HTTP 403 Forbidden.

### B. Scheduling Conflict Prevention (`backend/app/api/v1/endpoints/appointments.py`)
- Automatically validates overlapping appointments when booking or rescheduling:
  - If a doctor is specified, checks existing non-cancelled appointments where:
    `scheduled_start < new_end` AND `scheduled_end > new_start`.
  - Collision results in immediate `HTTP 409 Conflict: Doctor has an existing appointment during the requested time window`.

### C. Clinical AI Protection (`backend/app/api/v1/endpoints/prediction.py`)
- All endpoints (`/predict/diabetes`, `/predict/heart`, `/predict/liver`, `/predict/kidney`, `/predict/image`) enforce `_enforce_clinical_prediction_role()`:
  - If `is_patient(user)` or `is_researcher(user)`: raises `HTTP 403 Forbidden`.
  - Patient-specific inferences verify patient access relationships.

### D. Research Safe Harbor Gateway (`backend/app/api/v1/endpoints/research.py`)
- Endpoints (`/research/domains`, `/research/datasets/preview`, `/research/datasets/export`) enforce `_enforce_research_role()`:
  - Restricted strictly to `is_researcher()` or `is_super_admin()`.
  - Clinicians and patients are denied with `HTTP 403 Forbidden`.
  - Exported data strips direct identifiers and assigns stable HMAC-SHA256 pseudonyms.
