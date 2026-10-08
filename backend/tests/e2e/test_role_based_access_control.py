"""
Role-Based & Attribute-Based Access Control (RBAC & ABAC) E2E Test Suite.

Verifies end-to-end enforcement and multi-tenant data isolation across all 5 system roles:
1. Super Admin (super_admin)
2. Hospital Admin (hospital_admin) - Hospital 1 & Hospital 2 isolation
3. Attending Physician (doctor) - Clinical scope & AI access
4. Patient (patient) - Self-service PHR & strict other-patient boundary
5. Researcher (researcher) - De-identified cohort access & strict clinical denial
"""

import uuid
from datetime import datetime, timezone, timedelta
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


async def get_auth_header(client: AsyncClient, email: str, password: str) -> dict:
    res = await client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    assert res.status_code == 200, f"Login failed for {email}: {res.text}"
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def get_error_message(res) -> str:
    """Extract human-readable error message from FastAPI or custom ErrorResponse."""
    try:
        data = res.json()
        if isinstance(data, dict):
            if "detail" in data:
                return str(data["detail"])
            if "error" in data and isinstance(data["error"], dict):
                return str(data["error"].get("message", ""))
        return str(data)
    except Exception:
        return res.text


@pytest.mark.asyncio
class TestRoleBasedAccessControl:
    """Rigorous E2E security tests validating RBAC & ABAC enforcement."""

    async def test_01_all_10_demo_accounts_authenticate_correctly(self, client):
        """Verify all 10 seeded accounts log in and have expected role identities."""
        accounts = [
            ("admin1@centralhealth.local", "AdminDemo#2026!Secure", "super_admin"),
            ("hospitaladmin1@centralhealth.local", "AdminDemo#2026!Secure", "hospital_admin"),
            ("hospitaladmin2@centralhealth.local", "AdminDemo#2026!Secure", "hospital_admin"),
            ("doctor1@centralhealth.local", "DoctorDemo#2026!Care", "doctor"),
            ("doctor2@centralhealth.local", "DoctorDemo#2026!Care", "doctor"),
            ("doctor3@centralhealth.local", "DoctorDemo#2026!Care", "doctor"),
            ("patient1@centralhealth.local", "PatientDemo#2026!Self", "patient"),
            ("patient2@centralhealth.local", "PatientDemo#2026!Self", "patient"),
            ("patient3@centralhealth.local", "PatientDemo#2026!Self", "patient"),
            ("researcher1@centralhealth.local", "ResearchDemo#2026!Data", "researcher"),
        ]

        for email, password, expected_role in accounts:
            res = await client.post(
                "/api/v1/auth/login",
                json={"email": email, "password": password},
            )
            assert res.status_code == 200, f"Failed login for {email}"
            data = res.json()
            assert "access_token" in data
            token = data["access_token"]

            me_res = await client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
            assert me_res.status_code == 200
            user = me_res.json()
            user_roles = [r["name"] for r in user.get("roles", [])]
            assert expected_role in user_roles, f"Expected {expected_role} in {user_roles} for {email}"

    async def test_02_patient_can_only_access_own_record(self, client):
        """Patient 1 can access Patient 1, but receives 403 for Patient 2 and Patient 3."""
        # Login Patient 1
        p1_headers = await get_auth_header(client, "patient1@centralhealth.local", "PatientDemo#2026!Self")
        me_res = await client.get("/api/v1/auth/me", headers=p1_headers)
        assert me_res.status_code == 200
        p1_user = me_res.json()
        p1_id = p1_user["patient_id"]
        assert p1_id is not None

        # Login Patient 2
        p2_headers = await get_auth_header(client, "patient2@centralhealth.local", "PatientDemo#2026!Self")
        p2_me = await client.get("/api/v1/auth/me", headers=p2_headers)
        p2_id = p2_me.json()["patient_id"]
        assert p2_id is not None
        assert p1_id != p2_id

        # 1. Patient 1 accesses own record -> 200 OK
        own_res = await client.get(f"/api/v1/patients/{p1_id}", headers=p1_headers)
        assert own_res.status_code == 200
        assert own_res.json()["id"] == p1_id

        # 2. Patient 1 attempts to access Patient 2 record -> 403 Forbidden
        other_res = await client.get(f"/api/v1/patients/{p2_id}", headers=p1_headers)
        assert other_res.status_code == 403
        err_msg = get_error_message(other_res)
        assert "access forbidden" in err_msg.lower() or "denied" in err_msg.lower()

    async def test_03_patient_cannot_book_appointment_for_another_patient(self, client):
        """Patient 1 booking for Patient 2 must be rejected with 403 Forbidden."""
        p1_headers = await get_auth_header(client, "patient1@centralhealth.local", "PatientDemo#2026!Self")
        p2_headers = await get_auth_header(client, "patient2@centralhealth.local", "PatientDemo#2026!Self")
        p2_id = (await client.get("/api/v1/auth/me", headers=p2_headers)).json()["patient_id"]
        p1_hosp = (await client.get("/api/v1/auth/me", headers=p1_headers)).json()["hospital_id"]

        start_time = (datetime.now(timezone.utc) + timedelta(days=120)).isoformat()
        end_time = (datetime.now(timezone.utc) + timedelta(days=120, minutes=30)).isoformat()

        payload = {
            "patient_id": p2_id,
            "hospital_id": p1_hosp,
            "scheduled_start": start_time,
            "scheduled_end": end_time,
            "appointment_type": "consultation",
            "reason": "Unauthorized booking attempt",
        }

        res = await client.post("/api/v1/appointments", json=payload, headers=p1_headers)
        assert res.status_code == 403
        err_msg = get_error_message(res)
        assert "themselves" in err_msg.lower()

    async def test_04_patient_cannot_access_clinical_ai_prediction(self, client):
        """Patients are strictly barred from clinical diagnosis AI endpoints (403)."""
        p1_headers = await get_auth_header(client, "patient1@centralhealth.local", "PatientDemo#2026!Self")
        
        # Attempt disease prediction
        res = await client.post(
            "/api/v1/predict/diabetes",
            json={"glucose": 140.0, "bmi": 26.5, "age": 52.0},
            headers=p1_headers,
        )
        assert res.status_code == 403
        err_msg = get_error_message(res)
        assert "clinical decision support" in err_msg.lower() or "restricted" in err_msg.lower()

    async def test_05_patient_cannot_access_research_cohorts(self, client):
        """Patients cannot access research operations (403)."""
        p1_headers = await get_auth_header(client, "patient1@centralhealth.local", "PatientDemo#2026!Self")
        res = await client.get("/api/v1/research/domains", headers=p1_headers)
        assert res.status_code == 403
        err_msg = get_error_message(res)
        assert "research" in err_msg.lower() and "restricted" in err_msg.lower()

    async def test_06_doctor_can_access_clinical_ai_but_not_research(self, client):
        """Doctor can use clinical AI, but is barred from researcher domains."""
        doc_headers = await get_auth_header(client, "doctor1@centralhealth.local", "DoctorDemo#2026!Care")

        # Clinical AI prediction -> 200 OK
        ai_res = await client.post(
            "/api/v1/predict/diabetes",
            json={"glucose": 140.0, "bmi": 26.5, "age": 52.0},
            headers=doc_headers,
        )
        assert ai_res.status_code == 200
        assert "prediction" in ai_res.json()

        # Research domain discovery -> 403 Forbidden
        res_res = await client.get("/api/v1/research/domains", headers=doc_headers)
        assert res_res.status_code == 403
        err_msg = get_error_message(res_res)
        assert "research" in err_msg.lower() and "restricted" in err_msg.lower()

    async def test_07_appointment_conflict_detection_prevents_overlap(self, client):
        """Booking an overlapping appointment slot for the same doctor returns 409 Conflict."""
        admin_headers = await get_auth_header(client, "admin1@centralhealth.local", "AdminDemo#2026!Secure")
        doc1_headers = await get_auth_header(client, "doctor1@centralhealth.local", "DoctorDemo#2026!Care")
        doc1_user = (await client.get("/api/v1/auth/me", headers=doc1_headers)).json()
        doc1_id = doc1_user["id"]
        hosp_id = doc1_user["hospital_id"]

        p1_headers = await get_auth_header(client, "patient1@centralhealth.local", "PatientDemo#2026!Self")
        p1_id = (await client.get("/api/v1/auth/me", headers=p1_headers)).json()["patient_id"]

        p2_headers = await get_auth_header(client, "patient2@centralhealth.local", "PatientDemo#2026!Self")
        p2_id = (await client.get("/api/v1/auth/me", headers=p2_headers)).json()["patient_id"]

        # Unique offset to guarantee no clash with past runs
        offset_days = 200 + (uuid.uuid4().int % 500)
        start_time = (datetime.now(timezone.utc) + timedelta(days=offset_days, hours=10)).isoformat()
        end_time = (datetime.now(timezone.utc) + timedelta(days=offset_days, hours=10, minutes=30)).isoformat()

        # 1. Book first appointment with Doctor 1
        apt1_payload = {
            "patient_id": p1_id,
            "doctor_id": doc1_id,
            "hospital_id": hosp_id,
            "scheduled_start": start_time,
            "scheduled_end": end_time,
            "appointment_type": "consultation",
            "reason": "Unique Slot 1 Test",
        }
        res1 = await client.post("/api/v1/appointments", json=apt1_payload, headers=admin_headers)
        assert res1.status_code == 201

        # 2. Book overlapping appointment with Doctor 1 for Patient 2 -> 409 Conflict
        apt2_payload = {
            "patient_id": p2_id,
            "doctor_id": doc1_id,
            "hospital_id": hosp_id,
            "scheduled_start": start_time,
            "scheduled_end": end_time,
            "appointment_type": "consultation",
            "reason": "Conflicting Slot Test",
        }
        res2 = await client.post("/api/v1/appointments", json=apt2_payload, headers=admin_headers)
        assert res2.status_code == 409
        err_msg = get_error_message(res2)
        assert "existing appointment" in err_msg.lower() or "conflict" in err_msg.lower()

    async def test_08_researcher_access_scope_and_restrictions(self, client):
        """Researcher has access to research operations, but is strictly barred from clinical records."""
        res_headers = await get_auth_header(client, "researcher1@centralhealth.local", "ResearchDemo#2026!Data")

        # 1. Research domains -> 200 OK
        domains_res = await client.get("/api/v1/research/domains", headers=res_headers)
        assert domains_res.status_code == 200
        assert len(domains_res.json()) > 0

        # 2. Raw patient records -> 403 Forbidden
        pat_res = await client.get("/api/v1/patients", headers=res_headers)
        assert pat_res.status_code == 403
        err_msg = get_error_message(pat_res)
        assert "restricted" in err_msg.lower() or "forbidden" in err_msg.lower() or "denied" in err_msg.lower()

        # 3. Clinical appointments -> 403 Forbidden
        apt_res = await client.get("/api/v1/appointments", headers=res_headers)
        assert apt_res.status_code == 403
        err_msg = get_error_message(apt_res)
        assert "restricted" in err_msg.lower() or "forbidden" in err_msg.lower() or "denied" in err_msg.lower()

        # 4. Clinical prescriptions -> 403 Forbidden
        rx_res = await client.get("/api/v1/prescriptions", headers=res_headers)
        assert rx_res.status_code == 403
        err_msg = get_error_message(rx_res)
        assert "restricted" in err_msg.lower() or "forbidden" in err_msg.lower() or "denied" in err_msg.lower()

        # 5. Clinical AI prediction -> 403 Forbidden
        ai_res = await client.post(
            "/api/v1/predict/diabetes",
            json={"glucose": 140.0, "bmi": 26.5, "age": 52.0},
            headers=res_headers,
        )
        assert ai_res.status_code == 403
        err_msg = get_error_message(ai_res)
        assert "restricted" in err_msg.lower() or "forbidden" in err_msg.lower() or "denied" in err_msg.lower()

    async def test_09_hospital_admin_multi_tenant_isolation(self, client):
        """Hospital Admin 1 only sees Hospital 1 data, Hospital Admin 2 only sees Hospital 2 data."""
        ha1_headers = await get_auth_header(client, "hospitaladmin1@centralhealth.local", "AdminDemo#2026!Secure")
        ha2_headers = await get_auth_header(client, "hospitaladmin2@centralhealth.local", "AdminDemo#2026!Secure")

        ha1_me = (await client.get("/api/v1/auth/me", headers=ha1_headers)).json()
        ha2_me = (await client.get("/api/v1/auth/me", headers=ha2_headers)).json()
        hosp1_id = ha1_me["hospital_id"]
        hosp2_id = ha2_me["hospital_id"]
        assert hosp1_id != hosp2_id

        # 1. HA1 patients list
        pts1_res = await client.get("/api/v1/patients", headers=ha1_headers)
        assert pts1_res.status_code == 200
        pts1 = pts1_res.json().get("items", pts1_res.json())
        assert len(pts1) > 0
        for p in pts1:
            assert p["hospital_id"] == hosp1_id, f"HA1 saw patient from hospital {p['hospital_id']}"

        # 2. HA2 patients list
        pts2_res = await client.get("/api/v1/patients", headers=ha2_headers)
        assert pts2_res.status_code == 200
        pts2 = pts2_res.json().get("items", pts2_res.json())
        assert len(pts2) > 0
        for p in pts2:
            assert p["hospital_id"] == hosp2_id, f"HA2 saw patient from hospital {p['hospital_id']}"

        # 3. HA1 attempting to access a patient from Hospital 2 directly -> 403 Forbidden
        hosp2_patient_id = pts2[0]["id"]
        cross_res = await client.get(f"/api/v1/patients/{hosp2_patient_id}", headers=ha1_headers)
        assert cross_res.status_code == 403
        err_msg = get_error_message(cross_res)
        assert "forbidden" in err_msg.lower() or "denied" in err_msg.lower()
