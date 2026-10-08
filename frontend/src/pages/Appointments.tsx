import React, { useState } from 'react';
import {
  Calendar as CalendarIcon,
  Search,
  Filter,
  Plus,
  Clock,
  User,
  Building2,
  Stethoscope,
  CheckCircle2,
  XCircle,
  AlertCircle,
  RotateCw,
  FileText,
  ChevronRight,
  Eye,
  CalendarCheck
} from 'lucide-react';
import { useQueryClient } from '@tanstack/react-query';
import { useAppointments, usePatients, useDoctors, useHospitals, createAppointment, updateAppointment, deleteAppointment } from '../services/api';
import { AppointmentItem } from '../types';
import { Badge } from '../components/common/Badge';
import { Modal } from '../components/common/Modal';
import { useNotification } from '../context/NotificationContext';
import { useAuth } from '../context/AuthContext';

export const Appointments: React.FC = () => {
  const queryClient = useQueryClient();
  const { addNotification } = useNotification();
  const { user, isPatient, isDoctor } = useAuth();

  const [searchQuery, setSearchQuery] = useState('');
  const [selectedStatus, setSelectedStatus] = useState<string>('ALL');
  const [selectedAppointment, setSelectedAppointment] = useState<AppointmentItem | null>(null);
  const [isBookModalOpen, setIsBookModalOpen] = useState(false);
  const [isRescheduleModalOpen, setIsRescheduleModalOpen] = useState(false);
  const [rescheduleDate, setRescheduleDate] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);

  // Form state for booking
  const [formPatientId, setFormPatientId] = useState('');
  const [formDoctorId, setFormDoctorId] = useState('');
  const [formHospitalId, setFormHospitalId] = useState('');
  const [formType, setFormType] = useState('consultation');
  const [formStartDate, setFormStartDate] = useState('');
  const [formReason, setFormReason] = useState('');
  const [formNotes, setFormNotes] = useState('');

  const { data: appointmentsData, isLoading, refetch } = useAppointments({ status: selectedStatus });
  const { data: patients } = usePatients();
  const { data: doctors } = useDoctors();
  const { data: hospitals } = useHospitals();

  const appointments = appointmentsData?.items ?? [];

  const filteredAppointments = appointments.filter(apt => {
    const q = searchQuery.toLowerCase();
    const matchesSearch =
      apt.patientName.toLowerCase().includes(q) ||
      (apt.doctorName && apt.doctorName.toLowerCase().includes(q)) ||
      (apt.hospitalName && apt.hospitalName.toLowerCase().includes(q)) ||
      (apt.reason && apt.reason.toLowerCase().includes(q));
    return matchesSearch;
  });

  const handleBookSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    const effectivePatientId = isPatient && user?.patientId ? user.patientId : formPatientId;
    const effectiveHospitalId = formHospitalId || user?.hospitalId || '';
    if (!effectivePatientId || !effectiveHospitalId || !formStartDate) {
      addNotification({
        title: 'Validation Error',
        message: 'Patient, Hospital, and Scheduled Date/Time are required.',
        type: 'appointment',
        severity: 'warning',
      });
      return;
    }

    setIsSubmitting(true);
    try {
      const startIso = new Date(formStartDate).toISOString();
      const endIso = new Date(new Date(formStartDate).getTime() + 30 * 60000).toISOString();

      await createAppointment({
        patient_id: effectivePatientId,
        doctor_id: formDoctorId || undefined,
        hospital_id: effectiveHospitalId,
        appointment_type: formType,
        scheduled_start: startIso,
        scheduled_end: endIso,
        reason: formReason || 'Scheduled clinical consultation',
        notes: formNotes || undefined,
      });

      queryClient.invalidateQueries({ queryKey: ['appointments'] });
      setIsBookModalOpen(false);
      // Reset form
      setFormPatientId('');
      setFormDoctorId('');
      setFormHospitalId('');
      setFormReason('');
      setFormNotes('');
      setFormStartDate('');

      addNotification({
        title: 'Appointment Scheduled',
        message: 'New clinical appointment successfully booked and persisted in EHR.',
        type: 'appointment',
        severity: 'success',
      });
    } catch (err: any) {
      addNotification({
        title: 'Booking Failed',
        message: err?.response?.data?.detail || err.message || 'Failed to book appointment',
        type: 'appointment',
        severity: 'critical',
      });
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleStatusChange = async (apt: AppointmentItem, newStatus: string) => {
    try {
      await updateAppointment(apt.id, { status: newStatus });
      queryClient.invalidateQueries({ queryKey: ['appointments'] });
      if (selectedAppointment?.id === apt.id) {
        setSelectedAppointment({ ...selectedAppointment, status: newStatus as any });
      }
      addNotification({
        title: 'Status Updated',
        message: `Appointment status updated to ${newStatus}.`,
        type: 'appointment',
        severity: 'success',
      });
    } catch (err: any) {
      addNotification({
        title: 'Update Failed',
        message: err?.response?.data?.detail || err.message,
        type: 'appointment',
        severity: 'critical',
      });
    }
  };

  const handleRescheduleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedAppointment || !rescheduleDate) return;

    setIsSubmitting(true);
    try {
      const startIso = new Date(rescheduleDate).toISOString();
      const endIso = new Date(new Date(rescheduleDate).getTime() + 30 * 60000).toISOString();

      await updateAppointment(selectedAppointment.id, {
        scheduled_start: startIso,
        scheduled_end: endIso,
        status: 'rescheduled',
      });

      queryClient.invalidateQueries({ queryKey: ['appointments'] });
      setIsRescheduleModalOpen(false);
      setSelectedAppointment(null);

      addNotification({
        title: 'Appointment Rescheduled',
        message: 'Appointment was successfully rescheduled in the EHR calendar.',
        type: 'appointment',
        severity: 'success',
      });
    } catch (err: any) {
      addNotification({
        title: 'Reschedule Failed',
        message: err?.response?.data?.detail || err.message,
        type: 'appointment',
        severity: 'critical',
      });
    } finally {
      setIsSubmitting(false);
    }
  };

  const getStatusBadge = (status: string) => {
    switch (status.toLowerCase()) {
      case 'completed':
        return <Badge variant="success">Completed</Badge>;
      case 'scheduled':
        return <Badge variant="info">Scheduled</Badge>;
      case 'confirmed':
        return <Badge variant="purple">Confirmed</Badge>;
      case 'in_progress':
        return <Badge variant="warning">In Progress</Badge>;
      case 'rescheduled':
        return <Badge variant="purple">Rescheduled</Badge>;
      case 'cancelled':
        return <Badge variant="critical">Cancelled</Badge>;
      default:
        return <Badge variant="neutral">{status}</Badge>;
    }
  };

  return (
    <div className="space-y-8 animate-in fade-in duration-200">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold text-slate-900 dark:text-white tracking-tight flex items-center gap-3">
            <CalendarCheck className="w-7 h-7 text-blue-600" />
            <span>Appointment Scheduling & Consultation Roster</span>
          </h1>
          <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">
            Real-time multi-facility clinical appointment management, doctor consultation schedules, and visit statuses.
          </p>
        </div>

        <button
          onClick={() => {
            if (isPatient && user?.patientId) {
              setFormPatientId(user.patientId);
            } else if (patients && patients.length > 0 && !formPatientId) {
              setFormPatientId(patients[0].id);
            }
            if (user?.hospitalId) {
              setFormHospitalId(user.hospitalId);
            } else if (hospitals && hospitals.length > 0 && !formHospitalId) {
              setFormHospitalId(hospitals[0].id);
            }
            if (doctors && doctors.length > 0 && !formDoctorId) {
              setFormDoctorId(doctors[0].id);
            }
            setIsBookModalOpen(true);
          }}
          className="px-4 py-2.5 rounded-xl bg-blue-600 hover:bg-blue-700 text-white font-bold text-xs shadow-md shadow-blue-500/20 transition-all flex items-center gap-2 self-start sm:self-auto cursor-pointer"
        >
          <Plus className="w-4 h-4" />
          <span>Book Appointment</span>
        </button>
      </div>

      {/* Stats Summary Bar */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <div className="p-4 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs">
          <div className="flex items-center justify-between text-slate-500 dark:text-slate-400 text-xs font-semibold">
            <span>Total In Roster</span>
            <CalendarIcon className="w-4 h-4 text-blue-500" />
          </div>
          <p className="text-2xl font-black text-slate-900 dark:text-white mt-2">
            {appointmentsData?.total ?? appointments.length}
          </p>
          <span className="text-[10px] text-emerald-600 font-bold mt-1 inline-block">Database records loaded</span>
        </div>

        <div className="p-4 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs">
          <div className="flex items-center justify-between text-slate-500 dark:text-slate-400 text-xs font-semibold">
            <span>Scheduled</span>
            <Clock className="w-4 h-4 text-blue-500" />
          </div>
          <p className="text-2xl font-black text-blue-600 dark:text-blue-400 mt-2">
            {appointments.filter(a => a.status === 'scheduled').length}
          </p>
          <span className="text-[10px] text-slate-400 mt-1 inline-block">Upcoming consultations</span>
        </div>

        <div className="p-4 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs">
          <div className="flex items-center justify-between text-slate-500 dark:text-slate-400 text-xs font-semibold">
            <span>Completed</span>
            <CheckCircle2 className="w-4 h-4 text-emerald-500" />
          </div>
          <p className="text-2xl font-black text-emerald-600 dark:text-emerald-400 mt-2">
            {appointments.filter(a => a.status === 'completed').length}
          </p>
          <span className="text-[10px] text-slate-400 mt-1 inline-block">Concluded visits</span>
        </div>

        <div className="p-4 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs">
          <div className="flex items-center justify-between text-slate-500 dark:text-slate-400 text-xs font-semibold">
            <span>Cancelled / No-show</span>
            <XCircle className="w-4 h-4 text-rose-500" />
          </div>
          <p className="text-2xl font-black text-rose-600 dark:text-rose-400 mt-2">
            {appointments.filter(a => a.status === 'cancelled' || a.status === 'no_show').length}
          </p>
          <span className="text-[10px] text-slate-400 mt-1 inline-block">Voided appointments</span>
        </div>
      </div>

      {/* Filter and Search Bar */}
      <div className="p-4 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 flex flex-col md:flex-row items-center justify-between gap-4">
        <div className="relative w-full md:w-96">
          <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-3" />
          <input
            type="text"
            value={searchQuery}
            onChange={e => setSearchQuery(e.target.value)}
            placeholder="Search patient, doctor, hospital, or clinical reason..."
            className="w-full pl-10 pr-4 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-slate-900 dark:text-white text-xs focus:outline-none focus:ring-2 focus:ring-blue-500"
          />
        </div>

        <div className="flex items-center gap-2 w-full md:w-auto overflow-x-auto pb-1 md:pb-0">
          <Filter className="w-4 h-4 text-slate-400 shrink-0 mr-1" />
          {['ALL', 'scheduled', 'confirmed', 'completed', 'cancelled'].map(status => (
            <button
              key={status}
              onClick={() => setSelectedStatus(status)}
              className={`px-3 py-1.5 rounded-xl text-xs font-semibold capitalize whitespace-nowrap transition-colors cursor-pointer ${
                selectedStatus === status
                  ? 'bg-blue-600 text-white shadow-xs'
                  : 'bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300 hover:bg-slate-200 dark:hover:bg-slate-700'
              }`}
            >
              {status === 'ALL' ? 'All Statuses' : status}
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

      {/* Appointments Data Table */}
      <div className="p-6 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 space-y-4 shadow-xs">
        <div className="flex items-center justify-between">
          <h3 className="text-base font-bold text-slate-900 dark:text-white">
            Appointment Records ({filteredAppointments.length})
          </h3>
          {isLoading && (
            <span className="text-xs text-blue-600 flex items-center gap-2">
              <RotateCw className="w-3.5 h-3.5 animate-spin" /> Fetching real records...
            </span>
          )}
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-slate-200 dark:border-slate-800 text-slate-400 font-bold uppercase">
                <th className="py-3 px-4">Date & Time</th>
                <th className="py-3 px-4">Patient</th>
                <th className="py-3 px-4">Physician</th>
                <th className="py-3 px-4">Facility / Hospital</th>
                <th className="py-3 px-4">Type</th>
                <th className="py-3 px-4">Clinical Reason</th>
                <th className="py-3 px-4">Status</th>
                <th className="py-3 px-4 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {filteredAppointments.length === 0 ? (
                <tr>
                  <td colSpan={8} className="py-12 text-center text-slate-400">
                    <CalendarIcon className="w-10 h-10 mx-auto text-slate-300 dark:text-slate-700 mb-2" />
                    <p className="font-semibold">No appointments found matching current filter.</p>
                    <p className="text-[11px] text-slate-500 mt-1">Book a new appointment or switch filter to "All Statuses".</p>
                  </td>
                </tr>
              ) : (
                filteredAppointments.map(apt => {
                  const startDate = apt.scheduledStart ? new Date(apt.scheduledStart) : null;
                  const dateStr = startDate ? startDate.toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' }) : 'No date';
                  const timeStr = startDate ? startDate.toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit' }) : '';

                  return (
                    <tr key={apt.id} className="hover:bg-slate-50/50 dark:hover:bg-slate-800/50 transition-colors">
                      <td className="py-3.5 px-4">
                        <div className="font-bold text-slate-900 dark:text-white flex items-center gap-1.5">
                          <Clock className="w-3.5 h-3.5 text-blue-500" />
                          <span>{dateStr}</span>
                        </div>
                        <span className="text-[10px] text-slate-500 dark:text-slate-400 ml-5">{timeStr}</span>
                      </td>

                      <td className="py-3.5 px-4 font-semibold text-slate-800 dark:text-slate-200">
                        {apt.patientName}
                      </td>

                      <td className="py-3.5 px-4 text-slate-700 dark:text-slate-300">
                        <span className="font-medium">{apt.doctorName || 'Attending Physician'}</span>
                      </td>

                      <td className="py-3.5 px-4 text-slate-600 dark:text-slate-400">
                        <div className="font-medium truncate max-w-[180px]">{apt.hospitalName || 'Central Hospital'}</div>
                        {apt.departmentName && <span className="text-[10px] text-slate-400">{apt.departmentName}</span>}
                      </td>

                      <td className="py-3.5 px-4 capitalize">
                        <span className="px-2 py-0.5 rounded-md bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300 font-medium text-[11px]">
                          {apt.appointmentType.replace('_', ' ')}
                        </span>
                      </td>

                      <td className="py-3.5 px-4 text-slate-600 dark:text-slate-400 max-w-xs truncate" title={apt.reason}>
                        {apt.reason || 'Routine follow-up'}
                      </td>

                      <td className="py-3.5 px-4">
                        {getStatusBadge(apt.status)}
                      </td>

                      <td className="py-3.5 px-4 text-right">
                        <div className="flex items-center justify-end gap-1.5">
                          <button
                            onClick={() => setSelectedAppointment(apt)}
                            title="View Details"
                            className="p-1.5 rounded-lg bg-slate-100 dark:bg-slate-800 hover:bg-blue-50 dark:hover:bg-blue-900/30 text-slate-600 dark:text-slate-300 hover:text-blue-600 dark:hover:text-blue-400 cursor-pointer transition-colors"
                          >
                            <Eye className="w-3.5 h-3.5" />
                          </button>

                          {apt.status !== 'completed' && apt.status !== 'cancelled' && (
                            <>
                              <button
                                onClick={() => handleStatusChange(apt, 'completed')}
                                title="Mark as Completed"
                                className="p-1.5 rounded-lg bg-emerald-50 dark:bg-emerald-950/40 hover:bg-emerald-100 dark:hover:bg-emerald-900/40 text-emerald-600 dark:text-emerald-400 cursor-pointer transition-colors"
                              >
                                <CheckCircle2 className="w-3.5 h-3.5" />
                              </button>

                              <button
                                onClick={() => {
                                  setSelectedAppointment(apt);
                                  setIsRescheduleModalOpen(true);
                                }}
                                title="Reschedule"
                                className="p-1.5 rounded-lg bg-purple-50 dark:bg-purple-950/40 hover:bg-purple-100 dark:hover:bg-purple-900/40 text-purple-600 dark:text-purple-400 cursor-pointer transition-colors"
                              >
                                <Clock className="w-3.5 h-3.5" />
                              </button>

                              <button
                                onClick={() => handleStatusChange(apt, 'cancelled')}
                                title="Cancel Appointment"
                                className="p-1.5 rounded-lg bg-rose-50 dark:bg-rose-950/40 hover:bg-rose-100 dark:hover:bg-rose-900/40 text-rose-600 dark:text-rose-400 cursor-pointer transition-colors"
                              >
                                <XCircle className="w-3.5 h-3.5" />
                              </button>
                            </>
                          )}
                        </div>
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Appointment Detail View Modal */}
      {selectedAppointment && !isRescheduleModalOpen && (
        <Modal
          isOpen={!!selectedAppointment}
          onClose={() => setSelectedAppointment(null)}
          title="Clinical Appointment Record"
          subtitle={`Appointment ID: ${selectedAppointment.id}`}
        >
          <div className="space-y-5 text-xs">
            <div className="flex items-center justify-between p-4 rounded-2xl bg-blue-50 dark:bg-blue-950/40 border border-blue-200 dark:border-blue-900">
              <div>
                <span className="text-[10px] font-bold text-blue-600 dark:text-blue-400 uppercase tracking-wider block">Status</span>
                <div className="mt-1">{getStatusBadge(selectedAppointment.status)}</div>
              </div>
              <div>
                <span className="text-[10px] font-bold text-slate-500 uppercase tracking-wider block text-right">Type</span>
                <span className="font-bold text-slate-800 dark:text-slate-200 capitalize text-right block mt-1">
                  {selectedAppointment.appointmentType.replace('_', ' ')}
                </span>
              </div>
            </div>

            <div className="grid grid-cols-2 gap-4">
              <div className="p-4 rounded-2xl bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700">
                <span className="text-[10px] font-bold text-slate-400 uppercase">Patient</span>
                <p className="font-bold text-slate-900 dark:text-white mt-1 text-sm">{selectedAppointment.patientName}</p>
                <span className="text-[10px] text-slate-500">ID: {selectedAppointment.patientId}</span>
              </div>

              <div className="p-4 rounded-2xl bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700">
                <span className="text-[10px] font-bold text-slate-400 uppercase">Assigned Physician</span>
                <p className="font-bold text-slate-900 dark:text-white mt-1 text-sm">{selectedAppointment.doctorName || 'Attending Physician'}</p>
              </div>
            </div>

            <div className="p-4 rounded-2xl bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700 space-y-2">
              <span className="text-[10px] font-bold text-slate-400 uppercase">Healthcare Facility</span>
              <p className="font-bold text-slate-900 dark:text-white">{selectedAppointment.hospitalName || 'Central Hospital'}</p>
              {selectedAppointment.departmentName && (
                <p className="text-slate-500">Department: {selectedAppointment.departmentName}</p>
              )}
            </div>

            <div className="p-4 rounded-2xl bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700 space-y-2">
              <span className="text-[10px] font-bold text-slate-400 uppercase">Scheduled Window</span>
              <p className="font-semibold text-slate-800 dark:text-slate-200">
                Start: {new Date(selectedAppointment.scheduledStart).toLocaleString()}
              </p>
              <p className="font-semibold text-slate-800 dark:text-slate-200">
                End: {new Date(selectedAppointment.scheduledEnd).toLocaleString()}
              </p>
            </div>

            <div className="p-4 rounded-2xl bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700">
              <span className="text-[10px] font-bold text-slate-400 uppercase">Clinical Reason</span>
              <p className="text-slate-800 dark:text-slate-200 mt-1 font-medium">{selectedAppointment.reason || 'None specified'}</p>
              {selectedAppointment.notes && (
                <p className="text-slate-500 mt-2 text-[11px] border-t border-slate-200 dark:border-slate-700 pt-2">
                  Notes: {selectedAppointment.notes}
                </p>
              )}
            </div>

            {selectedAppointment.status !== 'completed' && selectedAppointment.status !== 'cancelled' && (
              <div className="pt-2 flex justify-between gap-2">
                <button
                  type="button"
                  onClick={() => handleStatusChange(selectedAppointment, 'cancelled')}
                  className="px-4 py-2 rounded-xl bg-rose-50 dark:bg-rose-950 text-rose-600 dark:text-rose-400 font-bold hover:bg-rose-100 cursor-pointer"
                >
                  Cancel Appointment
                </button>
                <div className="flex gap-2">
                  <button
                    type="button"
                    onClick={() => setIsRescheduleModalOpen(true)}
                    className="px-4 py-2 rounded-xl bg-purple-600 hover:bg-purple-700 text-white font-bold cursor-pointer"
                  >
                    Reschedule
                  </button>
                  <button
                    type="button"
                    onClick={() => handleStatusChange(selectedAppointment, 'completed')}
                    className="px-4 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white font-bold cursor-pointer"
                  >
                    Mark Completed
                  </button>
                </div>
              </div>
            )}
          </div>
        </Modal>
      )}

      {/* Reschedule Modal */}
      {isRescheduleModalOpen && selectedAppointment && (
        <Modal
          isOpen={isRescheduleModalOpen}
          onClose={() => setIsRescheduleModalOpen(false)}
          title="Reschedule Appointment"
          subtitle={`Reallocate calendar slot for ${selectedAppointment.patientName}`}
        >
          <form onSubmit={handleRescheduleSubmit} className="space-y-4 text-xs">
            <div>
              <label className="block font-bold text-slate-700 dark:text-slate-300 mb-1">
                New Date & Time
              </label>
              <input
                type="datetime-local"
                value={rescheduleDate}
                onChange={e => setRescheduleDate(e.target.value)}
                required
                className="w-full p-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-slate-900 dark:text-white"
              />
            </div>

            <div className="pt-4 flex justify-end gap-2">
              <button
                type="button"
                onClick={() => setIsRescheduleModalOpen(false)}
                className="px-4 py-2 rounded-xl bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300 font-semibold cursor-pointer"
              >
                Back
              </button>
              <button
                type="submit"
                disabled={isSubmitting || !rescheduleDate}
                className="px-4 py-2 rounded-xl bg-purple-600 hover:bg-purple-700 text-white font-bold cursor-pointer disabled:opacity-50"
              >
                {isSubmitting ? 'Updating...' : 'Confirm Reschedule'}
              </button>
            </div>
          </form>
        </Modal>
      )}

      {/* Book Appointment Modal */}
      {isBookModalOpen && (
        <Modal
          isOpen={isBookModalOpen}
          onClose={() => setIsBookModalOpen(false)}
          title="Book Patient Appointment"
          subtitle="Directly writes new scheduling record to the centralized database."
        >
          <form onSubmit={handleBookSubmit} className="space-y-4 text-xs">
            {/* Patient Selector */}
            {isPatient ? (
              <div>
                <label className="block font-bold text-slate-700 dark:text-slate-300 mb-1">
                  Patient (Self)
                </label>
                <div className="w-full p-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-100 dark:bg-slate-800 text-slate-900 dark:text-white font-medium flex items-center justify-between">
                  <span>{user?.name} (Personal Health Record)</span>
                  <span className="text-[10px] px-2 py-0.5 rounded bg-emerald-100 dark:bg-emerald-950 text-emerald-700 dark:text-emerald-300 font-mono">
                    MRN Verified
                  </span>
                </div>
              </div>
            ) : (
              <div>
                <label className="block font-bold text-slate-700 dark:text-slate-300 mb-1">
                  Select Patient *
                </label>
                <select
                  value={formPatientId}
                  onChange={e => setFormPatientId(e.target.value)}
                  required
                  className="w-full p-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-slate-900 dark:text-white"
                >
                  <option value="">Select a patient...</option>
                  {patients?.map(p => (
                    <option key={p.id} value={p.id}>
                      {p.name} ({p.mrn || p.id.slice(0, 8)}) - {p.gender}, Age {p.age}
                    </option>
                  ))}
                </select>
              </div>
            )}

            {/* Hospital Facility */}
            <div>
              <label className="block font-bold text-slate-700 dark:text-slate-300 mb-1">
                Hospital Facility *
              </label>
              <select
                value={formHospitalId}
                onChange={e => setFormHospitalId(e.target.value)}
                required
                className="w-full p-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-slate-900 dark:text-white"
              >
                <option value="">Select hospital facility...</option>
                {hospitals?.map(h => (
                  <option key={h.id} value={h.id}>
                    {h.name} ({h.code})
                  </option>
                ))}
              </select>
            </div>

            {/* Attending Doctor */}
            <div>
              <label className="block font-bold text-slate-700 dark:text-slate-300 mb-1">
                Attending Physician
              </label>
              <select
                value={formDoctorId}
                onChange={e => setFormDoctorId(e.target.value)}
                className="w-full p-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-slate-900 dark:text-white"
              >
                <option value="">Select physician (optional)...</option>
                {doctors?.map(d => (
                  <option key={d.id} value={d.id}>
                    {d.name} - {d.specialization || d.department}
                  </option>
                ))}
              </select>
            </div>

            {/* Type and Start Time */}
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block font-bold text-slate-700 dark:text-slate-300 mb-1">
                  Appointment Type
                </label>
                <select
                  value={formType}
                  onChange={e => setFormType(e.target.value)}
                  className="w-full p-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-slate-900 dark:text-white"
                >
                  <option value="consultation">Consultation</option>
                  <option value="follow_up">Follow Up</option>
                  <option value="procedure">Procedure</option>
                  <option value="lab">Lab Examination</option>
                  <option value="imaging">Medical Imaging</option>
                  <option value="vaccination">Vaccination</option>
                  <option value="teleconsult">Teleconsultation</option>
                </select>
              </div>

              <div>
                <label className="block font-bold text-slate-700 dark:text-slate-300 mb-1">
                  Scheduled Date & Time *
                </label>
                <input
                  type="datetime-local"
                  value={formStartDate}
                  onChange={e => setFormStartDate(e.target.value)}
                  required
                  className="w-full p-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-slate-900 dark:text-white"
                />
              </div>
            </div>

            {/* Clinical Reason */}
            <div>
              <label className="block font-bold text-slate-700 dark:text-slate-300 mb-1">
                Clinical Reason / Indication
              </label>
              <input
                type="text"
                value={formReason}
                onChange={e => setFormReason(e.target.value)}
                placeholder="e.g. Glycemic control review, Hypertension assessment"
                className="w-full p-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-slate-900 dark:text-white"
              />
            </div>

            {/* Additional Notes */}
            <div>
              <label className="block font-bold text-slate-700 dark:text-slate-300 mb-1">
                Preparation Notes
              </label>
              <textarea
                value={formNotes}
                onChange={e => setFormNotes(e.target.value)}
                rows={2}
                placeholder="Fasting required 8 hours prior, bring previous reports..."
                className="w-full p-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-slate-900 dark:text-white"
              />
            </div>

            <div className="pt-4 flex justify-end gap-2">
              <button
                type="button"
                onClick={() => setIsBookModalOpen(false)}
                className="px-4 py-2 rounded-xl bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300 font-semibold cursor-pointer"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={isSubmitting}
                className="px-4 py-2 rounded-xl bg-blue-600 hover:bg-blue-700 text-white font-bold cursor-pointer disabled:opacity-50"
              >
                {isSubmitting ? 'Booking...' : 'Confirm & Save to EHR'}
              </button>
            </div>
          </form>
        </Modal>
      )}
    </div>
  );
};
