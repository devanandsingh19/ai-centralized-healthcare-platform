import React, { useState, useEffect } from 'react';
import { useSearchParams } from 'react-router-dom';
import {
  Users,
  Search,
  Filter,
  Activity,
  GitMerge,
  ShieldAlert,
  FileText,
  Calendar,
  AlertTriangle,
  TestTube2,
  Pill,
  FolderKanban,
  Binary,
  Heart,
  ChevronRight,
  UserCheck,
  CheckCircle2,
  Info,
  Building2,
  Clock
} from 'lucide-react';
import {
  usePatients,
  useEncounters,
  useLabOrders,
  usePrescriptions,
  useMedicalDocuments,
  useImagingStudies,
  usePatientTimeline,
  usePatientVitals,
  usePatientDiagnoses,
  usePatientAllergies,
  usePatientImmunizations
} from '../services/api';
import { Patient } from '../types';
import { Badge } from '../components/common/Badge';

export const Patients: React.FC = () => {
  const [searchParams, setSearchParams] = useSearchParams();
  const patientIdParam = searchParams.get('id');

  const { data: patients, isLoading } = usePatients();
  const { data: encounters } = useEncounters();
  const { data: labOrders } = useLabOrders();
  const { data: prescriptions } = usePrescriptions();
  const { data: documents } = useMedicalDocuments();
  const { data: imagingStudies } = useImagingStudies();

  const [searchQuery, setSearchQuery] = useState('');
  const [activeTab, setActiveTab] = useState<
    | 'Overview'
    | 'Timeline'
    | 'Encounters'
    | 'Diagnoses'
    | 'Allergies'
    | 'Immunizations'
    | 'Vitals'
    | 'Laboratory'
    | 'Prescriptions'
    | 'Medical Documents'
    | 'Imaging'
    | 'Appointments'
  >('Overview');

  const [selectedPatient, setSelectedPatient] = useState<Patient | null>(null);
  const [isMergeModalOpen, setIsMergeModalOpen] = useState(false);

  const { data: timelineEvents } = usePatientTimeline(selectedPatient?.id);
  const { data: vitalsList } = usePatientVitals(selectedPatient?.id);
  const { data: diagnosesList } = usePatientDiagnoses(selectedPatient?.id);
  const { data: allergiesList } = usePatientAllergies(selectedPatient?.id);
  const { data: immunizationsList } = usePatientImmunizations(selectedPatient?.id);

  const latestVitals = vitalsList && vitalsList.length > 0 ? vitalsList[0] : null;
  const bpDisplay = latestVitals ? `${latestVitals.systolic_bp}/${latestVitals.diastolic_bp} mmHg` : 'No recorded value';
  const hrDisplay = latestVitals?.heart_rate ? `${latestVitals.heart_rate} bpm` : 'No recorded value';
  const spo2Display = latestVitals?.oxygen_saturation ? `${latestVitals.oxygen_saturation}%` : 'No recorded value';
  const bmiDisplay = latestVitals?.bmi ? `${latestVitals.bmi}` : 'No recorded value';
  const tempDisplay = latestVitals?.temperature ? `${latestVitals.temperature} ${latestVitals.temperature_unit || '°F'}` : 'No recorded value';
  const rrDisplay = latestVitals?.respiratory_rate ? `${latestVitals.respiratory_rate} /min` : 'No recorded value';

  useEffect(() => {
    if (patients && patients.length > 0) {
      if (patientIdParam) {
        const found = patients.find(p => p.id === patientIdParam || p.mrn === patientIdParam);
        if (found) setSelectedPatient(found);
        else setSelectedPatient(patients[0]);
      } else if (!selectedPatient) {
        setSelectedPatient(patients[0]);
      }
    }
  }, [patients, patientIdParam]);

  const filteredPatients = (patients || []).filter(
    p =>
      p.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
      p.mrn.toLowerCase().includes(searchQuery.toLowerCase()) ||
      p.mpiId.toLowerCase().includes(searchQuery.toLowerCase()) ||
      p.insuranceProvider.toLowerCase().includes(searchQuery.toLowerCase())
  );

  const currentPatientEncounters = (encounters || []).filter(e => e.patientId === selectedPatient?.id);
  const currentPatientLabs = (labOrders || []).filter(l => l.patientId === selectedPatient?.id);
  const currentPatientPrescriptions = (prescriptions || []).filter(r => r.patientId === selectedPatient?.id);
  const currentPatientDocs = (documents || []).filter(d => d.patientId === selectedPatient?.id);
  const currentPatientImaging = (imagingStudies || []).filter(i => i.patientId === selectedPatient?.id);

  return (
    <div className="space-y-8 animate-in fade-in duration-200">
      {/* Top Banner */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold text-slate-900 dark:text-white tracking-tight">
            Master Patient Index (MPI) & Longitudinal Charts
          </h1>
          <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">
            Enterprise deterministic record matching, cross-hospital MRN mapping, and 360° clinical profile.
          </p>
        </div>

        <div className="flex items-center gap-2">
          <Badge variant="info">Federated MPI Active</Badge>
        </div>
      </div>

      {/* Main 2-Column Layout */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">
        {/* Left Patient Roster List (4 cols) */}
        <div className="lg:col-span-4 p-5 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs space-y-4">
          <div className="relative">
            <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-3" />
            <input
              type="text"
              value={searchQuery}
              onChange={e => setSearchQuery(e.target.value)}
              placeholder="Search name, MRN, MPI ID..."
              className="w-full pl-10 pr-4 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-slate-900 dark:text-white text-xs focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          </div>

          <div className="space-y-2 max-h-[700px] overflow-y-auto pr-1">
            {isLoading ? (
              <div className="py-8 text-center text-xs text-slate-400">Loading MPI index...</div>
            ) : (
              filteredPatients.map(patient => {
                const isSelected = selectedPatient?.id === patient.id;
                return (
                  <div
                    key={patient.id}
                    onClick={() => {
                      setSelectedPatient(patient);
                      setSearchParams({ id: patient.id });
                    }}
                    className={`p-4 rounded-2xl border transition-all cursor-pointer ${
                      isSelected
                        ? 'bg-blue-50/70 dark:bg-blue-950/40 border-blue-400 dark:border-blue-700 shadow-xs'
                        : 'bg-slate-50/50 dark:bg-slate-800/40 border-slate-200/70 dark:border-slate-800 hover:border-slate-300 dark:hover:border-slate-700'
                    }`}
                  >
                    <div className="flex items-start justify-between">
                      <div>
                        <h4 className="text-sm font-bold text-slate-900 dark:text-white leading-tight">
                          {patient.name}
                        </h4>
                        <span className="text-[10px] font-mono font-semibold text-slate-500 dark:text-slate-400">
                          {patient.mrn}
                        </span>
                      </div>
                      <span className="text-xs font-semibold text-slate-500">{patient.gender}, {patient.age}y</span>
                    </div>

                    {patient.isMergeCandidate && (
                      <div className="mt-2.5 p-2 rounded-xl bg-amber-50 dark:bg-amber-950/60 border border-amber-200 dark:border-amber-800/60 flex items-center justify-between text-[10px]">
                        <span className="font-bold text-amber-800 dark:text-amber-300 flex items-center gap-1">
                          <GitMerge className="w-3.5 h-3.5" />
                          <span>MPI Merge Candidate ({patient.mergeCandidateDetails?.confidenceScore}%)</span>
                        </span>
                      </div>
                    )}
                  </div>
                );
              })
            )}
          </div>
        </div>

        {/* Right Tabbed Clinical Profile (8 cols) */}
        {selectedPatient ? (
          <div className="lg:col-span-8 space-y-6">
            {/* Header Identity Card */}
            <div className="p-6 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs space-y-4">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-slate-100 dark:border-slate-800 pb-4">
                <div className="flex items-center gap-4">
                  <div className="w-14 h-14 rounded-2xl bg-blue-600 text-white font-extrabold text-xl flex items-center justify-center shadow-md shadow-blue-500/20">
                    {selectedPatient.name.charAt(0)}
                  </div>
                  <div>
                    <div className="flex items-center gap-2">
                      <h2 className="text-xl font-bold text-slate-900 dark:text-white leading-tight">
                        {selectedPatient.name}
                      </h2>
                      <Badge variant="info" size="sm">
                        {selectedPatient.bloodType}
                      </Badge>
                    </div>
                    <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
                      DOB: {selectedPatient.dob} ({selectedPatient.age} yrs) • {selectedPatient.gender} • MPI: {selectedPatient.mpiId}
                    </p>
                  </div>
                </div>

                {selectedPatient.isMergeCandidate && (
                  <button
                    onClick={() => setIsMergeModalOpen(true)}
                    className="px-3.5 py-2 rounded-xl bg-amber-500 hover:bg-amber-600 text-white font-bold text-xs shadow-sm transition-all flex items-center gap-1.5 self-start sm:self-auto"
                  >
                    <GitMerge className="w-4 h-4" />
                    <span>Review MPI Merge Candidate</span>
                  </button>
                )}
              </div>

              {/* Cross-Hospital MRN Map Badges */}
              <div className="flex flex-wrap items-center gap-2 text-xs">
                <span className="font-bold text-slate-400 text-[10px] uppercase">Mapped Hospital Node MRNs:</span>
                {selectedPatient.hospitalIds.map((hMap, idx) => (
                  <span
                    key={idx}
                    className="px-2.5 py-1 rounded-xl bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300 font-medium flex items-center gap-1.5 border border-slate-200 dark:border-slate-700"
                  >
                    <Building2 className="w-3.5 h-3.5 text-blue-500" />
                    <span>{hMap.hospitalName}: <strong>{hMap.mrn}</strong></span>
                  </span>
                ))}
              </div>
            </div>

            {/* Profile Tabs Navigation */}
            <div className="bg-white dark:bg-slate-900 rounded-2xl border border-slate-200 dark:border-slate-800 p-1.5 flex items-center gap-1 overflow-x-auto">
              {[
                'Overview',
                'Timeline',
                'Encounters',
                'Diagnoses',
                'Allergies',
                'Immunizations',
                'Vitals',
                'Laboratory',
                'Prescriptions',
                'Medical Documents',
                'Imaging',
                'Appointments'
              ].map(tab => (
                <button
                  key={tab}
                  onClick={() => setActiveTab(tab as any)}
                  className={`px-3.5 py-2 rounded-xl text-xs font-semibold whitespace-nowrap transition-all ${
                    activeTab === tab
                      ? 'bg-blue-600 text-white shadow-xs'
                      : 'text-slate-600 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800'
                  }`}
                >
                  {tab}
                </button>
              ))}
            </div>

            {/* Tab 1: Overview */}
            {activeTab === 'Overview' && (
              <div className="space-y-6">
                {/* Summary Card */}
                <div className="p-6 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 space-y-3">
                  <h3 className="text-sm font-bold text-slate-900 dark:text-white uppercase tracking-wider text-[11px] text-slate-400">
                    Clinical Executive Summary
                  </h3>
                  <p className="text-xs text-slate-700 dark:text-slate-300 leading-relaxed">
                    {selectedPatient.summary}
                  </p>
                </div>

                {/* Vitals & Demographics grid */}
                <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                  {/* Vitals Summary */}
                  <div className="p-6 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 space-y-4">
                    <h4 className="text-xs font-bold text-slate-400 uppercase tracking-wider flex items-center gap-1.5">
                      <Heart className="w-4 h-4 text-rose-500" />
                      <span>Current Vitals</span>
                    </h4>
                    <div className="grid grid-cols-2 gap-3 text-xs">
                      <div className="p-3 rounded-2xl bg-slate-50 dark:bg-slate-800">
                        <span className="text-[10px] text-slate-400 font-bold">Blood Pressure</span>
                        <p className="font-bold text-slate-900 dark:text-white mt-0.5">{bpDisplay}</p>
                      </div>
                      <div className="p-3 rounded-2xl bg-slate-50 dark:bg-slate-800">
                        <span className="text-[10px] text-slate-400 font-bold">Heart Rate</span>
                        <p className="font-bold text-slate-900 dark:text-white mt-0.5">{hrDisplay}</p>
                      </div>
                      <div className="p-3 rounded-2xl bg-slate-50 dark:bg-slate-800">
                        <span className="text-[10px] text-slate-400 font-bold">SpO2 Oxygen</span>
                        <p className="font-bold text-slate-900 dark:text-white mt-0.5">{spo2Display}</p>
                      </div>
                      <div className="p-3 rounded-2xl bg-slate-50 dark:bg-slate-800">
                        <span className="text-[10px] text-slate-400 font-bold">BMI</span>
                        <p className="font-bold text-slate-900 dark:text-white mt-0.5">{bmiDisplay}</p>
                      </div>
                    </div>
                  </div>

                  {/* Demographics & Insurance */}
                  <div className="p-6 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 space-y-4">
                    <h4 className="text-xs font-bold text-slate-400 uppercase tracking-wider flex items-center gap-1.5">
                      <Info className="w-4 h-4 text-blue-500" />
                      <span>Coverage & Contact</span>
                    </h4>
                    <div className="space-y-2 text-xs">
                      <div>
                        <span className="text-slate-400">Insurance Provider:</span>
                        <p className="font-bold text-slate-900 dark:text-white">{selectedPatient.insuranceProvider}</p>
                      </div>
                      <div>
                        <span className="text-slate-400">Policy Number:</span>
                        <p className="font-mono font-bold text-slate-700 dark:text-slate-300">{selectedPatient.policyNumber}</p>
                      </div>
                      <div>
                        <span className="text-slate-400">Emergency Contact:</span>
                        <p className="font-bold text-slate-900 dark:text-white">
                          {selectedPatient.emergencyContact.name} ({selectedPatient.emergencyContact.relationship}) - {selectedPatient.emergencyContact.phone}
                        </p>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            )}

            {/* Tab 2: Timeline */}
            {activeTab === 'Timeline' && (
              <div className="p-6 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 space-y-6">
                <h3 className="text-sm font-bold text-slate-900 dark:text-white">Longitudinal Clinical Timeline</h3>
                {(!timelineEvents || timelineEvents.length === 0) ? (
                  <div className="p-8 text-center text-xs text-slate-400 bg-slate-50 dark:bg-slate-800/50 rounded-2xl">
                    No timeline events recorded for this patient yet.
                  </div>
                ) : (
                  <div className="space-y-6 relative before:absolute before:left-3.5 before:top-2 before:bottom-2 before:w-0.5 before:bg-blue-200 dark:before:bg-blue-900">
                    {timelineEvents.map((ev: any, idx: number) => (
                      <div key={ev.event_id || idx} className="relative pl-10">
                        <span className="absolute left-2 top-1 w-3.5 h-3.5 rounded-full bg-blue-600 ring-4 ring-white dark:ring-slate-900" />
                        <div className="flex items-center gap-2">
                          <h4 className="text-xs font-bold text-slate-900 dark:text-white">{ev.title}</h4>
                          <span className="text-[10px] uppercase font-mono px-1.5 py-0.5 rounded bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-400">
                            {ev.event_type}
                          </span>
                        </div>
                        <p className="text-[11px] text-slate-400">
                          {new Date(ev.timestamp).toLocaleDateString()} {new Date(ev.timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })} • {ev.source_module}
                        </p>
                        {ev.description && (
                          <p className="text-xs text-slate-600 dark:text-slate-300 mt-1">
                            {ev.description}
                          </p>
                        )}
                      </div>
                    ))}
                  </div>
                )}
              </div>
            )}

            {/* Tab 3: Encounters (SOAP Notes) */}
            {activeTab === 'Encounters' && (
              <div className="space-y-4">
                {currentPatientEncounters.length === 0 ? (
                  <div className="p-8 text-center text-xs text-slate-400 bg-white dark:bg-slate-900 rounded-3xl border border-slate-200 dark:border-slate-800">
                    No recorded encounters for this patient.
                  </div>
                ) : (
                  currentPatientEncounters.map(enc => (
                    <div key={enc.id} className="p-6 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 space-y-4">
                      <div className="flex items-center justify-between border-b border-slate-100 dark:border-slate-800 pb-3">
                        <div>
                          <h4 className="text-sm font-bold text-slate-900 dark:text-white">{enc.type} Encounter - {enc.diagnosis}</h4>
                          <p className="text-xs text-slate-500">{enc.doctorName} • {enc.hospitalName} • {enc.date}</p>
                        </div>
                        <Badge variant="success">{enc.status}</Badge>
                      </div>

                      {enc.soapNote && (
                        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
                          <div className="p-3.5 rounded-2xl bg-slate-50 dark:bg-slate-800">
                            <span className="font-bold text-blue-600 dark:text-blue-400 uppercase text-[10px]">Subjective</span>
                            <p className="mt-1 text-slate-700 dark:text-slate-300">{enc.soapNote.subjective}</p>
                          </div>
                          <div className="p-3.5 rounded-2xl bg-slate-50 dark:bg-slate-800">
                            <span className="font-bold text-blue-600 dark:text-blue-400 uppercase text-[10px]">Objective</span>
                            <p className="mt-1 text-slate-700 dark:text-slate-300">{enc.soapNote.objective}</p>
                          </div>
                          <div className="p-3.5 rounded-2xl bg-slate-50 dark:bg-slate-800">
                            <span className="font-bold text-blue-600 dark:text-blue-400 uppercase text-[10px]">Assessment</span>
                            <p className="mt-1 text-slate-700 dark:text-slate-300">{enc.soapNote.assessment}</p>
                          </div>
                          <div className="p-3.5 rounded-2xl bg-slate-50 dark:bg-slate-800">
                            <span className="font-bold text-blue-600 dark:text-blue-400 uppercase text-[10px]">Plan</span>
                            <p className="mt-1 text-slate-700 dark:text-slate-300 whitespace-pre-line">{enc.soapNote.plan}</p>
                          </div>
                        </div>
                      )}
                    </div>
                  ))
                )}
              </div>
            )}

            {/* Tab 4: Diagnoses */}
            {activeTab === 'Diagnoses' && (
              <div className="p-6 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 space-y-4">
                <h3 className="text-sm font-bold text-slate-900 dark:text-white">Active Condition & Diagnosis Roster</h3>
                {(!diagnosesList || diagnosesList.length === 0) ? (
                  <div className="p-8 text-center text-xs text-slate-400 bg-slate-50 dark:bg-slate-800/50 rounded-2xl">
                    No active diagnoses recorded for this patient.
                  </div>
                ) : (
                  <div className="space-y-3">
                    {diagnosesList.map(cnd => (
                      <div key={cnd.id} className="p-4 rounded-2xl bg-slate-50 dark:bg-slate-800 flex items-center justify-between">
                        <div>
                          <div className="flex items-center gap-2">
                            <span className="text-xs font-mono font-bold px-2 py-0.5 rounded bg-blue-100 dark:bg-blue-950 text-blue-700 dark:text-blue-300">
                              {cnd.icd10Code}
                            </span>
                            <h4 className="text-xs font-bold text-slate-900 dark:text-white">{cnd.description}</h4>
                          </div>
                          <p className="text-[11px] text-slate-500 mt-1">Diagnosed on {cnd.diagnosedDate} by {cnd.diagnosedBy}</p>
                        </div>
                        <Badge variant="success" size="sm">{cnd.status}</Badge>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            )}

            {/* Tab 5: Allergies */}
            {activeTab === 'Allergies' && (
              <div className="p-6 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 space-y-4">
                <h3 className="text-sm font-bold text-slate-900 dark:text-white">Known Drug & Environmental Allergies</h3>
                {(!allergiesList || allergiesList.length === 0) ? (
                  <div className="p-8 text-center text-xs text-slate-400 bg-slate-50 dark:bg-slate-800/50 rounded-2xl">
                    No allergies documented for this patient.
                  </div>
                ) : (
                  <div className="space-y-3">
                    {allergiesList.map(alg => (
                      <div key={alg.id} className="p-4 rounded-2xl bg-rose-50/50 dark:bg-rose-950/30 border border-rose-200 dark:border-rose-800/60 flex items-center justify-between">
                        <div>
                          <h4 className="text-xs font-bold text-rose-900 dark:text-rose-200">{alg.allergen}</h4>
                          <p className="text-[11px] text-rose-700 dark:text-rose-300 mt-0.5">Reaction: {alg.reaction}</p>
                        </div>
                        <Badge variant="danger">{alg.severity}</Badge>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            )}

            {/* Tab 6: Immunizations */}
            {activeTab === 'Immunizations' && (
              <div className="p-6 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 space-y-4">
                <h3 className="text-sm font-bold text-slate-900 dark:text-white">Immunization Records</h3>
                {(!immunizationsList || immunizationsList.length === 0) ? (
                  <div className="p-8 text-center text-xs text-slate-400 bg-slate-50 dark:bg-slate-800/50 rounded-2xl">
                    No immunization records recorded for this patient.
                  </div>
                ) : (
                  <div className="space-y-3">
                    {immunizationsList.map(imm => (
                      <div key={imm.id} className="p-4 rounded-2xl bg-slate-50 dark:bg-slate-800 flex items-center justify-between">
                        <div>
                          <h4 className="text-xs font-bold text-slate-900 dark:text-white">{imm.vaccineName}</h4>
                          <p className="text-[11px] text-slate-500 mt-0.5">Administered {imm.dateAdministered} by {imm.administeredBy}</p>
                        </div>
                        <Badge variant="success" size="sm">{imm.status}</Badge>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            )}

            {/* Tab 7: Vitals */}
            {activeTab === 'Vitals' && (
              <div className="p-6 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 space-y-4">
                <h3 className="text-sm font-bold text-slate-900 dark:text-white">Detailed Vital Telemetry</h3>
                <div className="grid grid-cols-2 md:grid-cols-3 gap-4 text-xs">
                  <div className="p-4 rounded-2xl bg-slate-50 dark:bg-slate-800">
                    <span className="text-slate-400 font-bold">Blood Pressure</span>
                    <p className="text-base font-extrabold text-blue-600 mt-1">{bpDisplay}</p>
                  </div>
                  <div className="p-4 rounded-2xl bg-slate-50 dark:bg-slate-800">
                    <span className="text-slate-400 font-bold">Heart Rate</span>
                    <p className="text-base font-extrabold text-indigo-600 mt-1">{hrDisplay}</p>
                  </div>
                  <div className="p-4 rounded-2xl bg-slate-50 dark:bg-slate-800">
                    <span className="text-slate-400 font-bold">Temperature</span>
                    <p className="text-base font-extrabold text-emerald-600 mt-1">{tempDisplay}</p>
                  </div>
                  <div className="p-4 rounded-2xl bg-slate-50 dark:bg-slate-800">
                    <span className="text-slate-400 font-bold">SpO2 Oxygen</span>
                    <p className="text-base font-extrabold text-sky-600 mt-1">{spo2Display}</p>
                  </div>
                  <div className="p-4 rounded-2xl bg-slate-50 dark:bg-slate-800">
                    <span className="text-slate-400 font-bold">Body Mass Index</span>
                    <p className="text-base font-extrabold text-purple-600 mt-1">{bmiDisplay}</p>
                  </div>
                  <div className="p-4 rounded-2xl bg-slate-50 dark:bg-slate-800">
                    <span className="text-slate-400 font-bold">Respiratory Rate</span>
                    <p className="text-base font-extrabold text-amber-600 mt-1">{rrDisplay}</p>
                  </div>
                </div>
              </div>
            )}

            {/* Tab 8: Laboratory */}
            {activeTab === 'Laboratory' && (
              <div className="p-6 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 space-y-4">
                <h3 className="text-sm font-bold text-slate-900 dark:text-white">Laboratory Diagnostic Orders</h3>
                <div className="space-y-3">
                  {currentPatientLabs.map(lab => (
                    <div key={lab.id} className="p-4 rounded-2xl bg-slate-50 dark:bg-slate-800 flex items-center justify-between">
                      <div>
                        <h4 className="text-xs font-bold text-slate-900 dark:text-white">{lab.testName}</h4>
                        <p className="text-[11px] text-slate-500 mt-0.5">{lab.category} • Value: {lab.resultValue} {lab.unit}</p>
                      </div>
                      <Badge variant={lab.isCritical ? 'danger' : 'success'} size="sm">
                        {lab.status}
                      </Badge>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Tab 9: Prescriptions */}
            {activeTab === 'Prescriptions' && (
              <div className="p-6 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 space-y-4">
                <h3 className="text-sm font-bold text-slate-900 dark:text-white">Active Prescriptions</h3>
                <div className="space-y-3">
                  {currentPatientPrescriptions.map(rx => (
                    <div key={rx.id} className="p-4 rounded-2xl bg-slate-50 dark:bg-slate-800 flex items-center justify-between">
                      <div>
                        <h4 className="text-xs font-bold text-slate-900 dark:text-white">{rx.medication} ({rx.dosage})</h4>
                        <p className="text-[11px] text-slate-500 mt-0.5">{rx.frequency} • Refills: {rx.refills}</p>
                      </div>
                      <Badge variant="info" size="sm">{rx.status}</Badge>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Tab 10: Medical Documents */}
            {activeTab === 'Medical Documents' && (
              <div className="p-6 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 space-y-4">
                <h3 className="text-sm font-bold text-slate-900 dark:text-white">Attached Medical Documents</h3>
                <div className="space-y-3">
                  {currentPatientDocs.map(doc => (
                    <div key={doc.id} className="p-4 rounded-2xl bg-slate-50 dark:bg-slate-800 flex items-center justify-between">
                      <div>
                        <h4 className="text-xs font-bold text-slate-900 dark:text-white">{doc.title}</h4>
                        <p className="text-[11px] text-slate-500 mt-0.5">{doc.category} • {doc.fileSize}</p>
                      </div>
                      <Badge variant="purple" size="sm">{doc.ocrStatus}</Badge>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Tab 11: Imaging */}
            {activeTab === 'Imaging' && (
              <div className="p-6 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 space-y-4">
                <h3 className="text-sm font-bold text-slate-900 dark:text-white">Radiology & DICOM Studies</h3>
                <div className="space-y-3">
                  {currentPatientImaging.map(img => (
                    <div key={img.id} className="p-4 rounded-2xl bg-slate-50 dark:bg-slate-800 flex items-center justify-between">
                      <div>
                        <h4 className="text-xs font-bold text-slate-900 dark:text-white">{img.modality} - {img.bodyPart}</h4>
                        <p className="text-[11px] text-slate-500 mt-0.5">Acc #: {img.accessionNumber} • {img.totalImages} images</p>
                      </div>
                      <Badge variant="success" size="sm">{img.status}</Badge>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Tab 12: Appointments */}
            {activeTab === 'Appointments' && (
              <div className="p-6 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 space-y-4">
                <h3 className="text-sm font-bold text-slate-900 dark:text-white">Scheduled Visit History</h3>
                <div className="p-4 rounded-2xl bg-slate-50 dark:bg-slate-800 flex items-center justify-between text-xs">
                  <div>
                    <h4 className="font-bold text-slate-900 dark:text-white">Cardiology Follow-Up Visit</h4>
                    <p className="text-slate-500 mt-0.5">2026-08-15 at 10:00 AM • Saint Jude Central</p>
                  </div>
                  <Badge variant="info" size="sm">Scheduled</Badge>
                </div>
              </div>
            )}
          </div>
        ) : null}
      </div>
    </div>
  );
};
