import React from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Calendar,
  Pill,
  TestTube2,
  FolderKanban,
  Binary,
  Clock,
  ArrowRight,
  Plus,
  ShieldCheck,
  CheckCircle2,
  UserCheck,
  HeartPulse,
  AlertCircle
} from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import {
  useAppointments,
  usePrescriptions,
  useLabOrders,
  useMedicalDocuments
} from '../../services/api';
import { StatCard } from '../common/StatCard';
import { Badge } from '../common/Badge';

export const PatientPortalDashboardView: React.FC = () => {
  const navigate = useNavigate();
  const { user } = useAuth();

  const { data: appointmentsData, isLoading: aptLoading } = useAppointments({ patient_id: user?.patientId || undefined });
  const { data: prescriptions, isLoading: rxLoading } = usePrescriptions();
  const { data: labOrders, isLoading: labLoading } = useLabOrders();
  const { data: documents, isLoading: docLoading } = useMedicalDocuments();

  const appointments = appointmentsData?.items ?? [];
  const upcomingAppointments = appointments.filter(a => a.status === 'scheduled' || a.status === 'confirmed' || a.status === 'rescheduled');
  const pastAppointments = appointments.filter(a => a.status === 'completed');

  return (
    <div className="space-y-8 animate-in fade-in duration-200">
      {/* Patient Welcome Banner */}
      <div className="p-6 md:p-8 rounded-3xl bg-gradient-to-r from-teal-700 via-emerald-800 to-slate-900 text-white shadow-xl relative overflow-hidden flex flex-col md:flex-row items-start md:items-center justify-between gap-6">
        <div className="relative z-10 max-w-2xl space-y-2">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-white/10 backdrop-blur-md border border-white/20 text-xs font-semibold">
            <HeartPulse className="w-4 h-4 text-emerald-300" />
            <span>Secure Patient Personal Health Record (PHR)</span>
          </div>
          <h1 className="text-2xl md:text-3xl font-extrabold tracking-tight">
            Welcome, {user?.name || 'Valued Patient'}
          </h1>
          <p className="text-sm text-emerald-100/90 leading-relaxed">
            Your centralized healthcare portal. View your verified medical records, upcoming consultations, active prescriptions, and lab results.
          </p>
          <div className="flex flex-wrap items-center gap-4 pt-1 text-xs text-emerald-200">
            <span>Primary Care: <strong>{user?.hospitalName}</strong></span>
            <span>•</span>
            <span>Account Security: <strong>HIPAA & ABAC Protected</strong></span>
          </div>
        </div>

        {/* Quick Action Button */}
        <div className="relative z-10 flex flex-wrap items-center gap-3 shrink-0">
          <button
            onClick={() => navigate('/appointments')}
            className="flex items-center gap-2 px-5 py-3 rounded-2xl bg-white text-emerald-900 font-bold text-sm hover:bg-emerald-50 transition-all shadow-lg shadow-black/10 hover:shadow-xl active:scale-95"
          >
            <Plus className="w-4 h-4" />
            <span>Book New Appointment</span>
          </button>
        </div>
      </div>

      {/* Patient Quick Metrics */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
        <StatCard
          title="Upcoming Consultations"
          value={upcomingAppointments.length}
          subtitle="Scheduled appointments"
          icon={Calendar}
          color="emerald"
        />
        <StatCard
          title="Active Prescriptions"
          value={prescriptions?.length || 0}
          subtitle="Pharmaceutical regimens"
          icon={Pill}
          color="blue"
        />
        <StatCard
          title="Lab Test Results"
          value={labOrders?.length || 0}
          subtitle="Verified diagnostic tests"
          icon={TestTube2}
          color="purple"
        />
        <StatCard
          title="Medical Documents"
          value={documents?.length || 0}
          subtitle="Clinical reports & summaries"
          icon={FolderKanban}
          color="amber"
        />
      </div>

      {/* Main Content Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-8">
        {/* Left Column: Upcoming Consultations & Records */}
        <div className="lg:col-span-8 space-y-8">
          {/* Upcoming Consultations Card */}
          <div className="p-6 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200/80 dark:border-slate-800/80 shadow-xs">
            <div className="flex items-center justify-between mb-6">
              <div>
                <h3 className="text-base font-bold text-slate-900 dark:text-white">
                  My Consultations & Visits
                </h3>
                <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
                  Confirmed clinical bookings with your attending physicians
                </p>
              </div>
              <button
                onClick={() => navigate('/appointments')}
                className="text-xs font-semibold text-emerald-600 dark:text-emerald-400 hover:underline flex items-center gap-1"
              >
                <span>View Calendar</span>
                <ArrowRight className="w-3.5 h-3.5" />
              </button>
            </div>

            {upcomingAppointments.length > 0 ? (
              <div className="space-y-3">
                {upcomingAppointments.slice(0, 4).map((apt) => (
                  <div
                    key={apt.id}
                    className="p-4 rounded-2xl bg-slate-50 dark:bg-slate-800/60 border border-slate-200/60 dark:border-slate-700/60 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 hover:border-emerald-500/40 transition-colors"
                  >
                    <div className="flex items-start gap-3.5">
                      <div className="w-10 h-10 rounded-xl bg-emerald-100 dark:bg-emerald-950/80 text-emerald-700 dark:text-emerald-300 flex items-center justify-center shrink-0">
                        <Calendar className="w-5 h-5" />
                      </div>
                      <div>
                        <div className="flex items-center gap-2">
                          <h4 className="text-sm font-bold text-slate-900 dark:text-white">
                            {apt.doctorName || 'Attending Physician'}
                          </h4>
                          <Badge variant="purple">{apt.status}</Badge>
                        </div>
                        <p className="text-xs text-slate-600 dark:text-slate-400 mt-0.5">
                          {apt.hospitalName} • {apt.appointmentType || 'Consultation'}
                        </p>
                        <div className="flex items-center gap-3 mt-1 text-[11px] text-slate-500 dark:text-slate-400">
                          <span className="flex items-center gap-1">
                            <Clock className="w-3 h-3 text-slate-400" />
                            {apt.scheduledStart ? new Date(apt.scheduledStart).toLocaleString() : 'Date Pending'}
                          </span>
                          {apt.reason && <span>• Reason: {apt.reason}</span>}
                        </div>
                      </div>
                    </div>

                    <button
                      onClick={() => navigate('/appointments')}
                      className="px-3 py-1.5 rounded-xl border border-slate-300 dark:border-slate-600 hover:bg-white dark:hover:bg-slate-700 text-xs font-semibold text-slate-700 dark:text-slate-200 transition-colors shrink-0"
                    >
                      Manage
                    </button>
                  </div>
                ))}
              </div>
            ) : (
              <div className="text-center py-8 p-6 rounded-2xl bg-slate-50 dark:bg-slate-800/40 border border-dashed border-slate-300 dark:border-slate-700">
                <Calendar className="w-8 h-8 text-slate-400 mx-auto mb-2" />
                <p className="text-sm font-bold text-slate-700 dark:text-slate-300">No Upcoming Appointments</p>
                <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">
                  You have no scheduled clinical visits. Need to consult with a specialist?
                </p>
                <button
                  onClick={() => navigate('/appointments')}
                  className="mt-4 px-4 py-2 rounded-xl bg-emerald-600 text-white font-bold text-xs hover:bg-emerald-700 transition-colors"
                >
                  Book Appointment Now
                </button>
              </div>
            )}
          </div>

          {/* Active Prescriptions Card */}
          <div className="p-6 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200/80 dark:border-slate-800/80 shadow-xs">
            <div className="flex items-center justify-between mb-6">
              <div>
                <h3 className="text-base font-bold text-slate-900 dark:text-white">
                  My Active Prescriptions & Medications
                </h3>
                <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
                  Pharmaceutical orders authorized by your medical care team
                </p>
              </div>
              <button
                onClick={() => navigate('/prescriptions')}
                className="text-xs font-semibold text-emerald-600 dark:text-emerald-400 hover:underline flex items-center gap-1"
              >
                <span>All Prescriptions</span>
                <ArrowRight className="w-3.5 h-3.5" />
              </button>
            </div>

            {prescriptions && prescriptions.length > 0 ? (
              <div className="divide-y divide-slate-100 dark:divide-slate-800">
                {prescriptions.slice(0, 5).map((rx) => (
                  <div key={rx.id} className="py-3.5 flex items-center justify-between gap-4">
                    <div className="flex items-center gap-3">
                      <div className="w-9 h-9 rounded-xl bg-blue-50 dark:bg-blue-950/60 text-blue-600 dark:text-blue-400 flex items-center justify-center shrink-0">
                        <Pill className="w-4 h-4" />
                      </div>
                      <div>
                        <h4 className="text-xs font-bold text-slate-900 dark:text-white">
                          {rx.medication}
                        </h4>
                        <p className="text-[11px] text-slate-500 dark:text-slate-400">
                          {rx.dosage} • {rx.frequency} ({rx.duration})
                        </p>
                      </div>
                    </div>

                    <div className="text-right">
                      <span className="text-[11px] font-semibold text-slate-700 dark:text-slate-300">
                        Refills: {rx.refills}
                      </span>
                      <p className="text-[10px] text-slate-400">
                        Prescribed: {new Date(rx.prescribedDate).toLocaleDateString()}
                      </p>
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <div className="text-center py-6 text-xs text-slate-500">
                No active pharmaceutical prescriptions on file.
              </div>
            )}
          </div>
        </div>

        {/* Right Column: Health Record Navigation & Quick Info */}
        <div className="lg:col-span-4 space-y-6">
          {/* Health Records Navigation Card */}
          <div className="p-6 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200/80 dark:border-slate-800/80 shadow-xs space-y-4">
            <h3 className="text-sm font-bold text-slate-900 dark:text-white">
              Clinical Care Records
            </h3>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              Access your longitudinal health records securely:
            </p>

            <div className="space-y-2">
              <button
                onClick={() => navigate('/medical-records')}
                className="w-full p-3 rounded-2xl bg-slate-50 dark:bg-slate-800/60 hover:bg-emerald-50 dark:hover:bg-emerald-950/40 border border-slate-200/60 dark:border-slate-700/60 flex items-center justify-between text-left transition-colors"
              >
                <div className="flex items-center gap-3">
                  <div className="w-8 h-8 rounded-lg bg-emerald-100 dark:bg-emerald-900 text-emerald-700 dark:text-emerald-300 flex items-center justify-center">
                    <HeartPulse className="w-4 h-4" />
                  </div>
                  <div>
                    <h4 className="text-xs font-bold text-slate-900 dark:text-white">Clinical Encounters</h4>
                    <p className="text-[10px] text-slate-500">Doctor visit notes & summaries</p>
                  </div>
                </div>
                <ArrowRight className="w-4 h-4 text-slate-400" />
              </button>

              <button
                onClick={() => navigate('/laboratory')}
                className="w-full p-3 rounded-2xl bg-slate-50 dark:bg-slate-800/60 hover:bg-emerald-50 dark:hover:bg-emerald-950/40 border border-slate-200/60 dark:border-slate-700/60 flex items-center justify-between text-left transition-colors"
              >
                <div className="flex items-center gap-3">
                  <div className="w-8 h-8 rounded-lg bg-purple-100 dark:bg-purple-900 text-purple-700 dark:text-purple-300 flex items-center justify-center">
                    <TestTube2 className="w-4 h-4" />
                  </div>
                  <div>
                    <h4 className="text-xs font-bold text-slate-900 dark:text-white">Laboratory Findings</h4>
                    <p className="text-[10px] text-slate-500">Biochemistry, hematology, blood panels</p>
                  </div>
                </div>
                <ArrowRight className="w-4 h-4 text-slate-400" />
              </button>

              <button
                onClick={() => navigate('/medical-documents')}
                className="w-full p-3 rounded-2xl bg-slate-50 dark:bg-slate-800/60 hover:bg-emerald-50 dark:hover:bg-emerald-950/40 border border-slate-200/60 dark:border-slate-700/60 flex items-center justify-between text-left transition-colors"
              >
                <div className="flex items-center gap-3">
                  <div className="w-8 h-8 rounded-lg bg-amber-100 dark:bg-amber-900 text-amber-700 dark:text-amber-300 flex items-center justify-center">
                    <FolderKanban className="w-4 h-4" />
                  </div>
                  <div>
                    <h4 className="text-xs font-bold text-slate-900 dark:text-white">Uploaded Documents</h4>
                    <p className="text-[10px] text-slate-500">Discharge summaries & referral letters</p>
                  </div>
                </div>
                <ArrowRight className="w-4 h-4 text-slate-400" />
              </button>

              <button
                onClick={() => navigate('/medical-imaging')}
                className="w-full p-3 rounded-2xl bg-slate-50 dark:bg-slate-800/60 hover:bg-emerald-50 dark:hover:bg-emerald-950/40 border border-slate-200/60 dark:border-slate-700/60 flex items-center justify-between text-left transition-colors"
              >
                <div className="flex items-center gap-3">
                  <div className="w-8 h-8 rounded-lg bg-blue-100 dark:bg-blue-900 text-blue-700 dark:text-blue-300 flex items-center justify-center">
                    <Binary className="w-4 h-4" />
                  </div>
                  <div>
                    <h4 className="text-xs font-bold text-slate-900 dark:text-white">Medical Imaging</h4>
                    <p className="text-[10px] text-slate-500">X-Ray and diagnostic radiology reports</p>
                  </div>
                </div>
                <ArrowRight className="w-4 h-4 text-slate-400" />
              </button>
            </div>
          </div>

          {/* Privacy & Rights Notice */}
          <div className="p-6 rounded-3xl bg-slate-900 text-white shadow-xl space-y-3">
            <div className="flex items-center gap-2 text-emerald-400">
              <ShieldCheck className="w-5 h-5" />
              <h4 className="text-xs font-bold uppercase tracking-wider">Patient Privacy Guarantee</h4>
            </div>
            <p className="text-xs text-slate-300 leading-relaxed">
              Your clinical data is strictly confidential. Only authorized clinicians assigned to your care can access your identifiable records.
            </p>
            <div className="pt-2 border-t border-slate-800 text-[11px] text-slate-400">
              HIPAA Privacy Rule • Role-Based Access Isolation Verified
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
