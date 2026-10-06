import {
  Hospital,
  Doctor,
  Patient,
  MedicalEncounter,
  LabOrder,
  Prescription,
  MedicalDocument,
  ImagingStudy,
  IntegrationConnector,
  AuditLog,
  BreakGlassEvent,
  NotificationItem
} from '../types';

export const mockHospitals: Hospital[] = [
  {
    id: 'hosp-1',
    name: 'Saint Jude Central Medical Center',
    code: 'SJM-CENTRAL',
    type: 'Teaching',
    status: 'Active',
    bedCapacity: 650,
    activeDoctors: 42,
    activePatients: 512,
    connectorType: 'FHIR',
    syncStatus: 'Active',
    lastSync: '2 minutes ago',
    location: 'Building A, Metro Health Square, Boston, MA',
    departments: ['Cardiology', 'Neurology', 'Oncology', 'Emergency', 'Pediatrics', 'Radiology'],
    contactEmail: 'interop@stjude-health.org',
    contactPhone: '+1 (555) 234-8901'
  },
  {
    id: 'hosp-2',
    name: 'Mayo Enterprise Healthcare Node',
    code: 'MAYO-EAST',
    type: 'General',
    status: 'Active',
    bedCapacity: 480,
    activeDoctors: 31,
    activePatients: 389,
    connectorType: 'REST',
    syncStatus: 'Active',
    lastSync: '5 minutes ago',
    location: 'Innovation Parkway, Rochester, MN',
    departments: ['Internal Medicine', 'Orthopedics', 'Urology', 'General Surgery', 'ICU'],
    contactEmail: 'data.sync@mayo-node.net',
    contactPhone: '+1 (555) 489-1120'
  },
  {
    id: 'hosp-3',
    name: 'Johns Hopkins Regional Specialty Node',
    code: 'JHU-SPECIALTY',
    type: 'Specialty',
    status: 'Active',
    bedCapacity: 320,
    activeDoctors: 24,
    activePatients: 245,
    connectorType: 'Database',
    syncStatus: 'Syncing',
    lastSync: 'Just now',
    location: 'Broadway Ave, Baltimore, MD',
    departments: ['Nephrology', 'Pulmonology', 'Endocrinology', 'Gastroenterology'],
    contactEmail: 'connect@jh-health.org',
    contactPhone: '+1 (555) 890-3344'
  },
  {
    id: 'hosp-4',
    name: 'Kaiser Permanente Community Care',
    code: 'KP-COMMUNITY',
    type: 'Clinic',
    status: 'Maintenance',
    bedCapacity: 120,
    activeDoctors: 14,
    activePatients: 98,
    connectorType: 'CSV',
    syncStatus: 'Warning',
    lastSync: '1 hour ago',
    location: 'Sunset Blvd, Los Angeles, CA',
    departments: ['Primary Care', 'Family Medicine', 'Urgent Care'],
    contactEmail: 'admin@kp-community.org',
    contactPhone: '+1 (555) 671-9988'
  }
];

export const mockDoctors: Doctor[] = [
  {
    id: 'doc-1',
    name: 'Dr. Sarah Jenkins, MD',
    title: 'Chief of Cardiology',
    specialization: 'Cardiology & Electrophysiology',
    hospitalId: 'hosp-1',
    hospitalName: 'Saint Jude Central Medical Center',
    department: 'Cardiology',
    email: 'sarah.jenkins@stjude-health.org',
    phone: '+1 (555) 301-4412',
    licenseNumber: 'MA-LIC-998412',
    status: 'Available',
    rating: 4.9,
    availability: 'Mon - Thu (08:00 AM - 04:00 PM)',
    totalPatients: 248,
    avatar: 'https://images.unsplash.com/photo-1559839734-2b71ea197ec2?auto=format&fit=crop&q=80&w=200'
  },
  {
    id: 'doc-2',
    name: 'Dr. Robert Chen, MD, PhD',
    title: 'Senior Neurologist',
    specialization: 'Neurology & Neuro-Oncology',
    hospitalId: 'hosp-1',
    hospitalName: 'Saint Jude Central Medical Center',
    department: 'Neurology',
    email: 'robert.chen@stjude-health.org',
    phone: '+1 (555) 301-8890',
    licenseNumber: 'MA-LIC-774120',
    status: 'In Surgery',
    rating: 4.8,
    availability: 'Tue - Fri (09:00 AM - 05:00 PM)',
    totalPatients: 195,
    avatar: 'https://images.unsplash.com/photo-1622253692010-333f2da6031d?auto=format&fit=crop&q=80&w=200'
  },
  {
    id: 'doc-3',
    name: 'Dr. Elena Rostova, MD',
    title: 'Lead Pulmonologist',
    specialization: 'Pulmonology & Critical Care',
    hospitalId: 'hosp-2',
    hospitalName: 'Mayo Enterprise Healthcare Node',
    department: 'Pulmonology',
    email: 'elena.rostova@mayo-node.net',
    phone: '+1 (555) 489-3321',
    licenseNumber: 'MN-LIC-551092',
    status: 'Available',
    rating: 4.95,
    availability: 'Mon - Fri (08:30 AM - 04:30 PM)',
    totalPatients: 310,
    avatar: 'https://images.unsplash.com/photo-1594824813566-78a99478f71d?auto=format&fit=crop&q=80&w=200'
  },
  {
    id: 'doc-4',
    name: 'Dr. Marcus Vance, MD',
    title: 'Emergency Physician',
    specialization: 'Emergency Medicine & Trauma',
    hospitalId: 'hosp-3',
    hospitalName: 'Johns Hopkins Regional Specialty Node',
    department: 'Emergency',
    email: 'marcus.vance@jh-health.org',
    phone: '+1 (555) 890-4411',
    licenseNumber: 'MD-LIC-881234',
    status: 'On Call',
    rating: 4.7,
    availability: '24/7 Shift Rotation',
    totalPatients: 420,
    avatar: 'https://images.unsplash.com/photo-1612349317150-e413f6a5b16d?auto=format&fit=crop&q=80&w=200'
  }
];

export const mockPatients: Patient[] = [
  {
    id: 'pat-1',
    mrn: 'MRN-8849102',
    mpiId: 'MPI-GLOBAL-10928',
    name: 'Michael R. Vance',
    gender: 'Male',
    dob: '1978-04-12',
    age: 48,
    phone: '+1 (555) 123-9988',
    email: 'michael.vance@email.com',
    address: '742 Evergreen Terrace, Springfield, MA 02108',
    bloodType: 'O Positive',
    insuranceProvider: 'BlueCross BlueShield Premier',
    policyNumber: 'BCBS-9918234-A',
    emergencyContact: {
      name: 'Eleanor Vance',
      relationship: 'Spouse',
      phone: '+1 (555) 123-9989'
    },
    isMergeCandidate: true,
    mergeCandidateDetails: {
      potentialMatchMpi: 'MPI-GLOBAL-10999',
      hospitalName: 'Mayo Enterprise Healthcare Node',
      confidenceScore: 94.8
    },
    hospitalIds: [
      { hospitalName: 'Saint Jude Central Medical Center', mrn: 'MRN-8849102' },
      { hospitalName: 'Mayo Enterprise Healthcare Node', mrn: 'MAY-PAT-7741' }
    ],
    summary: '48-year-old male with type 2 diabetes mellitus, essential hypertension, and mild dyslipidemia. Currently managed with metformin and lisinopril.',
    vitals: {
      bloodPressure: '128/82 mmHg',
      heartRate: 72,
      temperature: 98.6,
      oxygenSaturation: 99,
      respiratoryRate: 16,
      bmi: 26.4,
      recordedAt: '2026-08-05 09:15 AM'
    },
    allergies: [
      { id: 'alg-1', allergen: 'Penicillin VK', severity: 'Severe', reaction: 'Anaphylaxis & Urticaria', diagnosedDate: '2015-06-12' },
      { id: 'alg-2', allergen: 'Shellfish', severity: 'Moderate', reaction: 'Facial swelling & Hives', diagnosedDate: '2018-09-04' }
    ],
    conditions: [
      { id: 'cnd-1', icd10Code: 'E11.9', description: 'Type 2 diabetes mellitus without complications', category: 'Chronic', status: 'Active', diagnosedDate: '2020-02-14', diagnosedBy: 'Dr. Sarah Jenkins' },
      { id: 'cnd-2', icd10Code: 'I10', description: 'Essential (primary) hypertension', category: 'Chronic', status: 'Active', diagnosedDate: '2019-11-03', diagnosedBy: 'Dr. Sarah Jenkins' }
    ],
    immunizations: [
      { id: 'imm-1', vaccineName: 'Influenza Annual High-Dose', dateAdministered: '2025-10-15', administeredBy: 'Nurse R. Miller', status: 'Completed' },
      { id: 'imm-2', vaccineName: 'COVID-19 mRNA Booster', dateAdministered: '2025-11-01', administeredBy: 'Nurse R. Miller', status: 'Completed' },
      { id: 'imm-3', vaccineName: 'Tdap (Tetanus, Diphtheria, Pertussis)', dateAdministered: '2021-04-20', administeredBy: 'Clinic Staff', status: 'Completed' }
    ],
    primaryDoctor: 'Dr. Sarah Jenkins, MD',
    hospitalAffiliation: 'Saint Jude Central Medical Center'
  },
  {
    id: 'pat-2',
    mrn: 'MRN-7710293',
    mpiId: 'MPI-GLOBAL-22019',
    name: 'Clarissa Montgomery',
    gender: 'Female',
    dob: '1985-09-24',
    age: 40,
    phone: '+1 (555) 345-8812',
    email: 'cmontgomery@designtech.io',
    address: '120 Beacon Street, Apt 4B, Boston, MA 02116',
    bloodType: 'A Positive',
    insuranceProvider: 'Aetna Health Choice Gold',
    policyNumber: 'AET-8871029-C',
    emergencyContact: {
      name: 'David Montgomery',
      relationship: 'Brother',
      phone: '+1 (555) 345-9900'
    },
    isMergeCandidate: false,
    hospitalIds: [
      { hospitalName: 'Saint Jude Central Medical Center', mrn: 'MRN-7710293' }
    ],
    summary: '40-year-old female presenting for routine follow-up on persistent asthma and allergic rhinitis. Compliant with Fluticasone inhaler.',
    vitals: {
      bloodPressure: '116/74 mmHg',
      heartRate: 68,
      temperature: 98.4,
      oxygenSaturation: 98,
      respiratoryRate: 14,
      bmi: 22.1,
      recordedAt: '2026-08-06 10:30 AM'
    },
    allergies: [
      { id: 'alg-3', allergen: 'Latex', severity: 'Mild', reaction: 'Contact dermatitis', diagnosedDate: '2016-03-10' }
    ],
    conditions: [
      { id: 'cnd-3', icd10Code: 'J45.909', description: 'Unspecified asthma, uncomplicated', category: 'Chronic', status: 'Active', diagnosedDate: '2012-08-19', diagnosedBy: 'Dr. Elena Rostova' }
    ],
    immunizations: [
      { id: 'imm-4', vaccineName: 'Influenza Quadrivalent', dateAdministered: '2025-09-28', administeredBy: 'HealthHub Pharmacy', status: 'Completed' }
    ],
    primaryDoctor: 'Dr. Elena Rostova, MD',
    hospitalAffiliation: 'Mayo Enterprise Healthcare Node'
  },
  {
    id: 'pat-3',
    mrn: 'MRN-4491028',
    mpiId: 'MPI-GLOBAL-33104',
    name: 'David K. Henderson',
    gender: 'Male',
    dob: '1962-11-05',
    age: 63,
    phone: '+1 (555) 771-0022',
    email: 'dhenderson62@charter.net',
    address: '45 Oak Ridge Lane, Worcester, MA 01604',
    bloodType: 'B Negative',
    insuranceProvider: 'Medicare Advantage Part C',
    policyNumber: 'MED-994102-H',
    emergencyContact: {
      name: 'Sarah Henderson',
      relationship: 'Daughter',
      phone: '+1 (555) 771-0023'
    },
    isMergeCandidate: true,
    mergeCandidateDetails: {
      potentialMatchMpi: 'MPI-GLOBAL-33190',
      hospitalName: 'Johns Hopkins Regional Specialty Node',
      confidenceScore: 98.2
    },
    hospitalIds: [
      { hospitalName: 'Saint Jude Central Medical Center', mrn: 'MRN-4491028' },
      { hospitalName: 'Johns Hopkins Regional Specialty Node', mrn: 'JHU-9921' }
    ],
    summary: '63-year-old male post-percutaneous coronary intervention (PCI) with drug-eluting stent. On dual antiplatelet therapy (DAPT).',
    vitals: {
      bloodPressure: '134/86 mmHg',
      heartRate: 76,
      temperature: 98.7,
      oxygenSaturation: 97,
      respiratoryRate: 18,
      bmi: 28.9,
      recordedAt: '2026-08-04 02:45 PM'
    },
    allergies: [],
    conditions: [
      { id: 'cnd-4', icd10Code: 'I25.10', description: 'Atherosclerotic heart disease of native coronary artery', category: 'Chronic', status: 'Active', diagnosedDate: '2024-05-11', diagnosedBy: 'Dr. Sarah Jenkins' }
    ],
    immunizations: [],
    primaryDoctor: 'Dr. Sarah Jenkins, MD',
    hospitalAffiliation: 'Saint Jude Central Medical Center'
  }
];

export const mockEncounters: MedicalEncounter[] = [
  {
    id: 'enc-1',
    patientId: 'pat-1',
    patientName: 'Michael R. Vance',
    doctorName: 'Dr. Sarah Jenkins, MD',
    hospitalName: 'Saint Jude Central Medical Center',
    date: '2026-08-05 09:30 AM',
    type: 'Outpatient',
    status: 'Completed',
    chiefComplaint: 'Follow-up appointment for Type 2 Diabetes management & HbA1c review.',
    diagnosis: 'E11.9 Type 2 Diabetes Mellitus, controlled on oral agents.',
    soapNote: {
      subjective: 'Patient reports feeling well overall with no hypoglycemia episodes. Adhering to 1500mg Metformin daily and moderate walking routine 4x per week.',
      objective: 'BP 128/82 mmHg, HR 72 bpm, BMI 26.4. Recent HbA1c lab result: 6.8% (Target < 7.0%). Fasting blood glucose: 112 mg/dL.',
      assessment: 'Type 2 Diabetes Mellitus well-controlled on Metformin mono-therapy. Mild essential hypertension stable.',
      plan: '1. Continue Metformin 1000mg BID.\n2. Recheck HbA1c in 3 months.\n3. Schedule routine annual ophthalmology dilated eye exam.\n4. Dietary consultation for low-glycemic meal planning.',
      signedBy: 'Dr. Sarah Jenkins, MD',
      signedAt: '2026-08-05 10:15 AM'
    }
  },
  {
    id: 'enc-2',
    patientId: 'pat-2',
    patientName: 'Clarissa Montgomery',
    doctorName: 'Dr. Elena Rostova, MD',
    hospitalName: 'Mayo Enterprise Healthcare Node',
    date: '2026-08-06 10:30 AM',
    type: 'Outpatient',
    status: 'Completed',
    chiefComplaint: 'Mild nocturnal wheezing and seasonal asthma flare-up.',
    diagnosis: 'J45.909 Asthma, mild persistent with acute exacerbation.',
    soapNote: {
      subjective: 'Patient notes increased coughing at night over past 2 weeks following pollen count spike.',
      objective: 'Lungs clear to auscultation bilaterally, slight end-expiratory wheeze on forced expiration. SpO2 98% on room air.',
      assessment: 'Mild asthma exacerbation secondary to seasonal aero-allergens.',
      plan: '1. Add Budesonide/Formoterol 160/4.5 mcg inhaler 2 puffs BID.\n2. Albuterol HFA as rescue inhaler PRN.\n3. Follow up in 4 weeks.',
      signedBy: 'Dr. Elena Rostova, MD',
      signedAt: '2026-08-06 11:00 AM'
    }
  }
];

export const mockLabOrders: LabOrder[] = [
  {
    id: 'lab-1',
    orderNumber: 'LAB-2026-8891',
    patientId: 'pat-1',
    patientName: 'Michael R. Vance',
    testName: 'Hemoglobin A1c (HbA1c)',
    category: 'Biochemistry',
    orderedBy: 'Dr. Sarah Jenkins',
    hospitalName: 'Saint Jude Central Medical Center',
    orderDate: '2026-08-04 08:00 AM',
    resultDate: '2026-08-05 07:30 AM',
    status: 'Completed',
    resultValue: '6.8',
    referenceRange: '4.0 - 5.6',
    unit: '%',
    isCritical: false,
    notes: 'In control for diabetic patient.'
  },
  {
    id: 'lab-2',
    orderNumber: 'LAB-2026-9902',
    patientId: 'pat-3',
    patientName: 'David K. Henderson',
    testName: 'Serum Potassium (K+)',
    category: 'Biochemistry',
    orderedBy: 'Dr. Marcus Vance',
    hospitalName: 'Johns Hopkins Regional Specialty Node',
    orderDate: '2026-08-06 01:15 PM',
    resultDate: '2026-08-06 02:30 PM',
    status: 'Critical Alert',
    resultValue: '6.3',
    referenceRange: '3.5 - 5.1',
    unit: 'mmol/L',
    isCritical: true,
    notes: 'CRITICAL VALUE ALERT: Hyperkalemia detected. Immediate physician notification dispatched.'
  },
  {
    id: 'lab-3',
    orderNumber: 'LAB-2026-9915',
    patientId: 'pat-2',
    patientName: 'Clarissa Montgomery',
    testName: 'Complete Blood Count (CBC) with Differential',
    category: 'Hematology',
    orderedBy: 'Dr. Elena Rostova',
    hospitalName: 'Mayo Enterprise Healthcare Node',
    orderDate: '2026-08-06 10:45 AM',
    resultDate: '2026-08-06 11:30 AM',
    status: 'Completed',
    resultValue: 'WBC 7.4, Hgb 13.8, Plt 240',
    referenceRange: 'WBC: 4.5-11.0 k/uL',
    unit: 'k/uL',
    isCritical: false,
    notes: 'Normal cell counts.'
  },
  {
    id: 'lab-4',
    orderNumber: 'LAB-2026-9940',
    patientId: 'pat-1',
    patientName: 'Michael R. Vance',
    testName: 'Comprehensive Metabolic Panel (CMP)',
    category: 'Biochemistry',
    orderedBy: 'Dr. Sarah Jenkins',
    hospitalName: 'Saint Jude Central Medical Center',
    orderDate: '2026-08-06 03:00 PM',
    status: 'In Progress',
    isCritical: false,
    notes: 'Sample received at lab floor 3.'
  }
];

export const mockPrescriptions: Prescription[] = [
  {
    id: 'rx-1',
    prescriptionNumber: 'RX-774910',
    patientId: 'pat-1',
    patientName: 'Michael R. Vance',
    doctorName: 'Dr. Sarah Jenkins, MD',
    medication: 'Metformin Hydrochloride ER',
    dosage: '1000 mg',
    frequency: 'Twice daily with meals',
    duration: '90 Days',
    refills: 3,
    status: 'Active',
    prescribedDate: '2026-08-05',
    instructions: 'Take 1 tablet in the morning and 1 tablet with dinner. Do not crush.'
  },
  {
    id: 'rx-2',
    prescriptionNumber: 'RX-774911',
    patientId: 'pat-1',
    patientName: 'Michael R. Vance',
    doctorName: 'Dr. Sarah Jenkins, MD',
    medication: 'Lisinopril',
    dosage: '10 mg',
    frequency: 'Once daily in the morning',
    duration: '90 Days',
    refills: 3,
    status: 'Active',
    prescribedDate: '2026-08-05',
    instructions: 'Monitor blood pressure weekly.'
  },
  {
    id: 'rx-3',
    prescriptionNumber: 'RX-881203',
    patientId: 'pat-2',
    patientName: 'Clarissa Montgomery',
    doctorName: 'Dr. Elena Rostova, MD',
    medication: 'Budesonide/Formoterol (Symbicort)',
    dosage: '160 mcg / 4.5 mcg',
    frequency: '2 puffs twice daily',
    duration: '30 Days',
    refills: 2,
    status: 'Active',
    prescribedDate: '2026-08-06',
    instructions: 'Rinse mouth with water after inhalation.'
  }
];

export const mockMedicalDocuments: MedicalDocument[] = [
  {
    id: 'doc-rec-1',
    title: 'Inpatient Discharge Summary - Cardiology',
    category: 'Discharge Summary',
    patientId: 'pat-1',
    patientName: 'Michael R. Vance',
    uploadDate: '2026-07-28 04:12 PM',
    fileSize: '2.4 MB',
    version: 'v1.2',
    uploadedBy: 'Dr. Sarah Jenkins',
    status: 'Processed',
    ocrStatus: 'Coming in Sprint 7',
    fileUrl: '/sample-discharge-summary.pdf'
  },
  {
    id: 'doc-rec-2',
    title: 'Operative & Stent Placement Record',
    category: 'Operative Note',
    patientId: 'pat-3',
    patientName: 'David K. Henderson',
    uploadDate: '2026-08-01 11:30 AM',
    fileSize: '4.1 MB',
    version: 'v1.0',
    uploadedBy: 'Dr. Marcus Vance',
    status: 'Processed',
    ocrStatus: 'Coming in Sprint 7',
    fileUrl: '/sample-op-report.pdf'
  },
  {
    id: 'doc-rec-3',
    title: 'Consultation Note - Allergy & Immunology',
    category: 'Consultation',
    patientId: 'pat-2',
    patientName: 'Clarissa Montgomery',
    uploadDate: '2026-08-06 09:15 AM',
    fileSize: '1.8 MB',
    version: 'v1.0',
    uploadedBy: 'Dr. Elena Rostova',
    status: 'Pending OCR',
    ocrStatus: 'Coming in Sprint 7',
    fileUrl: '/sample-allergy-consult.pdf'
  }
];

export const mockImagingStudies: ImagingStudy[] = [
  {
    id: 'img-1',
    accessionNumber: 'ACC-2026-9901',
    patientId: 'pat-1',
    patientName: 'Michael R. Vance',
    modality: 'CT',
    bodyPart: 'Chest w/ Contrast',
    studyDate: '2026-08-02 02:15 PM',
    orderingPhysician: 'Dr. Sarah Jenkins',
    totalImages: 340,
    status: 'Completed',
    radiologistReport: 'IMPRESSION: No acute pulmonary embolism or thoracic aortic dissection. Mild bi-basilar atelectasis noted.',
    dicomThumbnail: 'https://images.unsplash.com/photo-1516549655169-df83a0774514?auto=format&fit=crop&q=80&w=400'
  },
  {
    id: 'img-2',
    accessionNumber: 'ACC-2026-8812',
    patientId: 'pat-3',
    patientName: 'David K. Henderson',
    modality: 'X-Ray',
    bodyPart: 'Chest PA & Lateral',
    studyDate: '2026-08-05 10:00 AM',
    orderingPhysician: 'Dr. Marcus Vance',
    totalImages: 2,
    status: 'Completed',
    radiologistReport: 'IMPRESSION: Cardiac silhouette within normal limits. Clear pulmonary parenchyma.',
    dicomThumbnail: 'https://images.unsplash.com/photo-1530497610245-94d3c16cda28?auto=format&fit=crop&q=80&w=400'
  },
  {
    id: 'img-3',
    accessionNumber: 'ACC-2026-7734',
    patientId: 'pat-2',
    patientName: 'Clarissa Montgomery',
    modality: 'MRI',
    bodyPart: 'Brain w/ & w/o Contrast',
    studyDate: '2026-08-06 08:30 AM',
    orderingPhysician: 'Dr. Robert Chen',
    totalImages: 180,
    status: 'Pending Report',
    radiologistReport: 'Report in draft status by Radiologist Dr. A. Sterling.',
    dicomThumbnail: 'https://images.unsplash.com/photo-1559757175-5700dde675bc?auto=format&fit=crop&q=80&w=400'
  }
];

export const mockIntegrationConnectors: IntegrationConnector[] = [
  {
    id: 'conn-1',
    name: 'Saint Jude FHIR R4 Enterprise Feeder',
    type: 'FHIR',
    hospitalName: 'Saint Jude Central Medical Center',
    status: 'Active',
    lastSync: '2 minutes ago',
    recordsImported: 48920,
    errorCount: 2,
    healthScore: 99.4,
    retryQueueCount: 0,
    dataTransformationStatus: 'Validated',
    validationStatus: 'Passed',
    endpointUrl: 'https://fhir.stjude-health.org/r4/Observation'
  },
  {
    id: 'conn-2',
    name: 'Mayo Epic REST API Gateway',
    type: 'REST',
    hospitalName: 'Mayo Enterprise Healthcare Node',
    status: 'Active',
    lastSync: '5 minutes ago',
    recordsImported: 34110,
    errorCount: 0,
    healthScore: 100,
    retryQueueCount: 0,
    dataTransformationStatus: 'Validated',
    validationStatus: 'Passed',
    endpointUrl: 'https://api.mayo-node.net/v1/patient-feed'
  },
  {
    id: 'conn-3',
    name: 'Johns Hopkins SQL Replication Database Connector',
    type: 'Database',
    hospitalName: 'Johns Hopkins Regional Specialty Node',
    status: 'Syncing',
    lastSync: 'Just now',
    recordsImported: 22800,
    errorCount: 14,
    healthScore: 94.2,
    retryQueueCount: 3,
    dataTransformationStatus: 'Processing',
    validationStatus: 'Pending',
    endpointUrl: 'jdbc:postgresql://db.jh-health.org:5432/ehr_prod'
  },
  {
    id: 'conn-4',
    name: 'Kaiser Community CSV Batch Ingestion Pipeline',
    type: 'CSV',
    hospitalName: 'Kaiser Permanente Community Care',
    status: 'Warning',
    lastSync: '1 hour ago',
    recordsImported: 9140,
    errorCount: 38,
    healthScore: 82.5,
    retryQueueCount: 12,
    dataTransformationStatus: 'Warning',
    validationStatus: 'Passed',
    endpointUrl: 'sftp://ingest.kp-community.org/batch/daily/'
  }
];

export const mockAuditLogs: AuditLog[] = [
  {
    id: 'log-101',
    timestamp: '2026-08-06 10:32:15',
    userName: 'Dr. Sarah Jenkins',
    userRole: 'Attending Physician',
    action: 'VIEW_PATIENT_RECORD',
    resource: 'Patient MRN-8849102 (Michael R. Vance)',
    ipAddress: '192.168.1.104',
    status: 'SUCCESS',
    severity: 'Low'
  },
  {
    id: 'log-102',
    timestamp: '2026-08-06 10:28:40',
    userName: 'Dr. Marcus Vance',
    userRole: 'Emergency Physician',
    action: 'BREAK_GLASS_OVERRIDE',
    resource: 'Patient MRN-4491028 (David K. Henderson)',
    ipAddress: '10.0.4.19',
    status: 'WARNING',
    severity: 'High'
  },
  {
    id: 'log-103',
    timestamp: '2026-08-06 09:45:00',
    userName: 'System Interop Engine',
    userRole: 'Service Account',
    action: 'FHIR_RESOURCE_INGEST',
    resource: 'Observation Bundle #99214',
    ipAddress: '127.0.0.1',
    status: 'SUCCESS',
    severity: 'Low'
  },
  {
    id: 'log-104',
    timestamp: '2026-08-06 08:14:22',
    userName: 'Unknown User (Failed Auth)',
    userRole: 'Guest',
    action: 'LOGIN_ATTEMPT',
    resource: '/api/v1/auth/token',
    ipAddress: '185.220.101.4',
    status: 'DENIED',
    severity: 'Critical'
  }
];

export const mockBreakGlassEvents: BreakGlassEvent[] = [
  {
    id: 'bg-1',
    timestamp: '2026-08-06 10:28:40',
    doctorName: 'Dr. Marcus Vance',
    patientMrn: 'MRN-4491028',
    patientName: 'David K. Henderson',
    reason: 'Acute Chest Pain in Emergency Department - Emergency Unrestricted Chart Access Required.',
    approvedBy: 'Auto-Approved (EMERGENCY_POLICY_04)',
    status: 'ACTIVE'
  },
  {
    id: 'bg-2',
    timestamp: '2026-08-03 14:15:00',
    doctorName: 'Dr. Robert Chen',
    patientMrn: 'MRN-8849102',
    patientName: 'Michael R. Vance',
    reason: 'Unscheduled Neurological Consultation - Cross-Hospital Record Override.',
    approvedBy: 'Chief Medical Officer (Dr. S. Jenkins)',
    status: 'REVIEWED'
  }
];

export const mockNotifications: NotificationItem[] = [
  {
    id: 'notif-1',
    title: 'Critical Lab Result Ready',
    message: 'Serum Potassium (K+) 6.3 mmol/L for patient David K. Henderson (MRN-4491028). Immediate attention required.',
    timestamp: '10 minutes ago',
    type: 'lab',
    severity: 'critical',
    read: false,
    link: '/laboratory'
  },
  {
    id: 'notif-2',
    title: 'Connector Sync Failure Warning',
    message: 'Kaiser Community CSV Batch Ingestion Pipeline reported 12 unparsed records in retry queue.',
    timestamp: '45 minutes ago',
    type: 'connector',
    severity: 'warning',
    read: false,
    link: '/integration'
  },
  {
    id: 'notif-3',
    title: 'Appointment Reminder',
    message: '3 appointments scheduled for Dr. Sarah Jenkins starting at 02:00 PM today.',
    timestamp: '2 hours ago',
    type: 'appointment',
    severity: 'info',
    read: true,
    link: '/appointments'
  },
  {
    id: 'notif-4',
    title: 'System Security Alert',
    message: 'Break Glass override event logged by Dr. Marcus Vance for Patient MRN-4491028.',
    timestamp: '3 hours ago',
    type: 'system',
    severity: 'warning',
    read: true,
    link: '/security'
  }
];
