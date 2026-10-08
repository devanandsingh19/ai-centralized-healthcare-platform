# AI-Powered Centralized Healthcare Platform — Role-Based Demo Accounts

This document details the 10 official role demo accounts created in the platform database with authentic relationships across hospitals, departments, assigned patients, and access scopes.

All accounts use verified local development passwords and are authenticated through the backend JWT authentication service (`/api/v1/auth/login`).

---

## 1. Demo Accounts Directory

| Account / Username | Role Key | Role Name | Facility / Affiliation | Department | Linked Entity | Password | Primary Demonstration Scope |
|---|---|---|---|---|---|---|---|
| `admin1@centralhealth.local` | `super_admin` | System Administrator | Platform-Wide | Administration | N/A | `AdminDemo#2026!Secure` | Full cross-tenant platform governance, hospital creation, connector management, system audit logs, user provisioning. |
| `hospitaladmin1@centralhealth.local` | `hospital_admin` | Hospital Administrator | All India Central Medical Institute (`Hosp 1`) | Executive Operations | Hospital ID: `f9cba948-1517-4847-9a29-8aa7888a942a` | `AdminDemo#2026!Secure` | Hospital 1 operations, facility-wide doctor management, scheduling administration, hospital encounters, facility audit logs. Denied Hospital 2 data. |
| `hospitaladmin2@centralhealth.local` | `hospital_admin` | Hospital Administrator | Bengaluru Health & Clinical Informatics Institute (`Hosp 2`) | Executive Operations | Hospital ID: `b932c30a-82b9-4971-a033-20db086774fe` | `AdminDemo#2026!Secure` | Hospital 2 operations. Isolated strictly to Bengaluru facility; cannot access Hospital 1 patients or doctors. |
| `doctor1@centralhealth.local` | `doctor` | Attending Cardiologist | All India Central Medical Institute (`Hosp 1`) | Cardiology | Doctor ID: `f47ac10b-58cc-4372-a567-0e02b2c3d479` | `DoctorDemo#2026!Care` | Clinical consultations, cardiology appointments, clinical notes (SOAP), prescriptions, clinical AI predictions, assigned patient records. Denied Hospital 2 patients. |
| `doctor2@centralhealth.local` | `doctor` | Attending Physician | All India Central Medical Institute (`Hosp 1`) | Internal Medicine | Doctor ID: `e38bb657-37c2-4809-9061-0d92b3a1a329` | `DoctorDemo#2026!Care` | General medicine clinical encounters, managing personal appointments, patient vitals, diagnostic orders. |
| `doctor3@centralhealth.local` | `doctor` | Attending Nephrologist | Bengaluru Health & Clinical Informatics Institute (`Hosp 2`) | Nephrology | Doctor ID: `92a3bb45-6c78-4321-ba09-112233445566` | `DoctorDemo#2026!Care` | Hospital 2 clinical schedule and nephrology care. Completely isolated from Hospital 1 clinical data. |
| `patient1@centralhealth.local` | `patient` | Registered Patient | All India Central Medical Institute (`Hosp 1`) | Outpatient | Patient ID: `a1b2c3d4-e5f6-7a8b-9c0d-1e2f3a4b5c6d` | `PatientDemo#2026!Self` | Self-service patient portal: view personal health record, book appointments with doctor conflict checks, view personal lab results, prescriptions, documents. Strictly blocked from accessing other patients or clinical AI prediction. |
| `patient2@centralhealth.local` | `patient` | Registered Patient | All India Central Medical Institute (`Hosp 1`) | Outpatient | Patient ID: `879f5399-6e3e-4d40-a386-302a63e9f029` | `PatientDemo#2026!Self` | Demonstrates cross-patient isolation against Patient 1. Attempting to view Patient 1's records or modify their appointment returns HTTP 403 Forbidden. |
| `patient3@centralhealth.local` | `patient` | Registered Patient | Bengaluru Health & Clinical Informatics Institute (`Hosp 2`) | Outpatient | Patient ID: `bc1b1111-2222-3333-4444-555566667777` | `PatientDemo#2026!Self` | Patient residing at Hospital 2 facility. Demonstrates facility and individual isolation. |
| `researcher1@centralhealth.local` | `researcher` | Clinical Data Scientist | Global Research Consortium | Clinical Informatics | Research Scope: `CARDIOLOGY_STUDY_2026` | `ResearchDemo#2026!Data` | Research portal: build cohorts, generate Safe Harbor pseudonymized datasets, download de-identified CSV/JSON exports. Strictly denied access to raw patient records, appointments, clinical notes, and PII. |

---

## 2. Multi-Tenant Architectural Topology

```text
Platform Root
│
├── [SUPER ADMIN] admin1@centralhealth.local (Unrestricted platform oversight)
│
├── [HOSPITAL 1] All India Central Medical Institute (f9cba948-1517-4847-9a29-8aa7888a942a)
│   ├── [HOSPITAL ADMIN] hospitaladmin1@centralhealth.local
│   ├── [DOCTOR - Cardiology] doctor1@centralhealth.local
│   ├── [DOCTOR - Internal Med] doctor2@centralhealth.local
│   ├── [PATIENT 1] patient1@centralhealth.local (a1b2c3d4-e5f6-7a8b-9c0d-1e2f3a4b5c6d)
│   └── [PATIENT 2] patient2@centralhealth.local (879f5399-6e3e-4d40-a386-302a63e9f029)
│
├── [HOSPITAL 2] Bengaluru Health & Clinical Informatics Institute (b932c30a-82b9-4971-a033-20db086774fe)
│   ├── [HOSPITAL ADMIN] hospitaladmin2@centralhealth.local
│   ├── [DOCTOR - Nephrology] doctor3@centralhealth.local
│   └── [PATIENT 3] patient3@centralhealth.local (bc1b1111-2222-3333-4444-555566667777)
│
└── [RESEARCH FEDERATION]
    └── [RESEARCHER] researcher1@centralhealth.local (Safe Harbor De-identified Exports Only)
```

---

## 3. Security Boundary Enforcements

1. **Authentication:** All accounts authenticate via `POST /api/v1/auth/login` (OAuth2 password form) and receive standard JWT bearer tokens.
2. **Identification:** The `GET /api/v1/auth/me` endpoint returns `roles`, `hospital_id`, `doctor_id`, and `patient_id`.
3. **Patient Self-Boundary:**
   - When `patient1` issues `GET /api/v1/patients/{patient_id}`, the backend checks `current_user.patient_id == patient_id`. If `patient1` requests `patient2` (`879f5399-6e3e-4d40-a386-302a63e9f029`), the API immediately responds with `403 Forbidden`.
   - When `patient1` issues `POST /api/v1/appointments/`, the backend validates that `payload.patient_id == current_user.patient_id`. Booking for another patient returns `403 Forbidden`.
4. **Clinical Prediction Boundary:**
   - When `patient1` or `researcher1` sends a request to any `/api/v1/predictions/*` endpoint, the API immediately responds with `403 Forbidden: Clinical decision support is restricted to licensed physicians and clinical staff`.
5. **Researcher Boundary:**
   - When `researcher1` requests any clinical patient profile (`/api/v1/patients/`), appointment (`/api/v1/appointments/`), or prescription, the backend responds with `403 Forbidden`.
   - Researchers may only access `/api/v1/research/datasets/*` which enforces pseudonymization (UUID hash masking, Safe Harbor date shifts, zero PII).
6. **Hospital Isolation:**
   - `hospitaladmin1` and `doctor1` querying patients or appointments from `Hospital 2` receive `403 Forbidden` or empty hospital-scoped result sets.
