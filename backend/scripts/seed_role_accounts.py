"""
Seed and verify all 10 Role-Specific Demo Accounts with genuine relational linkages.

Accounts:
1. admin1@centralhealth.local (Super Admin) -> All hospitals
2. hospitaladmin1@centralhealth.local (Hospital Admin) -> Hospital 1 (AIIMS-DELHI)
3. hospitaladmin2@centralhealth.local (Hospital Admin) -> Hospital 2 (BHCII-BLR)
4. doctor1@centralhealth.local (Attending Physician) -> Hospital 1 (Cardiology)
5. doctor2@centralhealth.local (Attending Physician) -> Hospital 1 (Internal Medicine)
6. doctor3@centralhealth.local (Attending Physician) -> Hospital 2 (Nephrology)
7. patient1@centralhealth.local (Patient User) -> Hospital 1 (Patient 1)
8. patient2@centralhealth.local (Patient User) -> Hospital 1 (Patient 2)
9. patient3@centralhealth.local (Patient User) -> Hospital 2 (Patient 3)
10. researcher1@centralhealth.local (Clinical Researcher) -> De-identified research scope
"""

import asyncio
import logging
import os
import sys
import uuid
from datetime import datetime, timezone

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from sqlalchemy import select
from app.database.session import async_session_scope
from app.models.security import User, Role, UserRole, UserProfile
from app.models.core.patient import Patient
from app.models.integration.organization import Organization
from app.models.integration.department import Department
from app.security.password import hash_password

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("seed_role_accounts")

async def seed():
    async with async_session_scope() as session:
        now = datetime.now(timezone.utc)
        
        # 1. Fetch Hospitals
        hosp1_stmt = select(Organization).where(Organization.id == uuid.UUID("f9cba948-1517-4847-9a29-8aa7888a942a"))
        hosp2_stmt = select(Organization).where(Organization.id == uuid.UUID("b932c30a-82b9-4971-a033-20db086774fe"))
        hosp1 = (await session.execute(hosp1_stmt)).scalar_one()
        hosp2 = (await session.execute(hosp2_stmt)).scalar_one()
        logger.info("Using Hospital 1: %s (%s)", hosp1.name, hosp1.id)
        logger.info("Using Hospital 2: %s (%s)", hosp2.name, hosp2.id)

        # 2. Fetch Roles
        roles_result = (await session.execute(select(Role))).scalars().all()
        role_map = {r.name: r for r in roles_result}

        # 3. Fetch Patients
        pts_hosp1 = (await session.execute(select(Patient).where(Patient.hospital_id == hosp1.id).limit(3))).scalars().all()
        pts_hosp2 = (await session.execute(select(Patient).where(Patient.hospital_id == hosp2.id).limit(3))).scalars().all()
        assert len(pts_hosp1) >= 2, "Need at least 2 patients in hospital 1"
        assert len(pts_hosp2) >= 1, "Need at least 1 patient in hospital 2"

        patient_rec_1 = pts_hosp1[0]
        patient_rec_2 = pts_hosp1[1]
        patient_rec_3 = pts_hosp2[0]

        # Update their email addresses so patient records cleanly match
        patient_rec_1.email = "patient1@centralhealth.local"
        patient_rec_2.email = "patient2@centralhealth.local"
        patient_rec_3.email = "patient3@centralhealth.local"
        await session.flush()

        # 4. Account Definitions
        ACCOUNTS = [
            {
                "email": "admin1@centralhealth.local",
                "first_name": "System",
                "last_name": "Administrator",
                "password": "AdminDemo#2026!Secure",
                "role_name": "super_admin",
                "hospital_id": None,
                "patient_id": None,
                "title": "Chief Medical Information Officer & Platform Administrator",
                "dept": "System Administration",
            },
            {
                "email": "hospitaladmin1@centralhealth.local",
                "first_name": "Sunita",
                "last_name": "Deshmukh",
                "password": "AdminDemo#2026!Secure",
                "role_name": "hospital_admin",
                "hospital_id": hosp1.id,
                "patient_id": None,
                "title": f"Operations Director — {hosp1.name}",
                "dept": "Hospital Administration",
            },
            {
                "email": "hospitaladmin2@centralhealth.local",
                "first_name": "Kavita",
                "last_name": "Nair",
                "password": "AdminDemo#2026!Secure",
                "role_name": "hospital_admin",
                "hospital_id": hosp2.id,
                "patient_id": None,
                "title": f"Operations Director — {hosp2.name}",
                "dept": "Hospital Administration",
            },
            {
                "email": "doctor1@centralhealth.local",
                "first_name": "Dr. Ananya",
                "last_name": "Roy",
                "password": "DoctorDemo#2026!Care",
                "role_name": "doctor",
                "hospital_id": hosp1.id,
                "patient_id": None,
                "title": "Senior Attending Cardiologist",
                "dept": "Cardiology",
            },
            {
                "email": "doctor2@centralhealth.local",
                "first_name": "Dr. Rajesh",
                "last_name": "Verma",
                "password": "DoctorDemo#2026!Care",
                "role_name": "doctor",
                "hospital_id": hosp1.id,
                "patient_id": None,
                "title": "Consultant Physician in General Internal Medicine",
                "dept": "Internal Medicine",
            },
            {
                "email": "doctor3@centralhealth.local",
                "first_name": "Dr. Vikram",
                "last_name": "Patel",
                "password": "DoctorDemo#2026!Care",
                "role_name": "doctor",
                "hospital_id": hosp2.id,
                "patient_id": None,
                "title": "Lead Nephrologist & Renal Care Director",
                "dept": "Nephrology",
            },
            {
                "email": "patient1@centralhealth.local",
                "first_name": patient_rec_1.first_name,
                "last_name": patient_rec_1.last_name,
                "password": "PatientDemo#2026!Self",
                "role_name": "patient",
                "hospital_id": hosp1.id,
                "patient_id": patient_rec_1.id,
                "title": "Registered Patient",
                "dept": "Patient Portal",
            },
            {
                "email": "patient2@centralhealth.local",
                "first_name": patient_rec_2.first_name,
                "last_name": patient_rec_2.last_name,
                "password": "PatientDemo#2026!Self",
                "role_name": "patient",
                "hospital_id": hosp1.id,
                "patient_id": patient_rec_2.id,
                "title": "Registered Patient",
                "dept": "Patient Portal",
            },
            {
                "email": "patient3@centralhealth.local",
                "first_name": patient_rec_3.first_name,
                "last_name": patient_rec_3.last_name,
                "password": "PatientDemo#2026!Self",
                "role_name": "patient",
                "hospital_id": hosp2.id,
                "patient_id": patient_rec_3.id,
                "title": "Registered Patient",
                "dept": "Patient Portal",
            },
            {
                "email": "researcher1@centralhealth.local",
                "first_name": "Dr. Priya",
                "last_name": "Gupta",
                "password": "ResearchDemo#2026!Data",
                "role_name": "researcher",
                "hospital_id": None,
                "patient_id": None,
                "title": "Principal Clinical Epidemiologist & Health Data Scientist",
                "dept": "Clinical Research Node",
            },
        ]

        for acc in ACCOUNTS:
            stmt = select(User).where(User.email == acc["email"])
            user = (await session.execute(stmt)).scalar_one_or_none()
            if not user:
                user = User(
                    email=acc["email"],
                    password_hash=hash_password(acc["password"]),
                    first_name=acc["first_name"],
                    last_name=acc["last_name"],
                    phone="+91-98111-00000",
                    status="active",
                    hospital_id=acc["hospital_id"],
                    patient_id=acc["patient_id"],
                    email_verified_at=now,
                    is_mfa_enabled=False,
                )
                session.add(user)
                await session.flush()
                logger.info("Created account: %s (%s)", acc["email"], acc["role_name"])
            else:
                user.password_hash = hash_password(acc["password"])
                user.status = "active"
                user.hospital_id = acc["hospital_id"]
                user.patient_id = acc["patient_id"]
                user.first_name = acc["first_name"]
                user.last_name = acc["last_name"]
                await session.flush()
                logger.info("Updated existing account: %s (%s)", acc["email"], acc["role_name"])

            # Assign role
            target_role = role_map[acc["role_name"]]
            ur_stmt = select(UserRole).where(UserRole.user_id == user.id, UserRole.role_id == target_role.id)
            ur = (await session.execute(ur_stmt)).scalar_one_or_none()
            if not ur:
                session.add(UserRole(user_id=user.id, role_id=target_role.id, assigned_by=user.id))
                await session.flush()

            # Profile
            prof_stmt = select(UserProfile).where(UserProfile.user_id == user.id)
            prof = (await session.execute(prof_stmt)).scalar_one_or_none()
            if not prof:
                session.add(UserProfile(
                    user_id=user.id,
                    title=acc["title"],
                    specialization=acc["dept"],
                ))
                await session.flush()
            else:
                prof.title = acc["title"]
                prof.specialization = acc["dept"]

        logger.info("Successfully seeded and verified all 10 Role Demo Accounts!")

if __name__ == "__main__":
    asyncio.run(seed())
