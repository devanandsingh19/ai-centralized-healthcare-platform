import React, { useState } from 'react';
import { Pill, Plus, Search, Filter, CheckCircle2, AlertCircle } from 'lucide-react';
import { usePrescriptions } from '../services/api';
import { Badge } from '../components/common/Badge';
import { Modal } from '../components/common/Modal';

export const Prescriptions: React.FC = () => {
  const { data: prescriptions } = usePrescriptions();
  const [isModalOpen, setIsModalOpen] = useState(false);

  return (
    <div className="space-y-8 animate-in fade-in duration-200">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold text-slate-900 dark:text-white tracking-tight">
            E-Prescribing & Pharmacy Orders
          </h1>
          <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">
            Active medications, dosing regimens, frequency, refills, and digital prescription dispatch.
          </p>
        </div>

        <button
          onClick={() => setIsModalOpen(true)}
          className="px-4 py-2.5 rounded-xl bg-blue-600 hover:bg-blue-700 text-white font-bold text-xs shadow-md shadow-blue-500/20 transition-all flex items-center gap-2 self-start sm:self-auto"
        >
          <Plus className="w-4 h-4" />
          <span>New E-Prescription</span>
        </button>
      </div>

      <div className="p-6 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 space-y-4 shadow-xs">
        <h3 className="text-base font-bold text-slate-900 dark:text-white">Active Medication Roster</h3>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-slate-200 dark:border-slate-800 text-slate-400 font-bold uppercase">
                <th className="py-3 px-4">Rx #</th>
                <th className="py-3 px-4">Patient</th>
                <th className="py-3 px-4">Medication</th>
                <th className="py-3 px-4">Dosage</th>
                <th className="py-3 px-4">Frequency</th>
                <th className="py-3 px-4">Refills</th>
                <th className="py-3 px-4">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {prescriptions?.map(rx => (
                <tr key={rx.id} className="hover:bg-slate-50/50 dark:hover:bg-slate-800/50">
                  <td className="py-3.5 px-4 font-mono font-bold text-slate-900 dark:text-white">{rx.prescriptionNumber}</td>
                  <td className="py-3.5 px-4 font-semibold text-slate-800 dark:text-slate-200">{rx.patientName}</td>
                  <td className="py-3.5 px-4 font-bold text-blue-600 dark:text-blue-400">{rx.medication}</td>
                  <td className="py-3.5 px-4 font-medium">{rx.dosage}</td>
                  <td className="py-3.5 px-4 text-slate-600 dark:text-slate-400">{rx.frequency}</td>
                  <td className="py-3.5 px-4 font-bold">{rx.refills} Remaining</td>
                  <td className="py-3.5 px-4">
                    <Badge variant="info">{rx.status}</Badge>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {isModalOpen && (
        <Modal isOpen={isModalOpen} onClose={() => setIsModalOpen(false)} title="Issue New E-Prescription" subtitle="Send electronically to patient pharmacy node.">
          <form onSubmit={e => { e.preventDefault(); setIsModalOpen(false); }} className="space-y-4 text-xs">
            <div>
              <label className="block font-bold text-slate-700 dark:text-slate-300 mb-1">Medication Name</label>
              <input type="text" placeholder="e.g. Metformin ER" className="w-full p-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800" />
            </div>
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block font-bold text-slate-700 dark:text-slate-300 mb-1">Dosage</label>
                <input type="text" placeholder="1000 mg" className="w-full p-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800" />
              </div>
              <div>
                <label className="block font-bold text-slate-700 dark:text-slate-300 mb-1">Frequency</label>
                <input type="text" placeholder="BID with meals" className="w-full p-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800" />
              </div>
            </div>
            <div className="pt-4 flex justify-end gap-2">
              <button type="button" onClick={() => setIsModalOpen(false)} className="px-4 py-2 rounded-xl bg-slate-100 dark:bg-slate-800 text-slate-600 font-semibold">Cancel</button>
              <button type="submit" className="px-4 py-2 rounded-xl bg-blue-600 text-white font-bold">Transmit Prescription</button>
            </div>
          </form>
        </Modal>
      )}
    </div>
  );
};
