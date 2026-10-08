import React from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Building2,
  Stethoscope,
  Users,
  Calendar,
  TestTube2,
  Pill,
  FileSearch,
  Activity,
  ArrowRight,
  Plus,
  Network,
  ShieldCheck,
  AlertTriangle
} from 'lucide-react';
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
  PieChart,
  Pie,
  Cell
} from 'recharts';
import { StatCard } from '../common/StatCard';
import { Badge } from '../common/Badge';
import {
  useHospitals,
  useDoctors,
  usePatients,
  useIntegrationConnectors,
  useLabOrders,
  useMedicalDocuments,
  useAppointments,
  usePrescriptions
} from '../../services/api';

const patientGrowthData = [
  { month: 'Jan', count: 980 },
  { month: 'Feb', count: 1050 },
  { month: 'Mar', count: 1120 },
  { month: 'Apr', count: 1210 },
  { month: 'May', count: 1290 },
  { month: 'Jun', count: 1360 },
  { month: 'Jul', count: 1420 }
];

const appointmentTrendsData = [
  { day: 'Mon', completed: 42, scheduled: 48 },
  { day: 'Tue', completed: 38, scheduled: 45 },
  { day: 'Wed', completed: 50, scheduled: 52 },
  { day: 'Thu', completed: 35, scheduled: 38 },
  { day: 'Fri', completed: 44, scheduled: 46 },
  { day: 'Sat', completed: 20, scheduled: 22 },
  { day: 'Sun', completed: 12, scheduled: 15 }
];

const hospitalStatsData = [
  { name: 'Saint Jude', beds: 650, patients: 512 },
  { name: 'Mayo Clinic', beds: 480, patients: 389 },
  { name: 'Johns Hopkins', beds: 320, patients: 245 },
  { name: 'Kaiser Clinic', beds: 120, patients: 98 }
];

const labDistributionData = [
  { name: 'Hematology', value: 35, color: '#3b82f6' },
  { name: 'Biochemistry', value: 40, color: '#8b5cf6' },
  { name: 'Microbiology', value: 15, color: '#10b981' },
  { name: 'Pathology', value: 10, color: '#f59e0b' }
];

const timelineEvents = [
  {
    id: 't-1',
    time: '10 mins ago',
    title: 'Critical Lab Alert Dispatched',
    desc: 'Serum Potassium (6.3 mmol/L) flagged for Patient David K. Henderson (MRN-4491028).',
    type: 'alert'
  },
  {
    id: 't-2',
    time: '25 mins ago',
    title: 'HL7 FHIR Bundle Ingested',
    desc: 'Saint Jude Regional Feeder imported 342 clinical observation records.',
    type: 'sync'
  },
  {
    id: 't-3',
    time: '1 hour ago',
    title: 'Break Glass Security Event',
    desc: 'Emergency unrestricted chart access initiated by Dr. Marcus Vance.',
    type: 'security'
  },
  {
    id: 't-4',
    time: '2 hours ago',
    title: 'MPI Duplicate Candidate Flagged',
    desc: 'Matched Patient Michael Vance with St. Mark MRN-88412 (94.8% confidence).',
    type: 'patient'
  }
];

export const AdminDashboardView: React.FC = () => {
  const navigate = useNavigate();
  const { data: hospitals } = useHospitals();
  const { data: doctors } = useDoctors();
  const { data: patients } = usePatients();
  const { data: connectors } = useIntegrationConnectors();
  const { data: labOrders } = useLabOrders();
  const { data: documents } = useMedicalDocuments();
  const { data: appointmentsData } = useAppointments();
  const { data: prescriptions } = usePrescriptions();

  const appointments = appointmentsData?.items ?? [];
  const totalPatients = patients?.length || 0;
  const totalDoctors = doctors?.length || 0;
  const totalHospitals = hospitals?.length || 0;
  const totalAppointments = appointments.length;
  const totalLabOrders = labOrders?.length || 0;
  const criticalLabs = labOrders ? labOrders.filter(l => l.isCritical).length : 0;
  const totalPrescriptions = prescriptions?.length || 0;
  const totalDocuments = documents?.length || 0;

  return (
    <div className="space-y-8 animate-in fade-in duration-200">
      {/* Top Banner Header */}
      <div className="p-6 md:p-8 rounded-3xl bg-gradient-to-r from-blue-700 via-indigo-700 to-slate-900 text-white shadow-xl relative overflow-hidden flex flex-col md:flex-row items-start md:items-center justify-between gap-6">
        <div className="relative z-10 max-w-2xl space-y-2">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-white/10 backdrop-blur-md border border-white/20 text-xs font-semibold">
            <span className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse" />
            <span>Centralized Real-Time Clinical Telemetry Active</span>
          </div>
          <h1 className="text-2xl md:text-3xl font-extrabold tracking-tight">
            Enterprise Interoperability Command Center
          </h1>
          <p className="text-sm text-blue-100/90 leading-relaxed">
            Federated Master Patient Index (MPI), multi-hospital HL7/FHIR connectors, and real-time clinical telemetry.
          </p>
        </div>

        {/* Header Action Buttons */}
        <div className="relative z-10 flex flex-wrap items-center gap-3 shrink-0">
          <button
            onClick={() => navigate('/hospitals')}
            className="flex items-center gap-2 px-4 py-2.5 rounded-2xl bg-white/10 hover:bg-white/20 backdrop-blur-md border border-white/20 font-semibold text-xs transition-all active:scale-95"
          >
            <Building2 className="w-4 h-4" />
            <span>Manage Hospitals</span>
          </button>
          <button
            onClick={() => navigate('/security')}
            className="flex items-center gap-2 px-4 py-2.5 rounded-2xl bg-white text-blue-900 font-bold text-xs hover:bg-blue-50 transition-all shadow-lg shadow-black/10 hover:shadow-xl active:scale-95"
          >
            <ShieldCheck className="w-4 h-4" />
            <span>Security & RBAC</span>
          </button>
        </div>
      </div>

      {/* KPI Stat Cards (8 Items) */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
        <StatCard
          title="Total Registered Patients"
          value={totalPatients}
          subtitle="Federated Master Index"
          icon={Users}
          color="blue"
        />
        <StatCard
          title="Active Doctors"
          value={totalDoctors}
          subtitle="Across network facilities"
          icon={Stethoscope}
          color="indigo"
        />
        <StatCard
          title="Connected Hospitals"
          value={totalHospitals}
          subtitle="Health system nodes"
          icon={Building2}
          color="purple"
        />
        <StatCard
          title="Total Appointments"
          value={totalAppointments}
          subtitle="Federated schedule bookings"
          icon={Calendar}
          color="emerald"
        />
        <StatCard
          title="Laboratory Orders"
          value={totalLabOrders}
          subtitle="Orders & active tests"
          icon={TestTube2}
          color="amber"
        />
        <StatCard
          title="Critical Lab Alerts"
          value={criticalLabs}
          subtitle="Immediate notification"
          icon={AlertTriangle}
          color="rose"
        />
        <StatCard
          title="Active Prescriptions"
          value={totalPrescriptions}
          subtitle="Regimens issued"
          icon={Pill}
          color="blue"
        />
        <StatCard
          title="Medical Documents"
          value={totalDocuments}
          subtitle="Clinical documents & notes"
          icon={FileSearch}
          color="indigo"
        />
      </div>

      {/* Charts Section: 2 Columns */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Patient Volume Trend (7 cols) */}
        <div className="lg:col-span-7 p-6 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <h3 className="text-base font-bold text-slate-900 dark:text-white">Patient Intake & Federation Growth</h3>
              <p className="text-xs text-slate-500 dark:text-slate-400">Total MPI records synced across all hospital nodes</p>
            </div>
            <span className="text-xs font-semibold px-2.5 py-1 rounded-full bg-blue-50 dark:bg-blue-950 text-blue-600 dark:text-blue-400">
              +14.2% MoM
            </span>
          </div>

          <div className="h-64 pt-2">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={patientGrowthData} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
                <defs>
                  <linearGradient id="patientGrowthGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#3b82f6" stopOpacity={0.4} />
                    <stop offset="95%" stopColor="#3b82f6" stopOpacity={0.0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#f1f5f9" />
                <XAxis dataKey="month" stroke="#94a3b8" fontSize={11} tickLine={false} axisLine={false} />
                <YAxis stroke="#94a3b8" fontSize={11} tickLine={false} axisLine={false} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#0f172a',
                    borderRadius: '12px',
                    border: 'none',
                    color: '#fff',
                    fontSize: '12px'
                  }}
                />
                <Area type="monotone" dataKey="count" stroke="#3b82f6" strokeWidth={3} fillOpacity={1} fill="url(#patientGrowthGrad)" />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Appointment Status Trends (5 cols) */}
        <div className="lg:col-span-5 p-6 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <h3 className="text-base font-bold text-slate-900 dark:text-white">Consultation Throughput</h3>
              <p className="text-xs text-slate-500 dark:text-slate-400">Scheduled vs Completed Consultations</p>
            </div>
          </div>

          <div className="h-64 pt-2">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={appointmentTrendsData} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#f1f5f9" />
                <XAxis dataKey="day" stroke="#94a3b8" fontSize={11} tickLine={false} axisLine={false} />
                <YAxis stroke="#94a3b8" fontSize={11} tickLine={false} axisLine={false} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#0f172a',
                    borderRadius: '12px',
                    border: 'none',
                    color: '#fff',
                    fontSize: '12px'
                  }}
                />
                <Bar dataKey="scheduled" name="Scheduled" fill="#e2e8f0" radius={[4, 4, 0, 0]} />
                <Bar dataKey="completed" name="Completed" fill="#3b82f6" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Hospital Breakdown & Interoperability Feed */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Hospital Bed & Patient Distribution (6 cols) */}
        <div className="lg:col-span-6 p-6 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="text-base font-bold text-slate-900 dark:text-white">Hospital Node Bed Occupancy</h3>
            <span className="text-xs text-slate-400">Active Facilities</span>
          </div>

          <div className="h-60 pt-2">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={hospitalStatsData} layout="vertical" margin={{ top: 5, right: 20, left: 20, bottom: 5 }}>
                <CartesianGrid strokeDasharray="3 3" horizontal={false} stroke="#f1f5f9" />
                <XAxis type="number" stroke="#94a3b8" fontSize={11} tickLine={false} axisLine={false} />
                <YAxis dataKey="name" type="category" stroke="#94a3b8" fontSize={11} tickLine={false} axisLine={false} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#0f172a',
                    borderRadius: '12px',
                    border: 'none',
                    color: '#fff',
                    fontSize: '12px'
                  }}
                />
                <Bar dataKey="beds" name="Total Beds" fill="#cbd5e1" radius={[0, 4, 4, 0]} />
                <Bar dataKey="patients" name="Admitted Patients" fill="#6366f1" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Integration Connector Status (6 cols) */}
        <div className="lg:col-span-6 p-6 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <h3 className="text-base font-bold text-slate-900 dark:text-white">HL7 & FHIR Integration Gateway</h3>
              <p className="text-xs text-slate-500 dark:text-slate-400">Live connector health and ingestion throughput</p>
            </div>
            <button
              onClick={() => navigate('/integration')}
              className="text-xs font-semibold text-blue-600 dark:text-blue-400 hover:underline flex items-center gap-1"
            >
              <span>Manage</span>
              <ArrowRight className="w-3.5 h-3.5" />
            </button>
          </div>

          <div className="space-y-3">
            {connectors?.map(conn => (
              <div
                key={conn.id}
                className="p-3.5 rounded-2xl bg-slate-50 dark:bg-slate-800/60 border border-slate-200/70 dark:border-slate-700/60 flex items-center justify-between"
              >
                <div className="flex items-center gap-3">
                  <div className="p-2 rounded-xl bg-white dark:bg-slate-900 shadow-2xs">
                    <Network className="w-4 h-4 text-blue-600 dark:text-blue-400" />
                  </div>
                  <div>
                    <h5 className="text-xs font-bold text-slate-900 dark:text-white leading-tight">
                      {conn.hospitalName}
                    </h5>
                    <p className="text-[11px] text-slate-500 dark:text-slate-400">
                      {conn.type} • {conn.recordsImported.toLocaleString()} records
                    </p>
                  </div>
                </div>

                <Badge
                  variant={
                    conn.status === 'Active'
                      ? 'success'
                      : conn.status === 'Syncing'
                      ? 'info'
                      : 'warning'
                  }
                  size="sm"
                >
                  {conn.status}
                </Badge>
              </div>
            ))}
          </div>

          <div className="pt-2 border-t border-slate-100 dark:border-slate-800 flex items-center justify-between text-xs text-slate-500">
            <span>Overall System Health: <strong className="text-emerald-600 dark:text-emerald-400 font-bold">98.9%</strong></span>
            <span>Active Connectors: <strong>{connectors?.length || 0} nodes</strong></span>
          </div>
        </div>
      </div>

      {/* Bottom Section: Recent Activity Timeline & Quick Recent Patients */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Activity Timeline (6 cols) */}
        <div className="lg:col-span-6 p-6 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="text-base font-bold text-slate-900 dark:text-white">Recent System Activity</h3>
            <span className="text-xs text-slate-400">Live Audit Feed</span>
          </div>

          <div className="space-y-4 relative before:absolute before:left-3 before:top-3 before:bottom-3 before:w-0.5 before:bg-slate-200 dark:before:bg-slate-800">
            {timelineEvents.map(event => (
              <div key={event.id} className="relative pl-8 flex flex-col gap-0.5">
                <span className="absolute left-1.5 top-1.5 w-3 h-3 rounded-full bg-blue-600 ring-4 ring-white dark:ring-slate-900" />
                <div className="flex items-center justify-between">
                  <h5 className="text-xs font-bold text-slate-900 dark:text-white">{event.title}</h5>
                  <span className="text-[10px] text-slate-400">{event.time}</span>
                </div>
                <p className="text-xs text-slate-500 dark:text-slate-400">{event.desc}</p>
              </div>
            ))}
          </div>
        </div>

        {/* Recent Patients List (6 cols) */}
        <div className="lg:col-span-6 p-6 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="text-base font-bold text-slate-900 dark:text-white">Recent MPI Registrations</h3>
            <button
              onClick={() => navigate('/patients')}
              className="text-xs font-bold text-blue-600 dark:text-blue-400 hover:underline"
            >
              View All Patients
            </button>
          </div>

          <div className="space-y-3">
            {patients?.slice(0, 3).map(pat => (
              <div
                key={pat.id}
                onClick={() => navigate(`/patients?id=${pat.id}`)}
                className="p-3.5 rounded-2xl bg-slate-50 dark:bg-slate-800/60 border border-slate-200/70 dark:border-slate-700/60 flex items-center justify-between cursor-pointer hover:bg-blue-50/50 dark:hover:bg-blue-950/40 transition-colors"
              >
                <div>
                  <div className="flex items-center gap-2">
                    <span className="text-xs font-bold text-slate-900 dark:text-white">{pat.name}</span>
                    <span className="text-[10px] font-mono px-1.5 py-0.5 rounded bg-slate-200 dark:bg-slate-700 text-slate-700 dark:text-slate-300">
                      {pat.mrn}
                    </span>
                  </div>
                  <p className="text-[11px] text-slate-500 dark:text-slate-400 mt-0.5">
                    {pat.gender}, {pat.age} yrs • {pat.insuranceProvider}
                  </p>
                </div>

                <Badge variant={pat.isMergeCandidate ? 'warning' : 'success'} size="sm">
                  {pat.isMergeCandidate ? 'MPI Merge Candidate' : 'Verified'}
                </Badge>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};
