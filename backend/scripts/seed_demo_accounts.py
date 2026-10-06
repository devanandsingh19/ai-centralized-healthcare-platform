"""
Real Demo Accounts and Synthetic Healthcare Data Seeder.

Populates the application database with:
1. System RBAC roles, permissions, and mappings
2. Primary Hospitals & Hospital Departments (Realistic fictional institutions)
3. Fictional Real Demo Accounts for RBAC validation:
   - admin1 (Super Admin)
   - doctor1 (Attending Physician)
   - researcher1 (Clinical Researcher)
   - hospitaladmin1 (Hospital Administrator)
4. Comprehensive, relationally-consistent Synthetic Clinical Data:
   - Patients (Demographics, MPI identifiers, emergency contacts)
   - Clinical Encounters & SOAP notes
   - Diagnoses (ICD-10 categorized)
   - Vital Signs & Observations
   - Laboratory Orders & Results
   - Prescriptions & Medications
   - Medical Documents
   - Imaging Studies
   - Connectors & Sync Jobs
"""

from __future__ import annotations

import asyncio
import logging
import os
import sys
import uuid
from datetime import date, datetime, timedelta, timezone

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.session import async_session_scope
from app.models.core import (
    Diagnosis,
    DocumentCategory,
    Encounter,
    ImagingStudy,
    LabResult,
    LabResultItem,
    LaboratoryOrder,
    LaboratoryTest,
    MasterPatientIndex,
    MedicalDocument,
    Medication,
    Patient,
    PatientAddress,
    PatientContactInfo,
    PatientIdentifier,
    Prescription,
    PrescriptionItem,
    SOAPNote,
    VitalSigns,
)
from app.models.integration import (
    Connector,
    Department,
    Organization,
)
from app.models.security import (
    AuditLog,
    Role,
    User,
    UserProfile,
    UserRole,
)
from app.security.password import hash_password
from app.security.seed import seed_rbac_defaults

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("seed_demo_accounts")

# ── Demo Account Specifications ───────────────────────────────────────────
DEMO_CREDENTIALS = {
    "admin1": {
        "email": "admin1@centralhealth.local",
        "username": "admin1",
        "password": "AdminDemo#2026!Secure",
        "first_name": "Rajesh",
        "last_name": "Sharma",
        "role_name": "super_admin",
        "title": "Chief Medical Information Officer & Platform Administrator",
        "department": "Information Technology",
        "phone": "+91-98100-11223",
    },
    "doctor1": {
        "email": "doctor1@centralhealth.local",
        "username": "doctor1",
        "password": "DoctorDemo#2026!Care",
        "first_name": "Dr. Ananya",
        "last_name": "Roy",
        "role_name": "doctor",
        "title": "Senior Attending Cardiologist & Clinical Lead",
        "department": "Cardiology",
        "phone": "+91-98200-22334",
    },
    "researcher1": {
        "email": "researcher1@centralhealth.local",
        "username": "researcher1",
        "password": "ResearchDemo#2026!Study",
        "first_name": "Dr. Vikram",
        "last_name": "Malhotra",
        "role_name": "researcher",
        "title": "Principal Clinical Epidemiologist",
        "department": "Clinical Research",
        "phone": "+91-98300-33445",
    },
    "hospitaladmin1": {
        "email": "hospitaladmin1@centralhealth.local",
        "username": "hospitaladmin1",
        "password": "HospAdmin#Sync2026!Net",
        "first_name": "Sunita",
        "last_name": "Deshmukh",
        "role_name": "hospital_admin",
        "title": "Director of Hospital Operations & Systems Integration",
        "department": "Hospital Administration",
        "phone": "+91-98400-44556",
    },
}

async def seed_hospitals_and_departments(session: AsyncSession) -> tuple[Organization, Organization]:
    """Seed primary hospitals."""
    now = datetime.now(timezone.utc)
    
    # 1. AIIMS Central Hospital
    stmt1 = select(Organization).where(Organization.code == "AIIMS-DELHI")
    hosp1 = (await session.execute(stmt1)).scalar_one_or_none()
    if not hosp1:
        hosp1 = Organization(
            name="All India Central Medical Institute",
            code="AIIMS-DELHI",
            type="public",
            license_number="HOSP-DEL-2026-001",
            email="admin@aiims-central.health",
            phone="+91-11-26588500",
            address_line_1="Ansari Nagar East, Ring Road",
            city="New Delhi",
            state="Delhi",
            country="India",
            postal_code="110029",
            timezone="Asia/Kolkata",
            onboarding_status="active",
            created_at=now,
            updated_at=now,
        )
        session.add(hosp1)
        await session.flush()
        
        # Add departments
        dept_names = ["Cardiology", "Endocrinology", "Radiology & Imaging", "Emergency & Trauma", "Clinical Pathology", "Pulmonology"]
        for dname in dept_names:
            dept = Department(
                hospital_id=hosp1.id,
                name=dname,
                code=dname[:4].upper(),
                description=f"{dname} multi-speciality department",
                created_at=now,
                updated_at=now,
            )
            session.add(dept)

    # 2. Apollo Indraprastha Hospital
    stmt2 = select(Organization).where(Organization.code == "APOLLO-DELHI")
    hosp2 = (await session.execute(stmt2)).scalar_one_or_none()
    if not hosp2:
        hosp2 = Organization(
            name="Apollo Indraprastha Multi-Speciality Center",
            code="APOLLO-DELHI",
            type="private",
            license_number="HOSP-DEL-2026-002",
            email="contact@apollo-delhi.health",
            phone="+91-11-71791090",
            address_line_1="Sarita Vihar, Delhi Mathura Road",
            city="New Delhi",
            state="Delhi",
            country="India",
            postal_code="110076",
            timezone="Asia/Kolkata",
            onboarding_status="active",
            created_at=now,
            updated_at=now,
        )
        session.add(hosp2)
        await session.flush()
    
    await session.flush()
    return hosp1, hosp2

async def seed_users(session: AsyncSession, hosp1: Organization) -> dict[str, User]:
    """Seed real demo accounts with hashed passwords."""
    now = datetime.now(timezone.utc)
    seeded_users: dict[str, User] = {}

    for key, spec in DEMO_CREDENTIALS.items():
        stmt = select(User).where(User.email == spec["email"])
        user = (await session.execute(stmt)).scalar_one_or_none()
        
        if not user:
            user = User(
                email=spec["email"],
                password_hash=hash_password(spec["password"]),
                first_name=spec["first_name"],
                last_name=spec["last_name"],
                phone=spec["phone"],
                status="active",
                hospital_id=hosp1.id,
                is_mfa_enabled=False,
                email_verified_at=now,
                created_at=now,
                updated_at=now,
            )
            session.add(user)
            await session.flush()

            # Profile
            profile = UserProfile(
                user_id=user.id,
                title=spec["title"],
                specialization="General Medicine" if spec["role_name"] == "doctor" else None,
                created_at=now,
                updated_at=now,
            )
            session.add(profile)

            # Assign Role
            role_stmt = select(Role).where(Role.name == spec["role_name"])
            role = (await session.execute(role_stmt)).scalar_one_or_none()
            if role:
                ur = UserRole(
                    user_id=user.id,
                    role_id=role.id,
                    assigned_by=user.id,
                    created_at=now,
                )
                session.add(ur)

        seeded_users[key] = user

    # Also seed alias account for Dr. Alexandra Vance to preserve existing UI default
    vance_email = "alexandra.vance@central-health.org"
    stmt_vance = select(User).where(User.email == vance_email)
    vance = (await session.execute(stmt_vance)).scalar_one_or_none()
    if not vance:
        vance = User(
            email=vance_email,
            password_hash=hash_password("password123"),
            first_name="Dr. Alexandra",
            last_name="Vance",
            phone="+91-98100-99887",
            status="active",
            hospital_id=hosp1.id,
            is_mfa_enabled=False,
            email_verified_at=now,
            created_at=now,
            updated_at=now,
        )
        session.add(vance)
        await session.flush()
        role_admin = (await session.execute(select(Role).where(Role.name == "super_admin"))).scalar_one_or_none()
        if role_admin:
            session.add(UserRole(user_id=vance.id, role_id=role_admin.id, assigned_by=vance.id, created_at=now))

    await session.flush()
    return seeded_users

async def seed_synthetic_patients_and_clinical_records(
    session: AsyncSession, hosp1: Organization, doctor_user: User
) -> None:
    """Seed synthetic clinical data: Patients, Encounters, Diagnoses, Vitals, Labs, Prescriptions."""
    now = datetime.now(timezone.utc)

    # 1. Document Category
    doc_cat_stmt = select(DocumentCategory).where(DocumentCategory.code == "CLINICAL_NOTE")
    doc_cat = (await session.execute(doc_cat_stmt)).scalar_one_or_none()
    if not doc_cat:
        doc_cat = DocumentCategory(
            name="Clinical Consultation Note",
            code="CLINICAL_NOTE",
            description="Clinical encounter and physician progress note",
            is_active=True,
            created_at=now,
            updated_at=now,
        )
        session.add(doc_cat)
        await session.flush()

    # 2. Medications
    meds_catalog = [
        {"generic": "Metformin Hydrochloride", "brand": "Glyciphage", "code": "DRUG-MET-500"},
        {"generic": "Amlodipine Besylate", "brand": "Norvasc", "code": "DRUG-AML-5"},
        {"generic": "Atorvastatin Calcium", "brand": "Lipitor", "code": "DRUG-ATO-20"},
        {"generic": "Torsemide", "brand": "Dytor", "code": "DRUG-TOR-10"},
        {"generic": "Azithromycin", "brand": "Zithromax", "code": "DRUG-AZI-500"},
        {"generic": "Cholecalciferol", "brand": "Calcirol", "code": "DRUG-VITD-60K"},
    ]
    med_objects: dict[str, Medication] = {}
    for mdata in meds_catalog:
        m_stmt = select(Medication).where(Medication.code == mdata["code"])
        m_obj = (await session.execute(m_stmt)).scalar_one_or_none()
        if not m_obj:
            m_obj = Medication(
                generic_name=mdata["generic"],
                brand_name=mdata["brand"],
                code=mdata["code"],
                created_at=now,
                updated_at=now,
            )
            session.add(m_obj)
            await session.flush()
        med_objects[mdata["code"]] = m_obj

    # 3. Lab Tests Catalog
    lab_tests_catalog = [
        {"code": "LAB-GLU", "name": "Plasma Fasting Glucose", "loinc": "1558-6"},
        {"code": "LAB-HBA1C", "name": "Hemoglobin A1c (HbA1c)", "loinc": "4548-4"},
        {"code": "LAB-CREAT", "name": "Serum Creatinine", "loinc": "2160-0"},
    ]
    lab_test_map: dict[str, LaboratoryTest] = {}
    for t_data in lab_tests_catalog:
        t_stmt = select(LaboratoryTest).where(LaboratoryTest.test_code == t_data["code"])
        t_obj = (await session.execute(t_stmt)).scalar_one_or_none()
        if not t_obj:
            t_obj = LaboratoryTest(
                test_code=t_data["code"],
                test_name=t_data["name"],
                loinc_code=t_data["loinc"],
                created_at=now,
                updated_at=now,
            )
            session.add(t_obj)
            await session.flush()
        lab_test_map[t_data["code"]] = t_obj

    # Check if patients already seeded
    existing_patients = (await session.execute(select(Patient))).scalars().all()
    if len(existing_patients) >= 6:
        logger.info("Synthetic patient cohort already seeded (%d records)", len(existing_patients))
        return

    cohort_data = [
        {
            "first_name": "Aarav",
            "last_name": "Sharma",
            "gender": "male",
            "dob": date(1974, 5, 14),
            "blood_group": "B+",
            "mrn": "MRN-DEL-2024-001",
            "national_id": "AADHAAR-8834-1123-9901",
            "phone": "+91-98111-22334",
            "address": "B-42, Hauz Khas Enclave",
            "city": "New Delhi",
            "state": "Delhi",
            "diagnosis": "Type 2 Diabetes Mellitus with Peripheral Neuropathy",
            "icd10": "E11.40",
            "sbp": 142.0,
            "dbp": 88.0,
            "hr": 78,
            "bmi": 31.4,
            "glucose": 182.0,
            "hba1c": 8.4,
            "creatinine": 1.1,
            "med_code": "DRUG-MET-500",
            "dose": "1000 mg",
            "frequency": "Twice daily after meals",
        },
        {
            "first_name": "Priya",
            "last_name": "Patel",
            "gender": "female",
            "dob": date(1982, 9, 21),
            "blood_group": "A+",
            "mrn": "MRN-DEL-2024-002",
            "national_id": "AADHAAR-7721-4455-8812",
            "phone": "+91-98222-33445",
            "address": "Flat 304, Green Glen Heights, Saket",
            "city": "New Delhi",
            "state": "Delhi",
            "diagnosis": "Essential Hypertension & Mild Dyslipidemia",
            "icd10": "I10",
            "sbp": 154.0,
            "dbp": 96.0,
            "hr": 84,
            "bmi": 27.2,
            "glucose": 98.0,
            "hba1c": 5.4,
            "creatinine": 0.85,
            "med_code": "DRUG-AML-5",
            "dose": "5 mg",
            "frequency": "Once daily morning",
        },
        {
            "first_name": "Rajesh",
            "last_name": "Kumar",
            "gender": "male",
            "dob": date(1963, 11, 8),
            "blood_group": "O+",
            "mrn": "MRN-DEL-2024-003",
            "national_id": "AADHAAR-6612-9988-7734",
            "phone": "+91-98333-44556",
            "address": "12/A, Defence Colony, Flyover Road",
            "city": "New Delhi",
            "state": "Delhi",
            "diagnosis": "Chronic Ischemic Heart Disease & Angina Pectoris",
            "icd10": "I25.9",
            "sbp": 138.0,
            "dbp": 82.0,
            "hr": 68,
            "bmi": 26.5,
            "glucose": 110.0,
            "hba1c": 5.8,
            "creatinine": 1.2,
            "med_code": "DRUG-ATO-20",
            "dose": "20 mg",
            "frequency": "Once daily at bedtime",
        },
        {
            "first_name": "Sunita",
            "last_name": "Rao",
            "gender": "female",
            "dob": date(1970, 3, 19),
            "blood_group": "AB+",
            "mrn": "MRN-DEL-2024-004",
            "national_id": "AADHAAR-5534-7711-2245",
            "phone": "+91-98444-55667",
            "address": "C-15, Greater Kailash Part 1",
            "city": "New Delhi",
            "state": "Delhi",
            "diagnosis": "Chronic Kidney Disease Stage 3a (CKD)",
            "icd10": "N18.30",
            "sbp": 146.0,
            "dbp": 92.0,
            "hr": 76,
            "bmi": 28.1,
            "glucose": 135.0,
            "hba1c": 6.9,
            "creatinine": 2.4,
            "med_code": "DRUG-TOR-10",
            "dose": "10 mg",
            "frequency": "Once daily morning",
        },
        {
            "first_name": "Mohammed",
            "last_name": "Farooq",
            "gender": "male",
            "dob": date(1989, 7, 30),
            "blood_group": "O-",
            "mrn": "MRN-DEL-2024-005",
            "national_id": "AADHAAR-4412-3322-1156",
            "phone": "+91-98555-66778",
            "address": "House 18, Jamia Nagar, Okhla",
            "city": "New Delhi",
            "state": "Delhi",
            "diagnosis": "Community-Acquired Lobar Pneumonia (Resolved)",
            "icd10": "J18.9",
            "sbp": 122.0,
            "dbp": 78.0,
            "hr": 72,
            "bmi": 23.4,
            "glucose": 94.0,
            "hba1c": 5.2,
            "creatinine": 0.9,
            "med_code": "DRUG-AZI-500",
            "dose": "500 mg",
            "frequency": "Once daily for 5 days",
        },
        {
            "first_name": "Lakshmi",
            "last_name": "Narayanan",
            "gender": "female",
            "dob": date(1995, 12, 12),
            "blood_group": "B-",
            "mrn": "MRN-DEL-2024-006",
            "national_id": "AADHAAR-3399-8811-0023",
            "phone": "+91-98666-77889",
            "address": "Flat 5B, Gulmohar Park",
            "city": "New Delhi",
            "state": "Delhi",
            "diagnosis": "Healthy Baseline / Routine Preventive Medical Evaluation",
            "icd10": "Z00.00",
            "sbp": 116.0,
            "dbp": 74.0,
            "hr": 70,
            "bmi": 21.8,
            "glucose": 88.0,
            "hba1c": 5.0,
            "creatinine": 0.75,
            "med_code": "DRUG-VITD-60K",
            "dose": "60,000 IU",
            "frequency": "Once weekly",
        },
    ]

    for pdata in cohort_data:
        # 1. MPI
        eupid = f"EUP-{uuid.uuid4().hex[:8].upper()}"
        mpi = MasterPatientIndex(
            eupid=eupid,
            status="active",
            confidence_score=1.0,
            created_at=now,
            updated_at=now,
        )
        session.add(mpi)
        await session.flush()

        # 2. Patient
        patient = Patient(
            mpi_id=mpi.id,
            hospital_id=hosp1.id,
            first_name=pdata["first_name"],
            last_name=pdata["last_name"],
            date_of_birth=pdata["dob"],
            gender=pdata["gender"],
            blood_group=pdata["blood_group"],
            national_id=pdata["national_id"],
            created_at=now - timedelta(days=120),
            updated_at=now,
        )
        session.add(patient)
        await session.flush()

        # 3. Patient Identifiers & Contacts
        session.add(PatientIdentifier(
            patient_id=patient.id,
            mpi_id=mpi.id,
            hospital_id=hosp1.id,
            identifier_type="MRN",
            identifier_value=pdata["mrn"],
            is_primary=True,
            created_at=now,
        ))
        session.add(PatientAddress(
            patient_id=patient.id,
            address_type="home",
            address_line_1=pdata["address"],
            city=pdata["city"],
            state=pdata["state"],
            country="India",
            postal_code="110016",
            is_primary=True,
            created_at=now,
        ))
        session.add(PatientContactInfo(
            patient_id=patient.id,
            contact_type="mobile",
            contact_value=pdata["phone"],
            is_primary=True,
            created_at=now,
        ))

        # 4. Clinical Encounter
        encounter = Encounter(
            patient_id=patient.id,
            doctor_id=doctor_user.id,
            hospital_id=hosp1.id,
            encounter_type="outpatient",
            status="completed",
            priority="routine",
            chief_complaint=f"Clinical follow-up for {pdata['diagnosis']}",
            admission_date=now - timedelta(days=15),
            discharge_date=now - timedelta(days=15, minutes=-45),
            created_at=now - timedelta(days=15),
            updated_at=now,
        )
        session.add(encounter)
        await session.flush()

        # 5. SOAP Note
        soap = SOAPNote(
            encounter_id=encounter.id,
            patient_id=patient.id,
            author_id=doctor_user.id,
            subjective=f"Patient reports for follow-up evaluation. Chief concern: {pdata['diagnosis']}.",
            objective=f"BP: {pdata['sbp']}/{pdata['dbp']} mmHg, HR: {pdata['hr']} bpm, BMI: {pdata['bmi']}. Fasting Glucose {pdata['glucose']} mg/dL, HbA1c {pdata['hba1c']}%, Creatinine {pdata['creatinine']} mg/dL.",
            assessment=f"Primary clinical condition: {pdata['diagnosis']}.",
            plan=f"Prescribed maintenance pharmacotherapy. Repeat metabolic evaluation in 90 days.",
            created_at=now - timedelta(days=15),
            updated_at=now,
        )
        session.add(soap)

        # 6. Diagnosis
        diag = Diagnosis(
            encounter_id=encounter.id,
            patient_id=patient.id,
            doctor_id=doctor_user.id,
            icd10_code=pdata["icd10"],
            icd10_description=pdata["diagnosis"],
            clinical_status="active",
            diagnosis_type="primary",
            diagnosis_date=(now - timedelta(days=15)).date(),
            created_at=now - timedelta(days=15),
            updated_at=now,
        )
        session.add(diag)

        # 7. Vitals Observation
        vitals = VitalSigns(
            encounter_id=encounter.id,
            patient_id=patient.id,
            recorded_by=doctor_user.id,
            systolic_bp=int(pdata["sbp"]),
            diastolic_bp=int(pdata["dbp"]),
            heart_rate=pdata["hr"],
            temperature=37.0,
            temperature_unit="C",
            oxygen_saturation=99.0,
            bmi=pdata["bmi"],
            recorded_at=now - timedelta(days=15),
            created_at=now - timedelta(days=15),
            updated_at=now,
        )
        session.add(vitals)

        # 8. Laboratory Order & Results
        lab_order = LaboratoryOrder(
            order_number=f"ORD-LAB-{uuid.uuid4().hex[:6].upper()}",
            patient_id=patient.id,
            encounter_id=encounter.id,
            hospital_id=hosp1.id,
            doctor_id=doctor_user.id,
            status="completed",
            priority="routine",
            order_type="blood_work",
            created_at=now - timedelta(days=16),
            updated_at=now,
        )
        session.add(lab_order)
        await session.flush()

        lab_result = LabResult(
            order_id=lab_order.id,
            patient_id=patient.id,
            encounter_id=encounter.id,
            hospital_id=hosp1.id,
            doctor_id=doctor_user.id,
            report_number=f"REP-{uuid.uuid4().hex[:8].upper()}",
            status="final",
            overall_interpretation=f"Comprehensive metabolic panel for {pdata['first_name']} {pdata['last_name']}.",
            result_date=now - timedelta(days=15),
            created_at=now - timedelta(days=15),
            updated_at=now,
        )
        session.add(lab_result)
        await session.flush()

        # Lab Result Items
        session.add(LabResultItem(
            result_id=lab_result.id,
            test_id=lab_test_map["LAB-GLU"].id,
            test_name="Plasma Fasting Glucose",
            loinc_code="1558-6",
            result_type="numeric",
            result_value=str(pdata["glucose"]),
            result_numeric=pdata["glucose"],
            unit="mg/dL",
            abnormal_flag="high" if pdata["glucose"] > 125 else "normal",
            created_at=now,
            updated_at=now,
        ))
        session.add(LabResultItem(
            result_id=lab_result.id,
            test_id=lab_test_map["LAB-HBA1C"].id,
            test_name="Hemoglobin A1c (HbA1c)",
            loinc_code="4548-4",
            result_type="numeric",
            result_value=str(pdata["hba1c"]),
            result_numeric=pdata["hba1c"],
            unit="%",
            abnormal_flag="high" if pdata["hba1c"] >= 6.5 else "normal",
            created_at=now,
            updated_at=now,
        ))
        session.add(LabResultItem(
            result_id=lab_result.id,
            test_id=lab_test_map["LAB-CREAT"].id,
            test_name="Serum Creatinine",
            loinc_code="2160-0",
            result_type="numeric",
            result_value=str(pdata["creatinine"]),
            result_numeric=pdata["creatinine"],
            unit="mg/dL",
            abnormal_flag="high" if pdata["creatinine"] > 1.3 else "normal",
            created_at=now,
            updated_at=now,
        ))

        # 9. Prescription
        rx = Prescription(
            prescription_number=f"RX-{uuid.uuid4().hex[:7].upper()}",
            patient_id=patient.id,
            encounter_id=encounter.id,
            hospital_id=hosp1.id,
            doctor_id=doctor_user.id,
            status="active",
            prescribed_date=now - timedelta(days=15),
            created_at=now - timedelta(days=15),
            updated_at=now,
        )
        session.add(rx)
        await session.flush()

        med_inst = med_objects.get(pdata["med_code"])
        if med_inst:
            session.add(PrescriptionItem(
                prescription_id=rx.id,
                medication_id=med_inst.id,
                dosage=pdata["dose"],
                frequency=pdata["frequency"],
                duration_days=90,
                quantity=90,
                instructions=f"Take {pdata['dose']} {pdata['frequency']} as directed.",
                status="active",
                created_at=now,
                updated_at=now,
            ))

        # 10. Medical Document
        doc = MedicalDocument(
            document_number=f"DOC-2026-{uuid.uuid4().hex[:5].upper()}",
            title=f"Clinical Consultation Note — {pdata['first_name']} {pdata['last_name']}",
            patient_id=patient.id,
            encounter_id=encounter.id,
            category_id=doc_cat.id,
            hospital_id=hosp1.id,
            author_id=doctor_user.id,
            file_type="pdf",
            mime_type="application/pdf",
            file_path=f"/storage/documents/2026/consult_{pdata['mrn']}.pdf",
            status="active",
            file_size_bytes=425000,
            confidentiality_level="normal",
            created_at=now - timedelta(days=15),
            updated_at=now,
        )
        session.add(doc)

        # 11. Imaging Study
        imaging = ImagingStudy(
            study_instance_uid=f"1.2.840.113619.2.{uuid.uuid4().hex[:12]}",
            study_number=f"IMG-{uuid.uuid4().hex[:6].upper()}",
            patient_id=patient.id,
            encounter_id=encounter.id,
            hospital_id=hosp1.id,
            ordering_doctor_id=doctor_user.id,
            modality="CR" if "Pneumonia" in pdata["diagnosis"] else "DX",
            procedure_name="Chest Radiograph Single View",
            clinical_information=f"Chest Posteroanterior (PA) Radiograph — {pdata['first_name']} {pdata['last_name']}",
            body_part="CHEST",
            status="completed",
            study_date=now - timedelta(days=16),
            created_at=now - timedelta(days=16),
            updated_at=now,
        )
        session.add(imaging)

    # 12. Synthetic Integration Connectors
    connectors_spec = [
        {
            "name": "Apollo Sarita Vihar HL7v2 ADT Feed",
            "type": "HL7v2",
            "status": "active",
            "endpoint": "mllp://hl7.apollo-delhi.health:2575",
        },
        {
            "name": "Max Healthcare FHIR R4 Clinical Endpoint",
            "type": "FHIR",
            "status": "active",
            "endpoint": "https://fhir.maxhealthcare.health/r4",
        },
        {
            "name": "Regional Laboratory LIS Database Connector",
            "type": "Database",
            "status": "active",
            "endpoint": "postgresql://lis_read:vault@lab-lis.delhi.health:5432/lis_prod",
        },
        {
            "name": "PACS DICOM-Web Router (dcm4chee)",
            "type": "REST",
            "status": "active",
            "endpoint": "https://pacs.centralhealth.local/dcm4chee-arc/aets/DCM4CHEE/rs",
        },
    ]

    for cspec in connectors_spec:
        c_stmt = select(Connector).where(Connector.name == cspec["name"])
        existing_c = (await session.execute(c_stmt)).scalar_one_or_none()
        if not existing_c:
            conn = Connector(
                hospital_id=hosp1.id,
                name=cspec["name"],
                description=f"Enterprise {cspec['type']} data stream connector",
                connector_type=cspec["type"],
                config={"endpoint": cspec["endpoint"]},
                status=cspec["status"],
                health_status="healthy",
                last_health_check_at=now - timedelta(minutes=4),
                created_at=now,
                updated_at=now,
            )
            session.add(conn)

    # 13. Audit Log Entries
    audit_events = [
        {"action": "auth.login", "resource": "user", "detail": "Successful authentication with role 'doctor'"},
        {"action": "patient.read", "resource": "patient", "detail": "Viewed patient chart and longitudinal trajectory"},
        {"action": "ai.prediction.execute", "resource": "model", "detail": "Executed Diabetes SHAP risk prediction CDS"},
        {"action": "imaging.gradcam.generate", "resource": "imaging", "detail": "Generated Grad-CAM activation heatmap for chest radiograph"},
    ]
    for aev in audit_events:
        session.add(AuditLog(
            user_id=doctor_user.id,
            action=aev["action"],
            resource_type=aev["resource"],
            resource_id=doctor_user.id,
            module="clinical",
            metadata_json={"notes": aev["detail"]},
            ip_address="127.0.0.1",
            user_agent="OmniHealth Clinical Frontend / 1.0",
            created_at=now - timedelta(minutes=12),
        ))

    await session.commit()
    logger.info("Successfully seeded synthetic clinical cohort, encounters, labs, and connectors!")

async def run_seed() -> dict[str, int]:
    """Execute complete seeding process."""
    logger.info("🚀 Commencing complete Demo Accounts and Healthcare Database seeding...")
    
    async with async_session_scope() as session:
        # 1. RBAC Defaults
        rbac_stats = await seed_rbac_defaults(session)
        logger.info("RBAC Seeding complete: %s", rbac_stats)

        # 2. Hospitals
        hosp1, hosp2 = await seed_hospitals_and_departments(session)
        logger.info("Hospitals seeded: %s, %s", hosp1.name, hosp2.name)

        # 3. Demo Accounts
        seeded_users = await seed_users(session, hosp1)
        logger.info("Seeded %d demo accounts", len(seeded_users))

        # 4. Clinical Cohort & Records
        doctor_user = seeded_users["doctor1"]
        await seed_synthetic_patients_and_clinical_records(session, hosp1, doctor_user)

    logger.info("✨ Demo account & clinical database seeding completed successfully!")
    return {"users_seeded": len(seeded_users)}

if __name__ == "__main__":
    asyncio.run(run_seed())
