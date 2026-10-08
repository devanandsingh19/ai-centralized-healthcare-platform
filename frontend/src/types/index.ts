export type ConnectorType = 'REST' | 'Database' | 'CSV' | 'FHIR' | 'HL7v2';
export type ConnectorStatus = 'Active' | 'Syncing' | 'Error' | 'Paused' | 'Warning';

export interface Hospital {
  id: string;
  name: string;
  code: string;
  type: 'General' | 'Specialty' | 'Teaching' | 'Clinic';
  status: 'Active' | 'Maintenance' | 'Syncing';
  bedCapacity: number;
  activeDoctors: number;
  activePatients: number;
  connectorType: ConnectorType;
  syncStatus: ConnectorStatus;
  lastSync: string;
  location: string;
  departments: string[];
  contactEmail: string;
  contactPhone: string;
}

export interface Doctor {
  id: string;
  name: string;
  title: string;
  specialization: string;
  hospitalId: string;
  hospitalName: string;
  department: string;
  email: string;
  phone: string;
  licenseNumber: string;
  status: 'Available' | 'In Surgery' | 'On Call' | 'Off Duty';
  rating: number;
  availability: string;
  totalPatients: number;
  avatar: string;
}

export interface VitalSigns {
  bloodPressure: string; // e.g. "120/80 mmHg"
  heartRate: number; // bpm
  temperature: number; // °F
  oxygenSaturation: number; // %
  respiratoryRate: number; // bpm
  bmi: number;
  recordedAt: string;
}

export interface Allergy {
  id: string;
  allergen: string;
  severity: 'Mild' | 'Moderate' | 'Severe' | 'Life-Threatening';
  reaction: string;
  diagnosedDate: string;
}

export interface Condition {
  id: string;
  icd10Code: string;
  description: string;
  category: 'Chronic' | 'Acute';
  status: 'Active' | 'Resolved' | 'In Remission';
  diagnosedDate: string;
  diagnosedBy: string;
}

export interface Immunization {
  id: string;
  vaccineName: string;
  dateAdministered: string;
  administeredBy: string;
  status: 'Completed' | 'Due' | 'Overdue';
}

export interface Patient {
  id: string;
  mrn: string;
  mpiId: string;
  name: string;
  gender: 'Male' | 'Female' | 'Other';
  dob: string;
  age: number;
  phone: string;
  email: string;
  address: string;
  bloodType: string;
  insuranceProvider: string;
  policyNumber: string;
  emergencyContact: {
    name: string;
    relationship: string;
    phone: string;
  };
  isMergeCandidate: boolean;
  mergeCandidateDetails?: {
    potentialMatchMpi: string;
    hospitalName: string;
    confidenceScore: number; // percentage
  };
  hospitalIds: { hospitalName: string; mrn: string }[];
  summary: string;
  vitals: VitalSigns;
  allergies: Allergy[];
  conditions: Condition[];
  immunizations: Immunization[];
  primaryDoctor: string;
  hospitalAffiliation: string;
}

export interface SOAPNote {
  subjective: string;
  objective: string;
  assessment: string;
  plan: string;
  signedBy: string;
  signedAt: string;
}

export interface MedicalEncounter {
  id: string;
  patientId: string;
  patientName: string;
  doctorName: string;
  hospitalName: string;
  date: string;
  type: 'Inpatient' | 'Outpatient' | 'Emergency' | 'Telehealth';
  status: 'Completed' | 'In Progress' | 'Scheduled';
  chiefComplaint: string;
  diagnosis: string;
  soapNote?: SOAPNote;
}

export interface LabOrder {
  id: string;
  orderNumber: string;
  patientId: string;
  patientName: string;
  testName: string;
  category: 'Hematology' | 'Biochemistry' | 'Microbiology' | 'Pathology' | 'Genetics';
  orderedBy: string;
  hospitalName: string;
  orderDate: string;
  resultDate?: string;
  status: 'Pending' | 'In Progress' | 'Completed' | 'Critical Alert';
  resultValue?: string;
  referenceRange?: string;
  unit?: string;
  isCritical: boolean;
  notes?: string;
}

export interface Prescription {
  id: string;
  prescriptionNumber: string;
  patientId: string;
  patientName: string;
  doctorName: string;
  medication: string;
  dosage: string;
  frequency: string;
  duration: string;
  refills: number;
  status: 'Active' | 'Discontinued' | 'Pending Refill' | 'Expired';
  prescribedDate: string;
  instructions: string;
}

export interface MedicalDocument {
  id: string;
  title: string;
  category: 'Discharge Summary' | 'Lab Report' | 'Operative Note' | 'Consultation' | 'Insurance Claim';
  patientId: string;
  patientName: string;
  uploadDate: string;
  fileSize: string;
  version: string;
  uploadedBy: string;
  status: 'Processed' | 'Pending OCR' | 'Archived';
  ocrStatus: 'Coming in Sprint 7' | 'Processed' | 'Failed';
  fileUrl?: string;
  notes?: string;
  description?: string;
}

export interface ImagingStudy {
  id: string;
  accessionNumber: string;
  patientId: string;
  patientName: string;
  modality: 'CT' | 'MRI' | 'X-Ray' | 'Ultrasound' | 'PET-Scan';
  bodyPart: string;
  studyDate: string;
  orderingPhysician: string;
  totalImages: number;
  status: 'Completed' | 'Pending Report' | 'In Progress';
  radiologistReport: string;
  dicomThumbnail: string;
}

export interface IntegrationConnector {
  id: string;
  name: string;
  type: ConnectorType;
  hospitalName: string;
  status: ConnectorStatus;
  lastSync: string;
  recordsImported: number;
  errorCount: number;
  healthScore: number; // 0-100
  retryQueueCount: number;
  dataTransformationStatus: 'Validated' | 'Processing' | 'Warning' | 'Error';
  validationStatus: 'Passed' | 'Pending' | 'Failed';
  endpointUrl: string;
}

export interface AuditLog {
  id: string;
  timestamp: string;
  userName: string;
  userRole: string;
  action: string;
  resource: string;
  ipAddress: string;
  status: 'SUCCESS' | 'WARNING' | 'DENIED' | 'FAILURE';
  severity: 'Low' | 'Medium' | 'High' | 'Critical';
}

export interface BreakGlassEvent {
  id: string;
  timestamp: string;
  doctorName: string;
  patientMrn: string;
  patientName: string;
  reason: string;
  approvedBy: string;
  status: 'ACTIVE' | 'REVIEWED' | 'EXPIRED';
}

export interface NotificationItem {
  id: string;
  title: string;
  message: string;
  timestamp: string;
  type: 'lab' | 'appointment' | 'system' | 'connector';
  severity: 'info' | 'warning' | 'critical' | 'success';
  read: boolean;
  link?: string;
}

export interface AppointmentItem {
  id: string;
  patientId: string;
  patientName: string;
  doctorId?: string;
  doctorName?: string;
  hospitalId: string;
  hospitalName?: string;
  departmentName?: string;
  appointmentType: 'consultation' | 'follow_up' | 'procedure' | 'lab' | 'imaging' | 'vaccination' | 'teleconsult';
  status: 'scheduled' | 'confirmed' | 'checked_in' | 'in_progress' | 'completed' | 'cancelled' | 'no_show' | 'rescheduled';
  scheduledStart: string;
  scheduledEnd: string;
  reason?: string;
  notes?: string;
}

