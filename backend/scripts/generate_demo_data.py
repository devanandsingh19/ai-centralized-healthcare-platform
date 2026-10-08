"""
Deterministic Synthetic Healthcare Data Generator for Centralized Healthcare Platform.

Generates a realistic relational clinical dataset targeting:
- 5 hospitals
- 25 departments
- 40 doctors
- 200+ patients (default 250)
- 500+ encounters (with structured SOAP notes)
- 500+ diagnoses (ICD-10 coded)
- 1,000+ observations/vitals
- 500+ lab orders & 1,000+ lab results
- 300+ prescriptions & 200+ medication administration records
- 200+ allergies & 500+ immunizations
- 300+ appointments
- 250+ medical documents
- 300+ imaging studies (X-ray, CT, MRI, Ultrasound, ECG)
- Longitudinal cohorts: Diabetes, CVD/Hypertension, CKD, Liver Disease, Healthy Controls.

Usage:
    python backend/scripts/generate_demo_data.py
    python backend/scripts/generate_demo_data.py --patients 250
"""

from __future__ import annotations

import argparse
import asyncio
import logging
import os
import random
import sys
import uuid
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

# Add backend directory to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.session import async_session_scope
from app.models.core import (
    Allergy,
    Appointment,
    Diagnosis,
    DocumentCategory,
    Encounter,
    ImagingStudy,
    Immunization,
    LabResult,
    LabResultItem,
    LaboratoryOrder,
    LaboratoryOrderItem,
    LaboratoryTest,
    MasterPatientIndex,
    MedicalDocument,
    Medication,
    MedicationAdministration,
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
    Role,
    User,
    UserProfile,
    UserRole,
)
from app.security.password import hash_password
from app.security.seed import seed_rbac_defaults

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("generate_demo_data")

# Fixed random seed for deterministic repeatable generation
RANDOM_SEED = 2026


# ── Fictional Indian Names & Reference Dictionaries ──────────────────────────
FIRST_NAMES_MALE = [
    "Aarav", "Rohan", "Vikram", "Rajesh", "Kabir", "Arjun", "Deepak", "Aditya",
    "Suresh", "Manish", "Amit", "Rahul", "Naveen", "Gaurav", "Sanjay", "Anil",
    "Pradeep", "Kunal", "Harish", "Alok", "Sameer", "Dev", "Vivek", "Ashok"
]

FIRST_NAMES_FEMALE = [
    "Priya", "Sneha", "Ananya", "Sunita", "Meera", "Pooja", "Ritu", "Neha",
    "Kavita", "Swati", "Divya", "Shreya", "Nandini", "Geeta", "Preeti", "Aarti",
    "Rekha", "Tanvi", "Isha", "Pallavi", "Shalini", "Jyoti", "Madhavi", "Rani"
]

LAST_NAMES = [
    "Sharma", "Roy", "Patel", "Verma", "Gupta", "Singh", "Mukherjee", "Reddy",
    "Nair", "Iyer", "Chopra", "Mehta", "Banerjee", "Bose", "Joshi", "Kulkarni",
    "Deshmukh", "Menon", "Pillai", "Das", "Ghosh", "Chatterjee", "Sen", "Mishra"
]

CITIES_INFO = [
    {"city": "New Delhi", "state": "Delhi", "pincode": "110029", "zone": "DEL"},
    {"city": "Mumbai", "state": "Maharashtra", "pincode": "400012", "zone": "BOM"},
    {"city": "Bengaluru", "state": "Karnataka", "pincode": "560029", "zone": "BLR"},
    {"city": "Hyderabad", "state": "Telangana", "pincode": "500034", "zone": "HYD"},
    {"city": "Kolkata", "state": "West Bengal", "pincode": "700020", "zone": "CCU"},
]

HOSPITAL_SPECS = [
    {"name": "All India Central Institute of Medical Sciences", "code": "AICIMS-DEL", "city_idx": 0, "type": "Apex Teaching Hospital & Tertiary Referral Node"},
    {"name": "Western Apex Super-Specialty Medical Center", "code": "WASMC-BOM", "city_idx": 1, "type": "Multi-Specialty Research Hospital"},
    {"name": "Bengaluru Health & Clinical Informatics Institute", "code": "BHCII-BLR", "city_idx": 2, "type": "Digital Health Center of Excellence"},
    {"name": "Deccan Central Hospital & Trauma Research Node", "code": "DCHTR-HYD", "city_idx": 3, "type": "Cardio-Renal Super-Specialty Center"},
    {"name": "Eastern Metropolitan Institute of Medical Research", "code": "EMIMR-CCU", "city_idx": 4, "type": "Tertiary Medical Sciences Facility"},
]

DEPARTMENT_NAMES = [
    ("Cardiology", "Adult and Pediatric Cardiovascular Care"),
    ("Internal Medicine", "General Adult Clinical Evaluation"),
    ("Nephrology", "Renal Disease and Dialysis Center"),
    ("Hepatology & Gastroenterology", "Digestive and Liver Pathology"),
    ("Pulmonology", "Respiratory and Pulmonary Medicine"),
    ("Endocrinology", "Metabolic and Diabetic Care"),
    ("Neurology", "Neuroscience and Stroke Management"),
    ("Radiology & Imaging", "Diagnostic Radiography and Cross-Sectional Imaging"),
    ("Emergency Medicine", "Acute Trauma and Resuscitation"),
    ("Pathology & Laboratory", "Automated Clinical Diagnostic Laboratory"),
]


async def generate_dataset(num_patients: int = 250, reset: bool = False) -> None:
    random.seed(RANDOM_SEED)
    logger.info("Starting deterministic synthetic healthcare dataset generation (Patients: %d)...", num_patients)

    async with async_session_scope() as session:
        # 1. Seed RBAC roles & permissions
        await seed_rbac_defaults(session)

        # Check existing count
        existing_pts = (await session.execute(select(func.count(Patient.id)))).scalar() or 0
        if existing_pts >= num_patients and not reset:
            logger.info("Database already contains %d patients (>= %d target). Skipping duplicate creation.", existing_pts, num_patients)
            return

        # 2. Seed / Fetch Hospitals (Organizations)
        hospitals = []
        for h_spec in HOSPITAL_SPECS:
            c_info = CITIES_INFO[h_spec["city_idx"]]
            stmt = select(Organization).where(Organization.code == h_spec["code"])
            hosp = (await session.execute(stmt)).scalar_one_or_none()
            if not hosp:
                hosp = Organization(
                    name=h_spec["name"],
                    code=h_spec["code"],
                    type="public",
                    license_number=f"GST-IND-{h_spec['code'][:6]}",
                    address_line_1=f"Sector {random.randint(1, 25)}, Medical Enclave",
                    city=c_info["city"],
                    state=c_info["state"],
                    postal_code=c_info["pincode"],
                    country="India",
                    phone=f"+91-{random.randint(11, 80)}-{random.randint(2000, 9999)}-{random.randint(1000, 9999)}",
                    email=f"info@{h_spec['code'].lower().replace('-', '')}.local",
                    website=f"https://www.{h_spec['code'].lower().replace('-', '')}.ac.in",
                    onboarding_status="active",
                )
                session.add(hosp)
                await session.flush()
            hospitals.append(hosp)
        logger.info("Verified %d Hospitals.", len(hospitals))

        # 3. Seed / Fetch Departments for each hospital
        departments = []
        for hosp in hospitals:
            for dept_name, desc in DEPARTMENT_NAMES:
                code = f"{hosp.code[:4]}-{dept_name[:4].upper()}"
                stmt = select(Department).where(Department.hospital_id == hosp.id, Department.name == dept_name)
                dept = (await session.execute(stmt)).scalar_one_or_none()
                if not dept:
                    dept = Department(
                        hospital_id=hosp.id,
                        name=dept_name,
                        code=code,
                        description=desc,
                    )
                    session.add(dept)
                    await session.flush()
                departments.append(dept)
        logger.info("Verified %d Hospital Departments.", len(departments))

        # 4. Seed / Fetch Doctors (30-50 doctors)
        doctor_role_res = await session.execute(select(Role).where(Role.name == "doctor"))
        doc_role = doctor_role_res.scalar_one()

        doctors = []
        doc_specs = [
            ("Dr. Ananya", "Roy", "Cardiology", "doctor1@centralhealth.local"),
            ("Dr. Rajesh", "Verma", "Internal Medicine", "doctor2@centralhealth.local"),
            ("Dr. Vikram", "Patel", "Nephrology", "doctor3@centralhealth.local"),
            ("Dr. Sneha", "Mukherjee", "Hepatology & Gastroenterology", "doctor4@centralhealth.local"),
            ("Dr. Kabir", "Chopra", "Pulmonology", "doctor5@centralhealth.local"),
            ("Dr. Sunita", "Nair", "Endocrinology", "doctor6@centralhealth.local"),
            ("Dr. Priya", "Gupta", "Neurology", "doctor7@centralhealth.local"),
            ("Dr. Deepak", "Singh", "Radiology & Imaging", "doctor8@centralhealth.local"),
            ("Dr. Meera", "Iyer", "Emergency Medicine", "doctor9@centralhealth.local"),
            ("Dr. Rohan", "Banerjee", "Pathology & Laboratory", "doctor10@centralhealth.local"),
        ]

        # Generate 35 total doctor profiles
        for i in range(1, 36):
            if i <= len(doc_specs):
                first_name, last_name, dept_pref, email = doc_specs[i - 1]
            else:
                first_name = f"Dr. {random.choice(FIRST_NAMES_MALE if i % 2 == 0 else FIRST_NAMES_FEMALE)}"
                last_name = random.choice(LAST_NAMES)
                dept_pref = random.choice(DEPARTMENT_NAMES)[0]
                email = f"doc_{i}_{last_name.lower()}@centralhealth.local"

            stmt = select(User).where(User.email == email)
            doc_user = (await session.execute(stmt)).scalar_one_or_none()
            if not doc_user:
                assigned_hosp = hospitals[i % len(hospitals)]
                doc_user = User(
                    email=email,
                    password_hash=hash_password("DoctorDemo#2026!Care"),
                    first_name=first_name,
                    last_name=last_name,
                    phone=f"+91-98{random.randint(100, 999)}-{random.randint(10000, 99999)}",
                    status="active",
                    hospital_id=assigned_hosp.id,
                    email_verified_at=datetime.now(timezone.utc),
                )
                session.add(doc_user)
                await session.flush()

                session.add(UserRole(user_id=doc_user.id, role_id=doc_role.id, assigned_by=doc_user.id))
                session.add(UserProfile(
                    user_id=doc_user.id,
                    title=f"Senior Attending Physician in {dept_pref}",
                    specialization=dept_pref,
                    license_number=f"MCI-IND-{random.randint(100000, 999999)}",
                ))
                await session.flush()
            doctors.append(doc_user)
        logger.info("Verified %d Clinicians / Attending Doctors.", len(doctors))

        # 5. Core Catalog: Standard Medications
        med_specs = [
            ("Metformin Hydrochloride ER", "Oral Antidiabetic", "Biguanide for glycemic control", "tablet", "500 mg"),
            ("Telmisartan", "Cardiovascular", "Angiotensin II receptor blocker for hypertension", "tablet", "40 mg"),
            ("Atorvastatin Calcium", "Cardiovascular", "HMG-CoA reductase inhibitor for dyslipidemia", "tablet", "20 mg"),
            ("Amlodipine Besylate", "Cardiovascular", "Calcium channel blocker for hypertension", "tablet", "5 mg"),
            ("Torsemide", "Renal / Diuretic", "Loop diuretic for edema and renal hypertension", "tablet", "10 mg"),
            ("Ursodeoxycholic Acid", "Hepatoprotective", "Hydrophilic bile acid for cholestasis", "tablet", "300 mg"),
            ("Glimepiride", "Oral Antidiabetic", "Sulfonylurea insulin secretagogue", "tablet", "2 mg"),
            ("Sitagliptin Phosphate", "Oral Antidiabetic", "DPP-4 inhibitor for Type 2 diabetes", "tablet", "100 mg"),
            ("Sevelamer Carbonate", "Phosphate Binder", "Non-absorbable phosphate binder for CKD", "tablet", "800 mg"),
            ("Lactulose Syrup", "Hepatic Encephalopathy", "Osmotic disaccharide for hepatic care", "syrup", "10 g/15 mL"),
            ("Amoxicillin-Clavulanate", "Antibiotic", "Broad-spectrum beta-lactam antibacterial", "tablet", "625 mg"),
            ("Azithromycin", "Antibiotic", "Macrolide antibiotic for respiratory infections", "tablet", "500 mg"),
        ]
        medications = []
        for name, cat, desc, form, strength in med_specs:
            code_val = f"RX-{name[:4].upper()}-{strength.replace(' ', '')}"
            stmt = select(Medication).where(Medication.code == code_val)
            med = (await session.execute(stmt)).scalar_one_or_none()
            if not med:
                med = Medication(
                    generic_name=name.split()[0],
                    brand_name=name,
                    code=code_val,
                    form=form,
                    strength=strength,
                )
                session.add(med)
                await session.flush()
            medications.append(med)

        # 6. Core Catalog: Standard Laboratory Tests
        lab_test_specs = [
            ("Fasting Blood Glucose (FBG)", "Biochemistry", "mg/dL", 70.0, 100.0),
            ("Glycated Hemoglobin (HbA1c)", "Endocrinology", "%", 4.0, 5.6),
            ("Serum Creatinine", "Renal Panel", "mg/dL", 0.6, 1.2),
            ("Blood Urea Nitrogen (BUN)", "Renal Panel", "mg/dL", 15.0, 45.0),
            ("Total Serum Cholesterol", "Lipid Profile", "mg/dL", 125.0, 200.0),
            ("Serum Bilirubin (Total)", "Liver Function", "mg/dL", 0.2, 1.2),
            ("Alanine Aminotransferase (ALT)", "Liver Function", "IU/L", 7.0, 56.0),
            ("Aspartate Aminotransferase (AST)", "Liver Function", "IU/L", 10.0, 40.0),
            ("Hemoglobin (Hb)", "Hematology", "g/dL", 12.0, 17.5),
            ("Estimated GFR (eGFR)", "Renal Panel", "mL/min/1.73m²", 90.0, 120.0),
        ]
        lab_tests = []
        for test_name, cat_name, unit, ref_min, ref_max in lab_test_specs:
            t_code = f"LAB-{test_name[:4].upper()}"
            stmt = select(LaboratoryTest).where(LaboratoryTest.test_code == t_code)
            t = (await session.execute(stmt)).scalar_one_or_none()
            if not t:
                t = LaboratoryTest(
                    test_code=t_code,
                    test_name=test_name,
                    description=f"{cat_name} standard test",
                )
                session.add(t)
                await session.flush()
            lab_tests.append(t)

        # 7. Document Categories
        doc_cat_specs = ["Discharge Summary", "Lab Report", "Cardiology ECG Tracing", "Radiology Chest X-Ray", "Prescription Dispatch"]
        doc_categories = []
        for cname in doc_cat_specs:
            stmt = select(DocumentCategory).where(DocumentCategory.name == cname)
            cat = (await session.execute(stmt)).scalar_one_or_none()
            if not cat:
                cat = DocumentCategory(name=cname, code=cname[:4].upper(), description=f"Category for {cname}")
                session.add(cat)
                await session.flush()
            doc_categories.append(cat)

        # 8. Longitudinal Synthetic Patients Generation
        logger.info("Generating %d Relationally-Consistent Synthetic Patients...", num_patients)

        patients_created = 0
        encounters_created = 0
        diagnoses_created = 0
        vitals_created = 0
        labs_created = 0
        rx_created = 0
        mar_created = 0
        allergies_created = 0
        immunizations_created = 0
        appointments_created = 0
        documents_created = 0
        imaging_created = 0

        # Define 5 Cohort archetypes
        COHORTS = ["diabetes", "hypertension_cvd", "chronic_kidney", "liver_disease", "healthy_control"]

        for idx in range(1, num_patients + 1):
            is_male = (idx % 2 == 0)
            first_name = random.choice(FIRST_NAMES_MALE if is_male else FIRST_NAMES_FEMALE)
            last_name = random.choice(LAST_NAMES)
            gender_str = "male" if is_male else "female"

            # Cohort distribution
            cohort = COHORTS[idx % len(COHORTS)]

            # Age calibrated to cohort
            if cohort == "healthy_control":
                age_years = random.randint(20, 42)
            elif cohort in ("diabetes", "hypertension_cvd"):
                age_years = random.randint(45, 72)
            elif cohort == "chronic_kidney":
                age_years = random.randint(52, 78)
            else:
                age_years = random.randint(38, 68)

            dob = date.today() - timedelta(days=int(age_years * 365.25) + random.randint(1, 300))
            city_info = CITIES_INFO[idx % len(CITIES_INFO)]
            hosp = hospitals[idx % len(hospitals)]

            patient = Patient(
                hospital_id=hosp.id,
                first_name=first_name,
                last_name=last_name,
                date_of_birth=dob,
                gender=gender_str,
                blood_group=random.choice(["A+", "B+", "O+", "AB+", "O-", "A-"]),
                marital_status="married" if age_years > 28 else "single",
                email=f"{first_name.lower()}.{last_name.lower()}.{idx}@example.in",
                phone=f"+91-98{random.randint(100, 999)}-{random.randint(10000, 99999)}",
                city=city_info["city"],
                state=city_info["state"],
                country="India",
                postal_code=city_info["pincode"],
            )
            session.add(patient)
            await session.flush()
            patients_created += 1

            # Master Patient Index (MPI)
            eupid_val = f"EUP-{city_info['zone']}-{dob.year}-{idx:05d}"
            mpi = MasterPatientIndex(
                primary_patient_id=patient.id,
                eupid=eupid_val,
                status="active",
            )
            session.add(mpi)
            await session.flush()

            patient.mpi_id = mpi.id

            # MRN Identifier
            mrn_val = f"MRN-{hosp.code[:4]}-{dob.year % 100}{idx:05d}"
            session.add(PatientIdentifier(
                patient_id=patient.id,
                mpi_id=mpi.id,
                hospital_id=hosp.id,
                identifier_type="MRN",
                identifier_value=mrn_val,
                issuing_authority=hosp.name,
                is_primary=True,
                is_active=True,
            ))

            # Address & Contact
            session.add(PatientAddress(
                patient_id=patient.id,
                address_type="home",
                address_line_1=f"Flat {random.randint(101, 804)}, Sector {random.randint(1, 24)}",
                city=city_info["city"],
                state=city_info["state"],
                postal_code=city_info["pincode"],
                country="India",
                is_primary=True,
            ))
            session.add(PatientContactInfo(
                patient_id=patient.id,
                contact_type="mobile",
                contact_value=f"+91-98{random.randint(100, 999)}-{random.randint(10000, 99999)}",
                is_primary=True,
            ))

            # Cohort-specific Encounter & Longitudinal History
            # Each patient has 2 to 4 encounters
            num_encounters = random.randint(2, 4) if cohort != "healthy_control" else 2
            prev_enc_date = datetime.now(timezone.utc) - timedelta(days=num_encounters * 60)

            patient_doctors = [d for d in doctors if d.hospital_id == hosp.id]
            attending_doc = random.choice(patient_doctors if patient_doctors else doctors)

            for enc_seq in range(1, num_encounters + 1):
                enc_date = prev_enc_date + timedelta(days=random.randint(35, 75))
                prev_enc_date = enc_date

                # Determine clinical parameters based on cohort
                if cohort == "diabetes":
                    chief_complaint = "Routine follow-up for Type 2 Diabetes Mellitus & glycemic evaluation"
                    dx_code = "E11.9" if enc_seq > 1 else "E11.65"
                    dx_desc = "Type 2 Diabetes Mellitus with glycemic excursion"
                    fbg_val = round(random.uniform(142.0, 210.0), 1)
                    hba1c_val = round(random.uniform(7.4, 9.4), 1)
                    bp_sys = random.randint(128, 145)
                    bp_dia = random.randint(82, 92)
                    bmi_val = round(random.uniform(28.0, 35.5), 1)
                    rx_med = medications[0]  # Metformin
                    rx_dose = "1000 mg BID with meals"
                    soap_s = f"Patient presents for scheduled evaluation of Type 2 Diabetes. Reports occasional postprandial fatigue. Adherent to diet."
                    soap_o = f"BP: {bp_sys}/{bp_dia} mmHg, Pulse: 76 bpm, BMI: {bmi_val} kg/m². Fasting blood sugar elevated at {fbg_val} mg/dL, HbA1c {hba1c_val}%."
                    soap_a = f"Type 2 Diabetes Mellitus, suboptimally controlled. Mild secondary hypertension."
                    soap_p = f"Optimize Metformin ER to 1000mg BID. Nutritional counseling. Follow-up renal function and repeat HbA1c in 3 months."

                elif cohort == "hypertension_cvd":
                    chief_complaint = "Evaluation of Essential Hypertension and mild exertional chest tightness"
                    dx_code = "I10" if enc_seq == 1 else "I25.10"
                    dx_desc = "Atherosclerotic cardiovascular disease and hypertension"
                    fbg_val = round(random.uniform(92.0, 118.0), 1)
                    hba1c_val = round(random.uniform(5.2, 5.8), 1)
                    bp_sys = random.randint(144, 168)
                    bp_dia = random.randint(90, 102)
                    bmi_val = round(random.uniform(26.0, 31.0), 1)
                    rx_med = medications[1]  # Telmisartan
                    rx_dose = "40 mg OD morning"
                    soap_s = f"Patient presents with intermittent occipital morning headaches and mild exertional dyspnea."
                    soap_o = f"BP: {bp_sys}/{bp_dia} mmHg, Pulse: 82 bpm, regular rhythm. Bilateral clear lung fields. S1/S2 present, no S3."
                    soap_a = f"Essential Primary Hypertension Stage 2. Atherosclerotic cardiovascular risk elevated."
                    soap_p = f"Initiate Telmisartan 40mg OD and Atorvastatin 20mg QHS. Low-sodium diet. Ambulatory BP monitoring ordered."

                elif cohort == "chronic_kidney":
                    chief_complaint = "Nephrology assessment for Stage 3 Chronic Kidney Disease & proteinuria"
                    dx_code = "N18.3"
                    dx_desc = "Chronic Kidney Disease, Stage 3 (Moderate renal impairment)"
                    fbg_val = round(random.uniform(95.0, 125.0), 1)
                    hba1c_val = round(random.uniform(5.4, 6.2), 1)
                    bp_sys = random.randint(138, 155)
                    bp_dia = random.randint(86, 96)
                    bmi_val = round(random.uniform(24.5, 29.0), 1)
                    rx_med = medications[4]  # Torsemide
                    rx_dose = "10 mg OD morning"
                    soap_s = f"Patient presents for monitoring of renal function. Reports mild bilateral pedal puffiness by evening."
                    soap_o = f"BP: {bp_sys}/{bp_dia} mmHg, bilateral trace pretibial edema (1+). Serum creatinine: 2.2 mg/dL, BUN: 54 mg/dL."
                    soap_a = f"Chronic Kidney Disease Stage 3a. Proteinuria managed under nephrology protocol."
                    soap_p = f"Maintain Torsemide 10mg OD. Restrict dietary sodium (<2g/day) and monitor serum electrolytes bi-monthly."

                elif cohort == "liver_disease":
                    chief_complaint = "Gastroenterology follow-up for chronic hepatic transaminitis and fatigue"
                    dx_code = "K76.0"
                    dx_desc = "Non-alcoholic fatty liver disease (NAFLD) with elevated transaminases"
                    fbg_val = round(random.uniform(105.0, 135.0), 1)
                    hba1c_val = round(random.uniform(5.6, 6.4), 1)
                    bp_sys = random.randint(122, 136)
                    bp_dia = random.randint(78, 86)
                    bmi_val = round(random.uniform(27.5, 33.0), 1)
                    rx_med = medications[5]  # Ursodeoxycholic Acid
                    rx_dose = "300 mg BID after meals"
                    soap_s = f"Patient presents for routine hepatic enzyme review. Reports mild right upper quadrant discomfort, no jaundice."
                    soap_o = f"BP: {bp_sys}/{bp_dia} mmHg. No scleral icterus. Soft abdomen, mild hepatomegaly on deep inspiration. ALT: 88 IU/L, AST: 74 IU/L."
                    soap_a = f"Non-alcoholic Steatohepatitis (NASH) with active parenchymal inflammation."
                    soap_p = f"Ursodeoxycholic Acid 300mg BID. Lifestyle weight-reduction program. Repeat LFTs in 8 weeks."

                else:  # healthy_control
                    chief_complaint = "Annual routine executive wellness examination"
                    dx_code = "Z00.00"
                    dx_desc = "Encounter for general adult medical examination without abnormal findings"
                    fbg_val = round(random.uniform(78.0, 94.0), 1)
                    hba1c_val = round(random.uniform(4.8, 5.3), 1)
                    bp_sys = random.randint(112, 122)
                    bp_dia = random.randint(72, 78)
                    bmi_val = round(random.uniform(21.0, 24.2), 1)
                    rx_med = None
                    rx_dose = None
                    soap_s = f"Asymptomatic adult presenting for annual wellness check. Active lifestyle, no chronic complaints."
                    soap_o = f"BP: {bp_sys}/{bp_dia} mmHg, HR: 72 bpm, BMI: {bmi_val} kg/m², SpO2: 99% on room air. Normal heart sounds, clear lungs."
                    soap_a = f"Healthy adult with normal physiological parameters."
                    soap_p = f"Continue balanced nutrition and aerobic exercise. Routine follow-up in 12 months."

                # Create Encounter
                encounter = Encounter(
                    patient_id=patient.id,
                    hospital_id=hosp.id,
                    doctor_id=attending_doc.id,
                    encounter_type="outpatient",
                    status="completed",
                    priority="routine",
                    admission_date=enc_date,
                    discharge_date=enc_date + timedelta(hours=1),
                    chief_complaint=chief_complaint,
                )
                session.add(encounter)
                await session.flush()
                encounters_created += 1

                # Structured SOAP Note
                soap = SOAPNote(
                    patient_id=patient.id,
                    encounter_id=encounter.id,
                    author_id=attending_doc.id,
                    subjective=soap_s,
                    objective=soap_o,
                    assessment=soap_a,
                    plan=soap_p,
                )
                session.add(soap)

                # Diagnosis
                diagnosis = Diagnosis(
                    patient_id=patient.id,
                    encounter_id=encounter.id,
                    doctor_id=attending_doc.id,
                    icd10_code=dx_code,
                    icd10_description=dx_desc,
                    diagnosis_type="primary",
                    clinical_status="active",
                    severity="moderate" if cohort != "healthy_control" else "mild",
                    is_chronic=(cohort != "healthy_control"),
                )
                session.add(diagnosis)
                diagnoses_created += 1

                # Vital Signs
                vitals = VitalSigns(
                    patient_id=patient.id,
                    encounter_id=encounter.id,
                    recorded_by=attending_doc.id,
                    recorded_at=enc_date,
                    systolic_bp=bp_sys,
                    diastolic_bp=bp_dia,
                    heart_rate=random.randint(68, 88),
                    respiratory_rate=random.randint(14, 18),
                    temperature=round(random.uniform(36.5, 37.2), 1),
                    temperature_unit="C",
                    oxygen_saturation=random.randint(97, 100),
                    weight=round(bmi_val * ((1.72)**2), 1),
                    weight_unit="kg",
                    height=172.0,
                    height_unit="cm",
                    bmi=bmi_val,
                    blood_sugar=fbg_val,
                    blood_sugar_context="fasting",
                )
                session.add(vitals)
                vitals_created += 1

                # Laboratory Order & Result (in 85% of encounters)
                if random.random() < 0.85:
                    lab_order = LaboratoryOrder(
                        order_number=f"ORD-{dob.year % 100}{random.randint(100000, 999999)}",
                        patient_id=patient.id,
                        encounter_id=encounter.id,
                        doctor_id=attending_doc.id,
                        hospital_id=hosp.id,
                        order_type="blood_work",
                        status="completed",
                        priority="routine",
                    )
                    session.add(lab_order)
                    await session.flush()
                    labs_created += 1

                    # Lab result container
                    lab_result = LabResult(
                        order_id=lab_order.id,
                        patient_id=patient.id,
                        encounter_id=encounter.id,
                        doctor_id=attending_doc.id,
                        hospital_id=hosp.id,
                        report_number=f"REP-{random.randint(100000, 999999)}",
                        status="final",
                        result_date=enc_date + timedelta(hours=3),
                        overall_interpretation=f"Laboratory panel completed: {chief_complaint}",
                    )
                    session.add(lab_result)
                    await session.flush()

                    # Result items
                    # Item 1: FBG
                    session.add(LabResultItem(
                        result_id=lab_result.id,
                        test_id=lab_tests[0].id,
                        test_name=lab_tests[0].test_name,
                        result_type="numeric",
                        result_value=str(fbg_val),
                        result_numeric=float(fbg_val),
                        unit="mg/dL",
                        abnormal_flag="high" if fbg_val > 100 else "normal",
                    ))
                    # Item 2: HbA1c
                    session.add(LabResultItem(
                        result_id=lab_result.id,
                        test_id=lab_tests[1].id,
                        test_name=lab_tests[1].test_name,
                        result_type="numeric",
                        result_value=str(hba1c_val),
                        result_numeric=float(hba1c_val),
                        unit="%",
                        abnormal_flag="high" if hba1c_val > 5.6 else "normal",
                    ))

                # Prescriptions (for non-healthy patients)
                if rx_med is not None and random.random() < 0.8:
                    rx = Prescription(
                        patient_id=patient.id,
                        encounter_id=encounter.id,
                        doctor_id=attending_doc.id,
                        hospital_id=hosp.id,
                        prescription_number=f"RX-{dob.year % 100}{random.randint(100000, 999999)}",
                        status="active",
                        prescribed_date=enc_date,
                    )
                    session.add(rx)
                    await session.flush()
                    rx_created += 1

                    rx_item = PrescriptionItem(
                        prescription_id=rx.id,
                        medication_id=rx_med.id,
                        dosage=rx_dose,
                        frequency="As directed",
                        duration_days=90,
                        quantity=90,
                        refills_allowed=2,
                    )
                    session.add(rx_item)
                    await session.flush()

                    # Medication Administration Record (MAR)
                    mar = MedicationAdministration(
                        administration_number=f"MAR-{dob.year % 100}{random.randint(100000, 999999)}",
                        patient_id=patient.id,
                        medication_id=rx_med.id,
                        prescription_id=rx.id,
                        encounter_id=encounter.id,
                        administered_by_id=attending_doc.id,
                        administered_at=enc_date + timedelta(hours=2),
                        dose_quantity=1.0,
                        dose_unit="tablet",
                        route="Oral",
                        status="given",
                    )
                    session.add(mar)
                    mar_created += 1

                # Medical Document (in 50% of encounters)
                if random.random() < 0.5:
                    doc_num = f"DOC-{dob.year % 100}{random.randint(100000, 999999)}"
                    doc = MedicalDocument(
                        patient_id=patient.id,
                        encounter_id=encounter.id,
                        category_id=doc_categories[0].id,
                        hospital_id=hosp.id,
                        document_number=doc_num,
                        title=f"Clinical Encounter Report: {dx_desc}",
                        author_id=attending_doc.id,
                        file_type="pdf",
                        mime_type="application/pdf",
                        file_size_bytes=random.randint(45000, 185000),
                        file_path=f"/uploads/documents/{doc_num}.pdf",
                        status="active",
                        confidentiality_level="normal",
                    )
                    session.add(doc)
                    documents_created += 1

                # Imaging Studies (in 45% of encounters)
                if random.random() < 0.45:
                    modality = "X-Ray" if cohort in ("diabetes", "hypertension_cvd") else random.choice(["CT", "MRI", "Ultrasound", "ECG"])
                    std_num = f"IMG-{dob.year % 100}{random.randint(100000, 999999)}"
                    img = ImagingStudy(
                        patient_id=patient.id,
                        encounter_id=encounter.id,
                        hospital_id=hosp.id,
                        ordering_doctor_id=attending_doc.id,
                        study_instance_uid=f"1.2.840.113619.2.{uuid.uuid4().hex[:16]}",
                        study_number=std_num,
                        accession_number=f"ACC-{dob.year % 100}{random.randint(100000, 999999)}",
                        modality=modality,
                        body_part="Chest" if modality == "X-Ray" else "Abdomen",
                        procedure_name=f"Standard diagnostic {modality} examination",
                        study_date=enc_date,
                        status="completed",
                    )
                    session.add(img)
                    imaging_created += 1

            # Allergies (1-2 per patient for 75% of patients)
            if random.random() < 0.80:
                allergy_item = random.choice([
                    ("drug", "Penicillin", "moderate"),
                    ("drug", "Sulfa Antibiotics", "mild"),
                    ("food", "Peanuts", "severe"),
                    ("environmental", "Dust Mites & Pollen", "mild"),
                ])
                session.add(Allergy(
                    patient_id=patient.id,
                    allergy_type=allergy_item[0],
                    allergen=allergy_item[1],
                    severity=allergy_item[2],
                    status="active",
                    onset_date=date.today() - timedelta(days=random.randint(200, 3000)),
                ))
                allergies_created += 1

            # Immunizations (2-3 per patient)
            vax_list = [
                ("Covishield (ChAdOx1 nCoV-19)", "207"),
                ("Hepatitis B Recombinant Vaccine", "45"),
                ("Tetanus, Diphtheria, Pertussis (Tdap)", "115"),
                ("Influenza Seasonal Quadrivalent", "150"),
            ]
            for vax_name, cvx in random.sample(vax_list, random.randint(2, 3)):
                session.add(Immunization(
                    patient_id=patient.id,
                    vaccine_name=vax_name,
                    cvx_code=cvx,
                    status="completed",
                    dose_number=1,
                    administration_date=date.today() - timedelta(days=random.randint(60, 900)),
                ))
                immunizations_created += 1

            # Appointments (1-2 per patient)
            for apt_offset in [random.randint(-120, -10), random.randint(5, 45)]:
                apt_start = datetime.now(timezone.utc) + timedelta(days=apt_offset, hours=random.randint(9, 16))
                apt_status = "completed" if apt_offset < 0 else "scheduled"
                session.add(Appointment(
                    patient_id=patient.id,
                    doctor_id=attending_doc.id,
                    hospital_id=hosp.id,
                    appointment_type="consultation" if apt_offset < 0 else "follow_up",
                    status=apt_status,
                    scheduled_start=apt_start,
                    scheduled_end=apt_start + timedelta(minutes=30),
                    reason=f"Scheduled clinical review: {cohort.replace('_', ' ').title()}",
                ))
                appointments_created += 1

            # Commit periodically
            if idx % 25 == 0 or idx == num_patients:
                await session.flush()
                logger.info(
                    "Progress: %d/%d patients processed (Encounters: %d, Diagnoses: %d, Labs: %d, Rx: %d, Appts: %d)",
                    idx, num_patients, encounters_created, diagnoses_created, labs_created, rx_created, appointments_created
                )

        await session.commit()
        logger.info(
            "=== Synthetic Dataset Generation Complete ===\n"
            "Patients: %d\n"
            "Hospitals: %d\n"
            "Departments: %d\n"
            "Clinicians: %d\n"
            "Encounters: %d\n"
            "Diagnoses: %d\n"
            "Vital Signs: %d\n"
            "Lab Orders: %d\n"
            "Prescriptions: %d\n"
            "MAR: %d\n"
            "Allergies: %d\n"
            "Immunizations: %d\n"
            "Appointments: %d\n"
            "Medical Documents: %d\n"
            "Imaging Studies: %d\n",
            patients_created, len(hospitals), len(departments), len(doctors),
            encounters_created, diagnoses_created, vitals_created,
            labs_created, rx_created, mar_created,
            allergies_created, immunizations_created,
            appointments_created, documents_created, imaging_created
        )


def main() -> None:
    parser = argparse.ArgumentParser(description="Deterministic synthetic healthcare data generator.")
    parser.add_argument("--patients", type=int, default=250, help="Number of synthetic patients to generate (default: 250)")
    parser.add_argument("--reset", action="store_true", help="Force regenerate even if targets exist")
    args = parser.parse_args()

    asyncio.run(generate_dataset(num_patients=args.patients, reset=args.reset))


if __name__ == "__main__":
    main()
