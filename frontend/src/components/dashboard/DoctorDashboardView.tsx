import React from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Stethoscope,
  Calendar,
  Users,
  TestTube2,
  Pill,
  Sparkles,
  Clock,
  ArrowRight,
  Plus,
  AlertTriangle,
  CheckCircle2,
  FileText,
  UserCheck,
  Activity
} from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import {
  useAppointments,
  usePatients,
  useLabOrders,
  usePrescriptions
} from '../../services/api';
import { StatCard } from '../common/StatCard';
import { Badge } from '../common/Badge';

export const DoctorDashboardView: React.FC = () => {
  const navigate = useNavigate();
  const { user } = useAuth();

  const { data: appointmentsData } = useAppointments();
  const { data: patients } = usePatients();
  const { data: labOrders } = useLabOrders();
  const { data: prescriptions } = usePrescriptions();

  const appointments = appointmentsData?.items ?? [];
  const todayDateStr = new Date().toISOString().split('T')[0];
  
  // Doctor's today & upcoming appointments
  const todayAppointments = appointments.filter(a => a.date === todayDateStr || a.status === 'scheduled');
  const criticalLabs = labOrders ? labOrders.filter(l => l.isCritical) : [];

  return (
    <div className="space-y-8 animate-in fade-in duration-200">
      {/* Doctor Welcome Banner */}
      <div className="p-6 md:p-8 rounded-3xl bg-gradient-to-r from-blue-700 via-indigo-800 to-slate-900 text-white shadow-xl relative overflow-hidden flex flex-col md:flex-row items-start md:items-center justify-between gap-6">
        <div className="relative z-10 max-w-2xl space-y-2">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-white/10 backdrop-blur-md border border-white/20 text-xs font-semibold">
            <Stethoscope className="w-4 h-4 text-blue-300" />
            <span>Clinical Care & Decision Support Portal</span>
          </div>
          <h1 className="text-2xl md:text-3xl font-extrabold tracking-tight">
            {user?.name || 'Dr. Practitioner'}
          </h1>
          <p className="text-sm text-blue-100/90 leading-relaxed">
            Manage your daily consultation schedule, review authorized patient charts, document encounters, and leverage AI clinical decision support models.
          </p>
          <div className="flex flex-wrap items-center gap-4 pt-1 text-xs text-blue-200">
            <span>Hospital: <strong>{user?.hospitalName}</strong></span>
            <span>•</span>
            <span>Department: <strong>{user?.departmentName || 'General Clinical Medicine'}</strong></span>
            <span>•</span>
            <span>Role: <strong>Attending Physician</strong></span>
          </div>
        </div>

        {/* Quick Action Buttons */}
        <div className="relative z-10 flex flex-wrap items-center gap-3 shrink-0">
          <button
            onClick={() => navigate('/medical-records')}
            className="flex items-center gap-2 px-4 py-2.5 rounded-2xl bg-white/10 hover:bg-white/20 backdrop-blur-md border border-white/20 font-semibold text-xs transition-all active:scale-95"
          >
            <FileText className="w-4 h-4" />
            <span>New SOAP Note</span>
          </button>
          <button
            onClick={() => navigate('/ai')}
            className="flex items-center gap-2 px-5 py-2.5 rounded-2xl bg-gradient-to-r from-cyan-400 to-blue-500 text-slate-950 font-bold text-xs hover:from-cyan-300 hover:to-blue-400 transition-all shadow-lg shadow-black/10 hover:shadow-xl active:scale-95"
          >
            <Sparkles className="w-4 h-4" />
            <span>Clinical AI CDS</span>
          </button>
        </div>
      </div>

      {/* KPI Stat Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
        <StatCard
          title="Today's Consultations"
          value={todayAppointments.length}
          subtitle="Scheduled appointments"
          icon={Calendar}
          color="blue"
        />
        <StatCard
          title="Authorized Patients"
          value={patients?.length || 0}
          subtitle="Active care relationships"
          icon={Users}
          color="indigo"
        />
        <StatCard
          title="Active Prescriptions"
          value={prescriptions?.length || 0}
          subtitle="Medications issued"
          icon={Pill}
          color="purple"
        />
        <StatCard
          title="Critical Lab Alerts"
          value={criticalLabs.length}
          subtitle="Requiring immediate review"
          icon={AlertTriangle}
          color="rose"
        />
      </div>

      {/* Main Content Grid: Schedule & Clinical AI Callout */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Doctor's Consultation Schedule (7 cols) */}
        <div className="lg:col-span-7 p-6 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <h3 className="text-base font-bold text-slate-900 dark:text-white">Upcoming Consultations</h3>
              <p className="text-xs text-slate-500 dark:text-slate-400">Assigned patient appointments</p>
            </div>
            <button
              onClick={() => navigate('/appointments')}
              className="text-xs font-semibold text-blue-600 dark:text-blue-400 hover:underline flex items-center gap-1"
            >
              <span>Manage All</span>
              <ArrowRight className="w-3.5 h-3.5" />
            </button>
          </div>

          <div className="space-y-3">
            {todayAppointments.length === 0 ? (
              <div className="p-8 text-center rounded-2xl bg-slate-50 dark:bg-slate-800/40 border border-dashed border-slate-200 dark:border-slate-700">
                <Calendar className="w-8 h-8 text-slate-400 mx-auto mb-2" />
                <p className="text-xs font-medium text-slate-600 dark:text-slate-400">No pending appointments scheduled for today.</p>
              </div>
            ) : (
              todayAppointments.slice(0, 5).map(apt => (
                <div
                  key={apt.id}
                  className="p-4 rounded-2xl bg-slate-50 dark:bg-slate-800/60 border border-slate-200/70 dark:border-slate-700/60 flex flex-col sm:flex-row sm:items-center justify-between gap-3 hover:border-blue-300 dark:hover:border-blue-700 transition-colors"
                >
                  <div className="flex items-start gap-3">
                    <div className="p-2.5 rounded-xl bg-blue-100 dark:bg-blue-900/60 text-blue-700 dark:text-blue-300 shrink-0">
                      <Clock className="w-4 h-4" />
                    </div>
                    <div>
                      <div className="flex items-center gap-2">
                        <span className="text-xs font-bold text-slate-900 dark:text-white">
                          {apt.patientName || `Patient #${apt.patientId?.slice(0, 8)}`}
                        </span>
                        <Badge
                          variant={
                            apt.status === 'confirmed'
                              ? 'success'
                              : apt.status === 'completed'
                              ? 'info'
                              : apt.status === 'cancelled'
                              ? 'error'
                              : 'warning'
                          }
                          size="sm"
                        >
                          {apt.status}
                        </Badge>
                      </div>
                      <p className="text-xs text-slate-600 dark:text-slate-400 mt-0.5">
                        {apt.appointmentType || 'Consultation'} • {apt.reason || 'General Follow-up'}
                      </p>
                      <p className="text-[11px] font-mono text-slate-400 dark:text-slate-500 mt-1">
                        {apt.date} • {apt.startTime} - {apt.endTime}
                      </p>
                    </div>
                  </div>

                  <div className="flex items-center gap-2 self-end sm:self-center">
                    <button
                      onClick={() => navigate(`/patients?id=${apt.patientId}`)}
                      className="px-3 py-1.5 rounded-xl bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-xs font-bold text-blue-600 dark:text-blue-400 hover:bg-blue-50 dark:hover:bg-blue-950 transition-colors"
                    >
                      Open Chart
                    </button>
                    <button
                      onClick={() => navigate('/medical-records')}
                      className="px-3 py-1.5 rounded-xl bg-blue-600 text-white text-xs font-bold hover:bg-blue-700 transition-colors"
                    >
                      Encounter
                    </button>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>

        {/* Clinical AI Decision Support Callout (5 cols) */}
        <div className="lg:col-span-5 space-y-6">
          <div className="p-6 rounded-3xl bg-gradient-to-br from-indigo-900 via-slate-900 to-slate-950 text-white border border-indigo-800/60 shadow-xl space-y-4">
            <div className="flex items-center gap-3">
              <div className="p-2.5 rounded-2xl bg-indigo-500/20 text-indigo-300 border border-indigo-400/30">
                <Sparkles className="w-5 h-5" />
              </div>
              <div>
                <h3 className="text-base font-bold">AI Clinical Decision Support</h3>
                <p className="text-xs text-indigo-200/80">Real-Time Predictive Risk Stratification</p>
              </div>
            </div>

            <p className="text-xs text-slate-300 leading-relaxed">
              Synthesize clinical parameters with machine learning models trained on verified biomedical datasets. Assist diagnostic workflows with calibrated confidence scores and Shapley explanations.
            </p>

            <div className="space-y-2 text-xs">
              <div className="p-2.5 rounded-2xl bg-white/5 border border-white/10 flex items-center justify-between">
                <span>Diabetes Mellitus (Pima Indians)</span>
                <span className="font-mono text-purple-400 font-bold">RandomForest + SHAP</span>
              </div>
              <div className="p-2.5 rounded-2xl bg-white/5 border border-white/10 flex items-center justify-between">
                <span>Cardiovascular / Heart Disease (UCI)</span>
                <span className="font-mono text-rose-400 font-bold">GradientBoost + SHAP</span>
              </div>
              <div className="p-2.5 rounded-2xl bg-white/5 border border-white/10 flex items-center justify-between">
                <span>Chronic Kidney Disease (CKD)</span>
                <span className="font-mono text-amber-400 font-bold">ML Pipeline + SHAP</span>
              </div>
              <div className="p-2.5 rounded-2xl bg-white/5 border border-white/10 flex items-center justify-between">
                <span>Hepatic / Liver Disease (ILPD)</span>
                <span className="font-mono text-teal-400 font-bold">ML Pipeline + SHAP</span>
              </div>
              <div className="p-2.5 rounded-2xl bg-white/5 border border-white/10 flex items-center justify-between">
                <span>Chest Radiograph Pneumonia (RSNA)</span>
                <span className="font-mono text-blue-400 font-bold">PyTorch CNN + Grad-CAM</span>
              </div>
            </div>

            <button
              onClick={() => navigate('/ai')}
              className="w-full flex items-center justify-center gap-2 py-3 rounded-2xl bg-indigo-600 hover:bg-indigo-500 text-white font-bold text-xs shadow-md transition-all active:scale-98"
            >
              <span>Launch Clinical AI Prediction</span>
              <ArrowRight className="w-4 h-4" />
            </button>
          </div>

          {/* Quick Care Guidelines */}
          <div className="p-5 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs">
            <div className="flex items-center gap-2 text-xs font-bold text-slate-900 dark:text-white mb-2">
              <CheckCircle2 className="w-4 h-4 text-emerald-500" />
              <span>Evidence-Based Care Compliance</span>
            </div>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              Ensure all newly issued prescriptions have verified contraindication and allergy screening before pharmacy dispatch.
            </p>
          </div>
        </div>
      </div>

      {/* Patient Care Roster & Abnormal Diagnostics */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Patient Care Roster (7 cols) */}
        <div className="lg:col-span-7 p-6 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="text-base font-bold text-slate-900 dark:text-white">Assigned Patient Roster</h3>
            <button
              onClick={() => navigate('/patients')}
              className="text-xs font-bold text-blue-600 dark:text-blue-400 hover:underline"
            >
              View All Patients
            </button>
          </div>

          <div className="space-y-3">
            {patients?.slice(0, 4).map(pat => (
              <div
                key={pat.id}
                onClick={() => navigate(`/patients?id=${pat.id}`)}
                className="p-3.5 rounded-2xl bg-slate-50 dark:bg-slate-800/60 border border-slate-200/70 dark:border-slate-700/60 flex items-center justify-between cursor-pointer hover:bg-blue-50/50 dark:hover:bg-blue-950/40 transition-colors"
              >
                <div>
                  <div className="flex items-center gap-2">
                    <span className="text-xs font-bold text-slate-900 dark:text-white">{pat.name}</span>
                    <span className="text-[10px] font-mono px-1.5 py-0.5 rounded bg-slate-200 dark:bg-slate-700 text-slate-700 dark:text-slate-300">
                      MRN: {pat.mrn}
                    </span>
                  </div>
                  <p className="text-[11px] text-slate-500 dark:text-slate-400 mt-0.5">
                    {pat.gender}, {pat.age} yrs • Blood: {pat.bloodType || 'A+'} • Room: {pat.roomNumber || 'Outpatient'}
                  </p>
                </div>

                <button
                  onClick={(e) => {
                    e.stopPropagation();
                    navigate(`/patients?id=${pat.id}`);
                  }}
                  className="px-3 py-1.5 rounded-xl bg-blue-50 dark:bg-blue-950/60 text-blue-700 dark:text-blue-300 text-xs font-bold hover:bg-blue-100 transition-colors"
                >
                  View Chart
                </button>
              </div>
            ))}
          </div>
        </div>

        {/* Critical Alerts / Abnormal Diagnostic Feed (5 cols) */}
        <div className="lg:col-span-5 p-6 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="text-base font-bold text-slate-900 dark:text-white">Diagnostic Attention Required</h3>
            <span className="text-xs text-rose-500 font-semibold flex items-center gap-1">
              <span className="w-2 h-2 rounded-full bg-rose-500 animate-pulse" />
              Live Alerts
            </span>
          </div>

          <div className="space-y-3">
            {criticalLabs.length === 0 ? (
              <div className="p-6 text-center rounded-2xl bg-emerald-50 dark:bg-emerald-950/30 border border-emerald-200/50 dark:border-emerald-800/40">
                <CheckCircle2 className="w-6 h-6 text-emerald-500 mx-auto mb-1.5" />
                <p className="text-xs font-bold text-emerald-900 dark:text-emerald-300">No Critical Lab Values Pending</p>
                <p className="text-[11px] text-emerald-700 dark:text-emerald-400">All patient diagnostic test panels within standard reference ranges.</p>
              </div>
            ) : (
              criticalLabs.slice(0, 3).map(lab => (
                <div
                  key={lab.id}
                  className="p-3.5 rounded-2xl bg-rose-50/80 dark:bg-rose-950/30 border border-rose-200 dark:border-rose-900/50 flex items-start gap-3"
                >
                  <AlertTriangle className="w-4 h-4 text-rose-600 dark:text-rose-400 shrink-0 mt-0.5" />
                  <div>
                    <h5 className="text-xs font-bold text-rose-900 dark:text-rose-200">
                      {lab.testName} (Critical Alert)
                    </h5>
                    <p className="text-[11px] text-rose-700 dark:text-rose-300 mt-0.5">
                      Patient: {lab.patientName} • Priority: STAT
                    </p>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      </div>
    </div>
  );
};
