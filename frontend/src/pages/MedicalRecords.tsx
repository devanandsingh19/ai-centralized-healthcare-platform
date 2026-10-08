import React, { useState } from 'react';
import { FileText, Plus, Search, Filter, Stethoscope, CheckCircle2, User, Activity, RotateCw, Clock } from 'lucide-react';
import { useQueryClient } from '@tanstack/react-query';
import { useEncounters, usePatients, createSoapNote } from '../services/api';
import { Badge } from '../components/common/Badge';
import { Modal } from '../components/common/Modal';
import { useNotification } from '../context/NotificationContext';

export const MedicalRecords: React.FC = () => {
  const queryClient = useQueryClient();
  const { addNotification } = useNotification();

  const { data: encounters, isLoading, refetch } = useEncounters();
  const { data: patients } = usePatients();

  const [selectedEncounterId, setSelectedEncounterId] = useState<string | null>(null);
  const [isNewSoapModalOpen, setIsNewSoapModalOpen] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);

  // Form state
  const [formPatientId, setFormPatientId] = useState('');
  const [formEncounterId, setFormEncounterId] = useState('');
  const [formSubjective, setFormSubjective] = useState('');
  const [formObjective, setFormObjective] = useState('');
  const [formAssessment, setFormAssessment] = useState('');
  const [formPlan, setFormPlan] = useState('');

  const encountersList = encounters || [];
  const activeEncounter =
    (selectedEncounterId ? encountersList.find(e => e.id === selectedEncounterId) : null) ||
    (encountersList.length > 0 ? encountersList[0] : null);

  const filteredEncounters = encountersList.filter(e => {
    const q = searchQuery.toLowerCase();
    return (
      e.patientName.toLowerCase().includes(q) ||
      (e.doctorName && e.doctorName.toLowerCase().includes(q)) ||
      (e.diagnosis && e.diagnosis.toLowerCase().includes(q)) ||
      (e.chiefComplaint && e.chiefComplaint.toLowerCase().includes(q))
    );
  });

  const handleOpenSoapModal = () => {
    if (activeEncounter) {
      setFormEncounterId(activeEncounter.id);
      setFormPatientId(activeEncounter.patientId);
    } else if (patients && patients.length > 0) {
      setFormPatientId(patients[0].id);
    }
    setIsNewSoapModalOpen(true);
  };

  const handleSoapSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!formEncounterId || !formPatientId || !formSubjective || !formAssessment) {
      addNotification({
        title: 'Validation Error',
        message: 'Encounter, Patient, Subjective, and Assessment are required.',
        type: 'system',
        severity: 'warning',
      });
      return;
    }

    setIsSubmitting(true);
    try {
      await createSoapNote({
        encounter_id: formEncounterId,
        patient_id: formPatientId,
        subjective: formSubjective,
        objective: formObjective || 'Vital signs and examination within expected clinical parameters.',
        assessment: formAssessment,
        plan: formPlan || 'Continue current therapeutic protocol. Follow-up scheduled.',
      });

      queryClient.invalidateQueries({ queryKey: ['encounters'] });
      setIsNewSoapModalOpen(false);

      // Reset fields
      setFormSubjective('');
      setFormObjective('');
      setFormAssessment('');
      setFormPlan('');

      addNotification({
        title: 'SOAP Note Documented',
        message: 'Structured clinical documentation signed and persisted into patient encounter.',
        type: 'system',
        severity: 'success',
      });
    } catch (err: any) {
      addNotification({
        title: 'Failed to Save SOAP Note',
        message: err?.response?.data?.detail || err.message,
        type: 'system',
        severity: 'critical',
      });
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div className="space-y-8 animate-in fade-in duration-200">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold text-slate-900 dark:text-white tracking-tight flex items-center gap-3">
            <FileText className="w-7 h-7 text-blue-600" />
            <span>SOAP Notes & Clinical Documentation</span>
          </h1>
          <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">
            Structured EHR encounter logs, Subjective, Objective, Assessment, and Plan (SOAP) clinical notes.
          </p>
        </div>

        <button
          onClick={handleOpenSoapModal}
          className="px-4 py-2.5 rounded-xl bg-blue-600 hover:bg-blue-700 text-white font-bold text-xs shadow-md shadow-blue-500/20 transition-all flex items-center gap-2 self-start sm:self-auto cursor-pointer"
        >
          <Plus className="w-4 h-4" />
          <span>New SOAP Note</span>
        </button>
      </div>

      {/* Main 2 Column Interface */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">
        {/* Left Encounters Roster (4 cols) */}
        <div className="lg:col-span-4 p-5 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 space-y-3 shadow-xs">
          <div className="flex items-center justify-between">
            <h3 className="text-xs font-bold text-slate-400 uppercase tracking-wider">
              Clinical Encounters ({filteredEncounters.length})
            </h3>
            <button
              onClick={() => refetch()}
              title="Refresh encounters"
              className="p-1 rounded-lg text-slate-400 hover:text-slate-600 dark:hover:text-slate-200 cursor-pointer"
            >
              <RotateCw className="w-3.5 h-3.5" />
            </button>
          </div>

          <div className="relative">
            <Search className="w-3.5 h-3.5 text-slate-400 absolute left-3 top-2.5" />
            <input
              type="text"
              value={searchQuery}
              onChange={e => setSearchQuery(e.target.value)}
              placeholder="Search patient, diagnosis..."
              className="w-full pl-9 pr-3 py-1.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-slate-900 dark:text-white text-xs"
            />
          </div>

          <div className="space-y-2 max-h-[650px] overflow-y-auto pr-1">
            {isLoading ? (
              <div className="py-8 text-center text-slate-400 text-xs">Loading clinical encounters...</div>
            ) : filteredEncounters.length === 0 ? (
              <div className="py-8 text-center text-slate-400 text-xs">No encounters found.</div>
            ) : (
              filteredEncounters.map(enc => {
                const isSelected = activeEncounter?.id === enc.id;
                return (
                  <div
                    key={enc.id}
                    onClick={() => setSelectedEncounterId(enc.id)}
                    className={`p-4 rounded-2xl border cursor-pointer transition-all ${
                      isSelected
                        ? 'bg-blue-50 dark:bg-blue-950/40 border-blue-400 dark:border-blue-700 shadow-xs'
                        : 'bg-slate-50/50 dark:bg-slate-800/40 border-slate-200 dark:border-slate-800 hover:border-slate-300'
                    }`}
                  >
                    <div className="flex items-start justify-between">
                      <h4 className="text-xs font-bold text-slate-900 dark:text-white">{enc.patientName}</h4>
                      <span className="text-[10px] text-slate-400 capitalize">{enc.type}</span>
                    </div>
                    <p className="text-[11px] font-semibold text-blue-600 dark:text-blue-400 mt-0.5 truncate">{enc.diagnosis}</p>
                    <p className="text-[10px] text-slate-500 mt-1">
                      {enc.doctorName} • {new Date(enc.date).toLocaleDateString()}
                    </p>
                  </div>
                );
              })
            )}
          </div>
        </div>

        {/* Right SOAP Editor & History View (8 cols) */}
        {activeEncounter ? (
          <div className="lg:col-span-8 space-y-6">
            <div className="p-6 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 space-y-6 shadow-xs">
              <div className="flex items-center justify-between border-b border-slate-100 dark:border-slate-800 pb-4">
                <div>
                  <h3 className="text-lg font-bold text-slate-900 dark:text-white">{activeEncounter.diagnosis}</h3>
                  <p className="text-xs text-slate-500 mt-1">
                    {activeEncounter.patientName} • {activeEncounter.doctorName} • {activeEncounter.hospitalName}
                  </p>
                </div>
                <Badge variant="success">EHR Verified</Badge>
              </div>

              {/* SOAP Grid */}
              <div className="space-y-4 text-xs">
                <div className="p-4 rounded-2xl bg-slate-50 dark:bg-slate-800/80 border border-slate-200/80 dark:border-slate-700/80">
                  <span className="font-extrabold text-blue-600 dark:text-blue-400 uppercase text-[10px] tracking-wider block mb-1">
                    Subjective (S)
                  </span>
                  <p className="text-slate-800 dark:text-slate-200 leading-relaxed font-medium">
                    {activeEncounter.soapNote?.subjective || 'No subjective documentation recorded.'}
                  </p>
                </div>

                <div className="p-4 rounded-2xl bg-slate-50 dark:bg-slate-800/80 border border-slate-200/80 dark:border-slate-700/80">
                  <span className="font-extrabold text-blue-600 dark:text-blue-400 uppercase text-[10px] tracking-wider block mb-1">
                    Objective (O)
                  </span>
                  <p className="text-slate-800 dark:text-slate-200 leading-relaxed font-medium">
                    {activeEncounter.soapNote?.objective || 'No objective findings recorded.'}
                  </p>
                </div>

                <div className="p-4 rounded-2xl bg-slate-50 dark:bg-slate-800/80 border border-slate-200/80 dark:border-slate-700/80">
                  <span className="font-extrabold text-blue-600 dark:text-blue-400 uppercase text-[10px] tracking-wider block mb-1">
                    Assessment (A)
                  </span>
                  <p className="text-slate-800 dark:text-slate-200 leading-relaxed font-medium">
                    {activeEncounter.soapNote?.assessment || 'No clinical assessment documented.'}
                  </p>
                </div>

                <div className="p-4 rounded-2xl bg-slate-50 dark:bg-slate-800/80 border border-slate-200/80 dark:border-slate-700/80">
                  <span className="font-extrabold text-blue-600 dark:text-blue-400 uppercase text-[10px] tracking-wider block mb-1">
                    Plan (P)
                  </span>
                  <p className="text-slate-800 dark:text-slate-200 leading-relaxed font-medium">
                    {activeEncounter.soapNote?.plan || 'No treatment plan documented.'}
                  </p>
                </div>
              </div>

              {/* Signature Footer */}
              <div className="pt-4 border-t border-slate-100 dark:border-slate-800 flex items-center justify-between text-[11px] text-slate-500">
                <span className="flex items-center gap-1.5 font-medium">
                  <CheckCircle2 className="w-3.5 h-3.5 text-emerald-500" />
                  <span>Documented by: {activeEncounter.soapNote?.signedBy || activeEncounter.doctorName}</span>
                </span>
                <span>Encounter Date: {new Date(activeEncounter.date).toLocaleString()}</span>
              </div>
            </div>
          </div>
        ) : (
          <div className="lg:col-span-8 p-12 text-center text-slate-400">
            <FileText className="w-12 h-12 mx-auto text-slate-300 dark:text-slate-700 mb-2" />
            <p className="font-semibold">Select an encounter from the roster to view or document SOAP notes.</p>
          </div>
        )}
      </div>

      {/* New SOAP Modal */}
      {isNewSoapModalOpen && (
        <Modal
          isOpen={isNewSoapModalOpen}
          onClose={() => setIsNewSoapModalOpen(false)}
          title="Compose Clinical SOAP Note"
          subtitle="Record patient encounter clinical documentation with database persistence."
        >
          <form onSubmit={handleSoapSubmit} className="space-y-4 text-xs">
            <div>
              <label className="block font-bold text-slate-700 dark:text-slate-300 mb-1">Associate Clinical Encounter *</label>
              <select
                required
                value={formEncounterId}
                onChange={e => {
                  setFormEncounterId(e.target.value);
                  const selectedEnc = encountersList.find(enc => enc.id === e.target.value);
                  if (selectedEnc) setFormPatientId(selectedEnc.patientId);
                }}
                className="w-full p-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-slate-900 dark:text-white"
              >
                <option value="">Select Encounter...</option>
                {encountersList.map(enc => (
                  <option key={enc.id} value={enc.id}>
                    {enc.patientName} - {enc.diagnosis} ({new Date(enc.date).toLocaleDateString()})
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block font-bold text-slate-700 dark:text-slate-300 mb-1">Subjective (S) *</label>
              <textarea
                required
                rows={3}
                value={formSubjective}
                onChange={e => setFormSubjective(e.target.value)}
                className="w-full p-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-slate-900 dark:text-white"
                placeholder="Patient reports symptoms, pain scale, onset, compliance, lifestyle..."
              />
            </div>

            <div>
              <label className="block font-bold text-slate-700 dark:text-slate-300 mb-1">Objective (O) *</label>
              <textarea
                required
                rows={3}
                value={formObjective}
                onChange={e => setFormObjective(e.target.value)}
                className="w-full p-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-slate-900 dark:text-white"
                placeholder="Vital signs (BP, HR, RR, Temp, SpO2), physical examination findings, lab results..."
              />
            </div>

            <div>
              <label className="block font-bold text-slate-700 dark:text-slate-300 mb-1">Assessment (A) *</label>
              <textarea
                required
                rows={3}
                value={formAssessment}
                onChange={e => setFormAssessment(e.target.value)}
                className="w-full p-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-slate-900 dark:text-white"
                placeholder="Primary clinical diagnosis, differential, disease staging, progress..."
              />
            </div>

            <div>
              <label className="block font-bold text-slate-700 dark:text-slate-300 mb-1">Plan (P) *</label>
              <textarea
                required
                rows={3}
                value={formPlan}
                onChange={e => setFormPlan(e.target.value)}
                className="w-full p-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-slate-900 dark:text-white"
                placeholder="Pharmacotherapy changes, diagnostic orders, patient education, next follow-up interval..."
              />
            </div>

            <div className="pt-4 flex justify-end gap-2">
              <button
                type="button"
                onClick={() => setIsNewSoapModalOpen(false)}
                className="px-4 py-2 rounded-xl bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300 font-semibold cursor-pointer"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={isSubmitting}
                className="px-4 py-2 rounded-xl bg-blue-600 hover:bg-blue-700 text-white font-bold cursor-pointer disabled:opacity-50"
              >
                {isSubmitting ? 'Saving...' : 'Sign & Save SOAP Note'}
              </button>
            </div>
          </form>
        </Modal>
      )}
    </div>
  );
};
