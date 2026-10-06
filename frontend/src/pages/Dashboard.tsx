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
  RefreshCw,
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
import { StatCard } from '../components/common/StatCard';
import { Badge } from '../components/common/Badge';
import {
  useHospitals,
  useDoctors,
  usePatients,
  useIntegrationConnectors,
  useLabOrders,
  useMedicalDocuments
} from '../services/api';

// Chart Data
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
  { name: 'Mayo Node', beds: 480, patients: 389 },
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

export const Dashboard: React.FC = () => {
  const navigate = useNavigate();
  const { data: hospitals } = useHospitals();
  const { data: doctors } = useDoctors();
  const { data: patients } = usePatients();
  const { data: connectors } = useIntegrationConnectors();
  const { data: labOrders } = useLabOrders();
  const { data: documents } = useMedicalDocuments();

  const totalPatients = patients ? patients.length : 1420;
  const criticalLabs = labOrders ? labOrders.filter(l => l.isCritical).length : 1;

  return (
    <div className="space-y-8 animate-in fade-in duration-200">
      {/* Top Banner Header */}
      <div className="p-6 md:p-8 rounded-3xl bg-gradient-to-r from-blue-700 via-indigo-700 to-slate-900 text-white shadow-xl relative overflow-hidden flex flex-col md:flex-row items-start md:items-center justify-between gap-6">
        <div className="relative z-10 max-w-2xl space-y-2">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-white/10 backdrop-blur-md border border-white/20 text-xs font-semibold">
            <span className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse" />
            <span>Sprint 6 Live Review Readiness Active</span>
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
            onClick={() => navigate('/integration')}
            className="px-4 py-2.5 rounded-xl bg-white text-blue-900 font-bold text-xs shadow-md hover:bg-blue-50 transition-colors flex items-center gap-2"
          >
            <Network className="w-4 h-4 text-blue-600" />
            <span>Integration Engine</span>
          </button>
          <button
            onClick={() => navigate('/patients')}
            className="px-4 py-2.5 rounded-xl bg-blue-600/80 hover:bg-blue-600 border border-white/20 text-white font-bold text-xs shadow-md transition-colors flex items-center gap-2"
          >
            <Users className="w-4 h-4" />
            <span>Master Patient Index</span>
          </button>
        </div>
      </div>

      {/* Enterprise Stat Cards Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard
          title="Hospital Nodes"
          value={hospitals ? hospitals.length : 12}
          subtitle="4 Connected • 8 Pending"
          change="+2 Nodes"
          isPositive={true}
          icon={Building2}
          onClick={() => navigate('/hospitals')}
        />
        <StatCard
          title="Medical Staff"
          value={doctors ? doctors.length * 20 : 84}
          subtitle="Active On-Duty Physicians"
          change="+12 Active"
          isPositive={true}
          icon={Stethoscope}
          iconBgColor="bg-indigo-50 dark:bg-indigo-950/80"
          iconTextColor="text-indigo-600 dark:text-indigo-400"
          onClick={() => navigate('/doctors')}
        />
        <StatCard
          title="Global Patient Index"
          value={totalPatients.toLocaleString()}
          subtitle="Cross-hospital MPI records"
          change="+14.2%"
          isPositive={true}
          icon={Users}
          iconBgColor="bg-emerald-50 dark:bg-emerald-950/80"
          iconTextColor="text-emerald-600 dark:text-emerald-400"
          onClick={() => navigate('/patients')}
        />
        <StatCard
          title="Today's Appointments"
          value={38}
          subtitle="94% On-time Completion"
          change="+8 Today"
          isPositive={true}
          icon={Calendar}
          iconBgColor="bg-purple-50 dark:bg-purple-950/80"
          iconTextColor="text-purple-600 dark:text-purple-400"
          onClick={() => navigate('/appointments')}
        />
      </div>

      {/* Secondary Quick Metric Badges */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <div
          onClick={() => navigate('/laboratory')}
          className="p-5 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 flex items-center justify-between cursor-pointer hover:border-purple-300 transition-all"
        >
          <div className="flex items-center gap-3">
            <div className="p-3 rounded-xl bg-purple-100 dark:bg-purple-950 text-purple-600 dark:text-purple-400">
              <TestTube2 className="w-5 h-5" />
            </div>
            <div>
              <p className="text-xs font-bold text-slate-500 dark:text-slate-400">Pending Lab Reports</p>
              <h4 className="text-xl font-bold text-slate-900 dark:text-white">14 Orders</h4>
            </div>
          </div>
          <Badge variant={criticalLabs > 0 ? 'danger' : 'neutral'} pulse={criticalLabs > 0}>
            {criticalLabs} Critical
          </Badge>
        </div>

        <div
          onClick={() => navigate('/prescriptions')}
          className="p-5 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 flex items-center justify-between cursor-pointer hover:border-blue-300 transition-all"
        >
          <div className="flex items-center gap-3">
            <div className="p-3 rounded-xl bg-blue-100 dark:bg-blue-950 text-blue-600 dark:text-blue-400">
              <Pill className="w-5 h-5" />
            </div>
            <div>
              <p className="text-xs font-bold text-slate-500 dark:text-slate-400">Pending Prescriptions</p>
              <h4 className="text-xl font-bold text-slate-900 dark:text-white">9 Refills</h4>
            </div>
          </div>
          <Badge variant="info">Active Queue</Badge>
        </div>

        <div
          onClick={() => navigate('/medical-documents')}
          className="p-5 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 flex items-center justify-between cursor-pointer hover:border-amber-300 transition-all"
        >
          <div className="flex items-center gap-3">
            <div className="p-3 rounded-xl bg-amber-100 dark:bg-amber-950 text-amber-600 dark:text-amber-400">
              <FileSearch className="w-5 h-5" />
            </div>
            <div>
              <p className="text-xs font-bold text-slate-500 dark:text-slate-400">Pending OCR Documents</p>
              <h4 className="text-xl font-bold text-slate-900 dark:text-white">7 Files</h4>
            </div>
          </div>
          <Badge variant="warning">Sprint 7 Prep</Badge>
        </div>
      </div>

      {/* Main Charts Row */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Patient Growth Trend (8 cols) */}
        <div className="lg:col-span-8 p-6 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <h3 className="text-base font-bold text-slate-900 dark:text-white">Master Patient Growth Trend</h3>
              <p className="text-xs text-slate-500 dark:text-slate-400">MPI registration vs cross-node sync</p>
            </div>
            <span className="text-xs font-semibold px-2.5 py-1 rounded-full bg-blue-50 dark:bg-blue-950 text-blue-600 dark:text-blue-400 border border-blue-200 dark:border-blue-800">
              2026 Telemetry
            </span>
          </div>

          <div className="h-72 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={patientGrowthData} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
                <defs>
                  <linearGradient id="colorGrowth" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#3b82f6" stopOpacity={0.4} />
                    <stop offset="95%" stopColor="#3b82f6" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#e2e8f0" opacity={0.5} />
                <XAxis dataKey="month" tickLine={false} axisLine={false} tick={{ fontSize: 12, fill: '#94a3b8' }} />
                <YAxis tickLine={false} axisLine={false} tick={{ fontSize: 12, fill: '#94a3b8' }} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#0f172a',
                    borderColor: '#334155',
                    borderRadius: '12px',
                    color: '#fff',
                    fontSize: '12px'
                  }}
                />
                <Area type="monotone" dataKey="count" stroke="#3b82f6" strokeWidth={3} fillOpacity={1} fill="url(#colorGrowth)" />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Lab Order Category Distribution (4 cols) */}
        <div className="lg:col-span-4 p-6 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs space-y-4">
          <div>
            <h3 className="text-base font-bold text-slate-900 dark:text-white">Lab Order Breakdown</h3>
            <p className="text-xs text-slate-500 dark:text-slate-400">Distribution across pathology labs</p>
          </div>

          <div className="h-56 w-full relative">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={labDistributionData}
                  cx="50%"
                  cy="50%"
                  innerRadius={55}
                  outerRadius={80}
                  paddingAngle={5}
                  dataKey="value"
                >
                  {labDistributionData.map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={entry.color} />
                  ))}
                </Pie>
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#0f172a',
                    borderRadius: '12px',
                    color: '#fff',
                    fontSize: '12px'
                  }}
                />
              </PieChart>
            </ResponsiveContainer>
          </div>

          <div className="grid grid-cols-2 gap-2 text-xs">
            {labDistributionData.map(item => (
              <div key={item.name} className="flex items-center gap-2">
                <span className="w-2.5 h-2.5 rounded-full" style={{ backgroundColor: item.color }} />
                <span className="text-slate-600 dark:text-slate-300 font-medium truncate">{item.name}</span>
                <span className="font-bold text-slate-900 dark:text-white ml-auto">{item.value}%</span>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Appointment Trends & Integration Status Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Appointment Trends Bar Chart (7 cols) */}
        <div className="lg:col-span-7 p-6 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <h3 className="text-base font-bold text-slate-900 dark:text-white">Weekly Appointment Trends</h3>
              <p className="text-xs text-slate-500 dark:text-slate-400">Completed vs Scheduled visits</p>
            </div>
            <Badge variant="info">This Week</Badge>
          </div>

          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={appointmentTrendsData} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#e2e8f0" opacity={0.5} />
                <XAxis dataKey="day" tickLine={false} axisLine={false} tick={{ fontSize: 12, fill: '#94a3b8' }} />
                <YAxis tickLine={false} axisLine={false} tick={{ fontSize: 12, fill: '#94a3b8' }} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#0f172a',
                    borderRadius: '12px',
                    color: '#fff',
                    fontSize: '12px'
                  }}
                />
                <Bar dataKey="completed" fill="#3b82f6" radius={[6, 6, 0, 0]} name="Completed" />
                <Bar dataKey="scheduled" fill="#cbd5e1" radius={[6, 6, 0, 0]} name="Scheduled" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Integration Connector Status Highlight (5 cols) */}
        <div className="lg:col-span-5 p-6 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs space-y-4 flex flex-col justify-between">
          <div className="flex items-center justify-between">
            <div>
              <h3 className="text-base font-bold text-slate-900 dark:text-white">Integration Connector Telemetry</h3>
              <p className="text-xs text-slate-500 dark:text-slate-400">Live HL7/FHIR stream health</p>
            </div>
            <button
              onClick={() => navigate('/integration')}
              className="text-xs font-bold text-blue-600 dark:text-blue-400 hover:underline flex items-center gap-1"
            >
              <span>Manage Engine</span>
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
            <span>Retry Queue: <strong>15 items</strong></span>
          </div>
        </div>
      </div>

      {/* Bottom Section: Recent Activity Timeline & Quick Recent Patients */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Activity Timeline (6 cols) */}
        <div className="lg:col-span-6 p-6 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="text-base font-bold text-slate-900 dark:text-white">Recent System Activity</h3>
            <span className="text-xs text-slate-400">Live Feed</span>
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
