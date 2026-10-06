import React, { useState } from 'react';
import { FileText, Plus, Search, Filter, Stethoscope, CheckCircle2, User, Activity } from 'lucide-react';
import { useEncounters, usePatients } from '../services/api';
import { Badge } from '../components/common/Badge';
import { Modal } from '../components/common/Modal';

export const MedicalRecords: React.FC = () => {
  const { data: encounters } = useEncounters();
  const { data: patients } = usePatients();

  const [selectedEncounterId, setSelectedEncounterId] = useState<string | null>('enc-1');
  const [isNewSoapModalOpen, setIsNewSoapModalOpen] = useState(false);

  const activeEncounter = (encounters || []).find(e => e.id === selectedEncounterId) || (encounters ? encounters[0] : null);

  return (
    <div className="space-y-8 animate-in fade-in duration-200">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold text-slate-900 dark:text-white tracking-tight">
            SOAP Notes & Clinical Documentation
          </h1>
          <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">
            Structured EHR encounter logs, Subjective, Objective, Assessment, and Plan (SOAP) clinical notes.
          </p>
        </div>

        <button
          onClick={() => setIsNewSoapModalOpen(true)}
          className="px-4 py-2.5 rounded-xl bg-blue-600 hover:bg-blue-700 text-white font-bold text-xs shadow-md shadow-blue-500/20 transition-all flex items-center gap-2 self-start sm:self-auto"
        >
          <Plus className="w-4 h-4" />
          <span>New SOAP Note</span>
        </button>
      </div>

      {/* Main 2 Column Interface */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">
        {/* Left Encounters Roster (4 cols) */}
        <div className="lg:col-span-4 p-5 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 space-y-3">
          <h3 className="text-xs font-bold text-slate-400 uppercase tracking-wider">Clinical Encounters</h3>
          <div className="space-y-2">
            {(encounters || []).map(enc => {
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
                    <span className="text-[10px] text-slate-400">{enc.type}</span>
                  </div>
                  <p className="text-[11px] font-semibold text-blue-600 dark:text-blue-400 mt-0.5">{enc.diagnosis}</p>
                  <p className="text-[10px] text-slate-500 mt-1">{enc.doctorName} • {enc.date}</p>
                </div>
              );
            })}
          </div>
        </div>

        {/* Right SOAP Editor & History View (8 cols) */}
        {activeEncounter && (
          <div className="lg:col-span-8 space-y-6">
            <div className="p-6 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 space-y-6 shadow-xs">
              <div className="flex items-center justify-between border-b border-slate-100 dark:border-slate-800 pb-4">
                <div>
                  <h3 className="text-lg font-bold text-slate-900 dark:text-white">{activeEncounter.diagnosis}</h3>
                  <p className="text-xs text-slate-500">{activeEncounter.patientName} • {activeEncounter.doctorName} • {activeEncounter.hospitalName}</p>
                </div>
                <Badge variant="success">Signed & Verified</Badge>
              </div>

              {/* SOAP Grid */}
              <div className="space-y-4 text-xs">
                <div className="p-4 rounded-2xl bg-slate-50 dark:bg-slate-800/80 border border-slate-200/80 dark:border-slate-700/80">
                  <span className="font-extrabold text-blue-600 dark:text-blue-400 uppercase text-[10px] tracking-wider block mb-1">
                    Subjective (S)
                  </span>
                  <p className="text-slate-800 dark:text-slate-200 leading-relaxed font-medium">
                    {activeEncounter.soapNote?.subjective}
                  </p>
                </div>

                <div className="p-4 rounded-2xl bg-slate-50 dark:bg-slate-800/80 border border-slate-200/80 dark:border-slate-700/80">
                  <span className="font-extrabold text-blue-600 dark:text-blue-400 uppercase text-[10px] tracking-wider block mb-1">
                    Objective (O)
                  </span>
                  <p className="text-slate-800 dark:text-slate-200 leading-relaxed font-medium">
                    {activeEncounter.soapNote?.objective}
                  </p>
                </div>

                <div className="p-4 rounded-2xl bg-slate-50 dark:bg-slate-800/80 border border-slate-200/80 dark:border-slate-700/80">
                  <span className="font-extrabold text-blue-600 dark:text-blue-400 uppercase text-[10px] tracking-wider block mb-1">
                    Assessment (A)
                  </span>
                  <p className="text-slate-800 dark:text-slate-200 leading-relaxed font-medium">
                    {activeEncounter.soapNote?.assessment}
                  </p>
                </div>

                <div className="p-4 rounded-2xl bg-slate-50 dark:bg-slate-800/80 border border-slate-200/80 dark:border-slate-700/80">
                  <span className="font-extrabold text-blue-600 dark:text-blue-400 uppercase text-[10px] tracking-wider block mb-1">
                    Plan (P)
                  </span>
                  <p className="text-slate-800 dark:text-slate-200 leading-relaxed font-medium whitespace-pre-line">
                    {activeEncounter.soapNote?.plan}
                  </p>
                </div>
              </div>

              <div className="pt-4 border-t border-slate-100 dark:border-slate-800 flex items-center justify-between text-xs text-slate-500">
                <span>Signed by: <strong>{activeEncounter.soapNote?.signedBy}</strong></span>
                <span>Signed at: {activeEncounter.soapNote?.signedAt}</span>
              </div>
            </div>
          </div>
        )}
      </div>

      {/* New SOAP Modal */}
      {isNewSoapModalOpen && (
        <Modal
          isOpen={isNewSoapModalOpen}
          onClose={() => setIsNewSoapModalOpen(false)}
          title="Compose Clinical SOAP Note"
          subtitle="Record patient encounter clinical documentation."
        >
          <form
            onSubmit={e => {
              e.preventDefault();
              setIsNewSoapModalOpen(false);
            }}
            className="space-y-4 text-xs"
          >
            <div>
              <label className="block font-bold text-slate-700 dark:text-slate-300 mb-1">Patient</label>
              <select className="w-full p-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800">
                {patients?.map(p => (
                  <option key={p.id} value={p.id}>
                    {p.name} ({p.mrn})
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block font-bold text-slate-700 dark:text-slate-300 mb-1">Subjective</label>
              <textarea rows={2} className="w-full p-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800" placeholder="Patient symptoms & chief complaint..." />
            </div>
            <div>
              <label className="block font-bold text-slate-700 dark:text-slate-300 mb-1">Objective</label>
              <textarea rows={2} className="w-full p-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800" placeholder="Vitals, physical examination findings, lab values..." />
            </div>
            <div>
              <label className="block font-bold text-slate-700 dark:text-slate-300 mb-1">Assessment</label>
              <textarea rows={2} className="w-full p-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800" placeholder="Clinical diagnosis & differential assessment..." />
            </div>
            <div>
              <label className="block font-bold text-slate-700 dark:text-slate-300 mb-1">Plan</label>
              <textarea rows={2} className="w-full p-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800" placeholder="Treatment plan, medications, follow-up schedule..." />
            </div>
            <div className="pt-4 flex justify-end gap-2">
              <button type="button" onClick={() => setIsNewSoapModalOpen(false)} className="px-4 py-2 rounded-xl bg-slate-100 dark:bg-slate-800 text-slate-600 font-semibold">
                Cancel
              </button>
              <button type="submit" className="px-4 py-2 rounded-xl bg-blue-600 text-white font-bold">
                Sign & Save SOAP Note
              </button>
            </div>
          </form>
        </Modal>
      )}
    </div>
  );
};
