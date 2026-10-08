# Role-Based Access Control & Feature Implementation Audit

**Platform:** AI-Powered Centralized Healthcare Platform  
**Audit Date:** October 2026  
**Auditor:** Core Engineering & Security Team  
**Objective:** Comprehensive audit of multi-role isolation, API permissions, frontend routing, clinical workflows, and demo feature boundaries.

---

## 1. Executive Summary

A thorough architectural and functional audit of the entire codebase revealed a fundamental deficit in the platform's multi-tenancy and authorization layer:

> **Core Finding:** While robust JWT authentication and granular permission definitions existed in the abstract (`DEFAULT_PERMISSIONS`), runtime endpoints predominantly checked only coarse permissions without scoping to the requesting user's identity, role, hospital assignment, or patient relationship. In the frontend, all roles were directed to a single generic dashboard (`/`) and presented identical sidebar navigation options.

To transform this academic prototype into an authentic enterprise-grade system, role-based access control (RBAC) and resource-based access control (ABAC) must be enforced simultaneously at the database, REST API, and user interface layers.

---

## 2. Identified Vulnerabilities & Deficiencies

### A. Frontend Deficiencies
1. **Universal Landing & Navigation**:
   - `AuthContext.tsx` previously collapsed roles into broad display strings (`Administrator`, `Physician`, `Auditor`), failing to distinguish `super_admin`, `hospital_admin`, `doctor`, `patient`, and `researcher`.
   - `Sidebar.tsx` rendered a single, static list of 15 navigation links to every user regardless of role.
   - Upon login, every user was navigated unconditionally to `/`, rendering the same `Dashboard.tsx` with clinician metrics.
2. **Missing Role-Specific Experiences**:
   - **Patient Portal**: Patients had no self-service interface to view their personal health timeline, upcoming appointments, lab results, and active prescriptions.
   - **Hospital Admin Operations**: Hospital administrators lacked a focused operational dashboard displaying facility-level doctor rosters, bed allocations, and connector health.
   - **Researcher Isolation**: Researchers were exposed to clinical routes (Patients, Medical Records, Prescriptions) that violate healthcare data governance.
3. **Unrestricted Feature Access**:
   - Patients could navigate to `/ai` and run clinical diagnostic models on arbitrary parameters without clinician supervision.
   - Patients could view `/hospitals`, `/doctors`, and system `/security` configurations.

---

### B. Backend API & Resource-Level Scoping Deficiencies
1. **Patient Data Isolation Failure**:
   - `GET /api/v1/patients/{patient_id}` checked only `RequirePermission("patient", "read")`. A logged-in patient could modify the UUID in the URL to inspect any other patient's records across any hospital.
   - `GET /api/v1/patients/` returned an unrestricted list of all 250 patients across all hospital nodes to any user with read permission.
2. **Appointment Workflow & Conflict Handling**:
   - `GET /api/v1/appointments/` returned all appointments platform-wide without filtering by the caller's role (doctor schedule vs patient visits vs hospital scope).
   - `POST /api/v1/appointments/` did not verify whether a patient caller was booking for themselves or arbitrarily scheduling visits for unrelated third parties.
   - No temporal conflict detection existed: multiple appointments could be scheduled with the same doctor at identical start/end times.
   - Status transitions lacked state machine enforcement (e.g. patients could mark appointments as `completed`).
3. **Hospital Isolation Deficit**:
   - Hospital administrators from Hospital A could view, query, and modify patient and staff records belonging to Hospital B.
4. **Researcher API Exposure**:
   - Gaps in permission bindings allowed researchers to theoretically call clinical CRUD routes instead of being strictly confined to anonymized cohort endpoints (`/research/*`).
5. **AI Prediction Authorization**:
   - Tabular and imaging prediction endpoints (`/prediction/tabular/*`, `/prediction/imaging/*`) did not restrict callers to licensed clinicians, allowing self-diagnosis attempts.

---

## 3. Real Application Logic vs Demo / Mock Logic

| Component | Pre-Audit Classification | Finding | Required Remediation |
| :--- | :--- | :--- | :--- |
| **Authentication Service** | Real Logic | Validates Argon2 passwords and issues JWTs, but lacks `patient_id` linkage in user profiles. | Add `patient_id` to `User` model, return in `/auth/me`. |
| **RBAC Dependency Layer** | Real Logic | Checks permissions in memory, but lacks resource-level ABAC scoping. | Implement `check_patient_access`, `check_hospital_access`, and role guards. |
| **Appointments Router** | Incomplete Logic | Persists appointments, but lacks conflict checking and caller scoping. | Add double-booking prevention and role-specific query filters. |
| **Frontend Routing** | Demo-like | Single `/` landing for all roles; no role guards on routes. | Implement `RoleRoute` guards and dedicated dashboards. |
| **Sidebar Navigation** | Demo-like | Hardcoded static list shown to all users. | Render dynamic, role-tailored navigation groups. |
| **AI Disease Models** | Real Logic | Real scikit-learn & PyTorch models; needs clinical role gate. | Restrict prediction endpoints to `doctor` and `super_admin`. |
| **Research Safe Harbor** | Real Logic | True de-identification engine; needs strict clinical exclusion. | Ensure researcher tokens receive 403 on all clinical routes. |

---

## 4. Remediation Architecture Plan

```text
                                 [ Incoming Request ]
                                          │
                                 [ JWT Authentication ]
                                          │
                            [ Role & Permission Check ]
                                          │
                      ┌───────────────────┴───────────────────┐
                      ▼                                       ▼
            [ System Operations ]                  [ Clinical / Resource Scope ]
           (super_admin, hospital_admin)              (doctor, patient, researcher)
                      │                                       │
            Is resource in hospital?                Is record owned by caller
            (Hospital Isolation)                    or assigned to clinician?
                      │                                       │
                      └───────────────────┬───────────────────┘
                                          ▼
                             [ Authorized DB Operation ]
```

1. **Role Definition**: Standardize on 5 explicit roles:
   - `super_admin`: Platform-wide administrative authority.
   - `hospital_admin`: Facility-scoped governance (own hospital).
   - `doctor`: Clinical decision-support and care management (own hospital/patients).
   - `patient`: Self-service access strictly bounded to own health record.
   - `researcher`: Population-health queries bounded to Safe Harbor de-identified exports.
2. **Backend Scoping**: Implement resource-level filters on `/patients`, `/appointments`, `/soap-notes`, `/prescriptions`, and `/prediction`.
3. **Frontend Role Experience**:
   - Dedicated landing pages (`/admin`, `/hospital-admin`, `/doctor`, `/patient`, `/research`).
   - Role-specific `Sidebar.tsx`.
   - Patient appointment booking modal with conflict checks.
4. **Automated Verification**: Build API security test suite proving HTTP 403 enforcement across cross-role and cross-tenant boundaries.
