import React, { useState } from 'react';
import {
  Pill,
  Plus,
  Search,
  Filter,
  CheckCircle2,
  AlertCircle,
  RotateCw,
  Clock,
  User,
  Building2,
  FileText
} from 'lucide-react';
import { useQueryClient } from '@tanstack/react-query';
import { usePrescriptions, usePatients, useDoctors, useHospitals, createPrescription } from '../services/api';
import { Prescription } from '../types';
import { Badge } from '../components/common/Badge';
import { Modal } from '../components/common/Modal';
import { useNotification } from '../context/NotificationContext';

export const Prescriptions: React.FC = () => {
  const queryClient = useQueryClient();
  const { addNotification } = useNotification();

  const { data: prescriptions, isLoading, refetch } = usePrescriptions();
  const { data: patients } = usePatients();
  const { data: doctors } = useDoctors();
  const { data: hospitals } = useHospitals();

  const [isModalOpen, setIsModalOpen] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const [statusFilter, setStatusFilter] = useState('ALL');
  const [isSubmitting, setIsSubmitting] = useState(false);

  // Form state
  const [formPatientId, setFormPatientId] = useState('');
  const [formDoctorId, setFormDoctorId] = useState('');
  const [formHospitalId, setFormHospitalId] = useState('');
  const [formMedication, setFormMedication] = useState('');
  const [formDosage, setFormDosage] = useState('');
  const [formFrequency, setFormFrequency] = useState('Once daily');
  const [formDurationDays, setFormDurationDays] = useState(30);
  const [formRefills, setFormRefills] = useState(1);
  const [formInstructions, setFormInstructions] = useState('');

  const filteredPrescriptions = (prescriptions || []).filter(rx => {
    const q = searchQuery.toLowerCase();
    const matchesSearch =
      rx.prescriptionNumber.toLowerCase().includes(q) ||
      rx.patientName.toLowerCase().includes(q) ||
      rx.medication.toLowerCase().includes(q) ||
      (rx.doctorName && rx.doctorName.toLowerCase().includes(q));
    const matchesStatus = statusFilter === 'ALL' || rx.status === statusFilter;
    return matchesSearch && matchesStatus;
  });

  const handleCreatePrescriptionSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!formPatientId || !formHospitalId || !formMedication || !formDosage) {
      addNotification({
        title: 'Validation Error',
        message: 'Patient, Hospital, Medication, and Dosage are required.',
        type: 'system',
        severity: 'warning',
      });
      return;
    }

    setIsSubmitting(true);
    try {
      await createPrescription({
        patient_id: formPatientId,
        doctor_id: formDoctorId || undefined,
        hospital_id: formHospitalId,
        medication: formMedication,
        dosage: formDosage,
        frequency: formFrequency,
        duration_days: Number(formDurationDays),
        duration: `${formDurationDays} days`,
        refills: Number(formRefills),
        instructions: formInstructions || 'Take with water after meals as directed.',
      });

      queryClient.invalidateQueries({ queryKey: ['prescriptions'] });
      setIsModalOpen(false);

      // Reset form
      setFormPatientId('');
      setFormDoctorId('');
      setFormHospitalId('');
      setFormMedication('');
      setFormDosage('');
      setFormInstructions('');

      addNotification({
        title: 'E-Prescription Transmitted',
        message: `Prescription for ${formMedication} created and dispatched to EHR pharmacy network.`,
        type: 'system',
        severity: 'success',
      });
    } catch (err: any) {
      addNotification({
        title: 'Prescription Failed',
        message: err?.response?.data?.detail || err.message || 'Failed to transmit prescription.',
        type: 'system',
        severity: 'critical',
      });
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div className="space-y-8 animate-in fade-in duration-200">
      {/* Page Title */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold text-slate-900 dark:text-white tracking-tight flex items-center gap-3">
            <Pill className="w-7 h-7 text-blue-600" />
            <span>E-Prescribing & Pharmacy Orders</span>
          </h1>
          <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">
            Active medications, dosing regimens, frequency, refills, and digital prescription dispatch.
          </p>
        </div>

        <button
          onClick={() => {
            if (hospitals && hospitals.length > 0 && !formHospitalId) {
              setFormHospitalId(hospitals[0].id);
            }
            if (patients && patients.length > 0 && !formPatientId) {
              setFormPatientId(patients[0].id);
            }
            if (doctors && doctors.length > 0 && !formDoctorId) {
              setFormDoctorId(doctors[0].id);
            }
            setIsModalOpen(true);
          }}
          className="px-4 py-2.5 rounded-xl bg-blue-600 hover:bg-blue-700 text-white font-bold text-xs shadow-md shadow-blue-500/20 transition-all flex items-center gap-2 self-start sm:self-auto cursor-pointer"
        >
          <Plus className="w-4 h-4" />
          <span>New E-Prescription</span>
        </button>
      </div>

      {/* Filter and Search Bar */}
      <div className="p-4 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 flex flex-col md:flex-row items-center justify-between gap-4">
        <div className="relative w-full md:w-96">
          <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-3" />
          <input
            type="text"
            value={searchQuery}
            onChange={e => setSearchQuery(e.target.value)}
            placeholder="Search Rx #, patient, medication, or physician..."
            className="w-full pl-10 pr-4 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-slate-900 dark:text-white text-xs focus:outline-none focus:ring-2 focus:ring-blue-500"
          />
        </div>

        <div className="flex items-center gap-2 w-full md:w-auto overflow-x-auto pb-1 md:pb-0">
          <Filter className="w-4 h-4 text-slate-400 shrink-0 mr-1" />
          {['ALL', 'Active', 'Discontinued', 'Completed', 'Expired'].map(st => (
            <button
              key={st}
              onClick={() => setStatusFilter(st)}
              className={`px-3 py-1.5 rounded-xl text-xs font-semibold whitespace-nowrap transition-colors cursor-pointer ${
                statusFilter === st
                  ? 'bg-blue-600 text-white shadow-xs'
                  : 'bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300 hover:bg-slate-200 dark:hover:bg-slate-700'
              }`}
            >
              {st}
            </button>
          ))}
          <button
            onClick={() => refetch()}
            title="Refresh database"
            className="p-1.5 rounded-xl text-slate-400 hover:text-slate-600 dark:hover:text-slate-200 bg-slate-100 dark:bg-slate-800 cursor-pointer ml-1"
          >
            <RotateCw className="w-4 h-4" />
          </button>
        </div>
      </div>

      {/* Prescriptions Table */}
      <div className="p-6 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 space-y-4 shadow-xs">
        <div className="flex items-center justify-between">
          <h3 className="text-base font-bold text-slate-900 dark:text-white">
            Active Medication Roster ({filteredPrescriptions.length})
          </h3>
          {isLoading && (
            <span className="text-xs text-blue-600 flex items-center gap-2">
              <RotateCw className="w-3.5 h-3.5 animate-spin" /> Fetching database records...
            </span>
          )}
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-slate-200 dark:border-slate-800 text-slate-400 font-bold uppercase">
                <th className="py-3 px-4">Rx #</th>
                <th className="py-3 px-4">Patient</th>
                <th className="py-3 px-4">Medication</th>
                <th className="py-3 px-4">Dosage</th>
                <th className="py-3 px-4">Frequency</th>
                <th className="py-3 px-4">Prescribed By</th>
                <th className="py-3 px-4">Refills</th>
                <th className="py-3 px-4">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {filteredPrescriptions.length === 0 ? (
                <tr>
                  <td colSpan={8} className="py-12 text-center text-slate-400">
                    <Pill className="w-10 h-10 mx-auto text-slate-300 dark:text-slate-700 mb-2" />
                    <p className="font-semibold">No prescription orders found.</p>
                  </td>
                </tr>
              ) : (
                filteredPrescriptions.map(rx => (
                  <tr key={rx.id} className="hover:bg-slate-50/50 dark:hover:bg-slate-800/50 transition-colors">
                    <td className="py-3.5 px-4 font-mono font-bold text-slate-900 dark:text-white">{rx.prescriptionNumber}</td>
                    <td className="py-3.5 px-4 font-semibold text-slate-800 dark:text-slate-200">{rx.patientName}</td>
                    <td className="py-3.5 px-4 font-bold text-blue-600 dark:text-blue-400">{rx.medication}</td>
                    <td className="py-3.5 px-4 font-medium">{rx.dosage}</td>
                    <td className="py-3.5 px-4 text-slate-600 dark:text-slate-400">{rx.frequency}</td>
                    <td className="py-3.5 px-4 text-slate-600 dark:text-slate-400">{rx.doctorName}</td>
                    <td className="py-3.5 px-4 font-bold">{rx.refills} Remaining</td>
                    <td className="py-3.5 px-4">
                      <Badge variant={rx.status === 'Active' ? 'success' : 'neutral'}>{rx.status}</Badge>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* New Prescription Modal */}
      {isModalOpen && (
        <Modal
          isOpen={isModalOpen}
          onClose={() => setIsModalOpen(false)}
          title="Issue New E-Prescription"
          subtitle="Send electronically to pharmacy node and save in patient record."
        >
          <form onSubmit={handleCreatePrescriptionSubmit} className="space-y-4 text-xs">
            {/* Patient */}
            <div>
              <label className="block font-bold text-slate-700 dark:text-slate-300 mb-1">Select Patient *</label>
              <select
                required
                value={formPatientId}
                onChange={e => setFormPatientId(e.target.value)}
                className="w-full p-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-slate-900 dark:text-white"
              >
                <option value="">Select a patient...</option>
                {patients?.map(p => (
                  <option key={p.id} value={p.id}>
                    {p.name} ({p.mrn})
                  </option>
                ))}
              </select>
            </div>

            {/* Hospital & Doctor */}
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block font-bold text-slate-700 dark:text-slate-300 mb-1">Facility *</label>
                <select
                  required
                  value={formHospitalId}
                  onChange={e => setFormHospitalId(e.target.value)}
                  className="w-full p-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-slate-900 dark:text-white"
                >
                  <option value="">Select hospital facility...</option>
                  {hospitals?.map(h => (
                    <option key={h.id} value={h.id}>{h.name}</option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block font-bold text-slate-700 dark:text-slate-300 mb-1">Prescribing Doctor</label>
                <select
                  value={formDoctorId}
                  onChange={e => setFormDoctorId(e.target.value)}
                  className="w-full p-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-slate-900 dark:text-white"
                >
                  <option value="">Select physician...</option>
                  {doctors?.map(d => (
                    <option key={d.id} value={d.id}>{d.name}</option>
                  ))}
                </select>
              </div>
            </div>

            {/* Medication Name */}
            <div>
              <label className="block font-bold text-slate-700 dark:text-slate-300 mb-1">Medication Name *</label>
              <input
                type="text"
                required
                value={formMedication}
                onChange={e => setFormMedication(e.target.value)}
                placeholder="e.g. Metformin Hydrochloride ER, Atorvastatin, Telmisartan"
                className="w-full p-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-slate-900 dark:text-white"
              />
            </div>

            {/* Dosage & Frequency */}
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block font-bold text-slate-700 dark:text-slate-300 mb-1">Dosage *</label>
                <input
                  type="text"
                  required
                  value={formDosage}
                  onChange={e => setFormDosage(e.target.value)}
                  placeholder="e.g. 500 mg, 1 tablet, 10 mL"
                  className="w-full p-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-slate-900 dark:text-white"
                />
              </div>

              <div>
                <label className="block font-bold text-slate-700 dark:text-slate-300 mb-1">Frequency</label>
                <input
                  type="text"
                  value={formFrequency}
                  onChange={e => setFormFrequency(e.target.value)}
                  placeholder="e.g. Once daily, BID with meals, QHS"
                  className="w-full p-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-slate-900 dark:text-white"
                />
              </div>
            </div>

            {/* Duration & Refills */}
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block font-bold text-slate-700 dark:text-slate-300 mb-1">Duration (Days)</label>
                <input
                  type="number"
                  min={1}
                  max={365}
                  value={formDurationDays}
                  onChange={e => setFormDurationDays(Number(e.target.value))}
                  className="w-full p-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-slate-900 dark:text-white"
                />
              </div>

              <div>
                <label className="block font-bold text-slate-700 dark:text-slate-300 mb-1">Authorized Refills</label>
                <input
                  type="number"
                  min={0}
                  max={12}
                  value={formRefills}
                  onChange={e => setFormRefills(Number(e.target.value))}
                  className="w-full p-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-slate-900 dark:text-white"
                />
              </div>
            </div>

            {/* Instructions */}
            <div>
              <label className="block font-bold text-slate-700 dark:text-slate-300 mb-1">Administration Instructions</label>
              <textarea
                rows={2}
                value={formInstructions}
                onChange={e => setFormInstructions(e.target.value)}
                placeholder="Take oral dose with full glass of water. Do not crush or chew extended-release formulation."
                className="w-full p-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-slate-900 dark:text-white"
              />
            </div>

            <div className="pt-4 flex justify-end gap-2">
              <button
                type="button"
                onClick={() => setIsModalOpen(false)}
                className="px-4 py-2 rounded-xl bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300 font-semibold cursor-pointer"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={isSubmitting}
                className="px-4 py-2 rounded-xl bg-blue-600 hover:bg-blue-700 text-white font-bold cursor-pointer disabled:opacity-50"
              >
                {isSubmitting ? 'Transmitting...' : 'Transmit Prescription'}
              </button>
            </div>
          </form>
        </Modal>
      )}
    </div>
  );
};
