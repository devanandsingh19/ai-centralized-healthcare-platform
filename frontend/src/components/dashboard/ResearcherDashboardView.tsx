import React from 'react';
import { useNavigate } from 'react-router-dom';
import {
  DatabaseZap,
  ShieldCheck,
  Download,
  Filter,
  FileSpreadsheet,
  Activity,
  Layers,
  ArrowRight,
  ClipboardList,
  CheckCircle2,
  Lock
} from 'lucide-react';
import {
  ResponsiveContainer,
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
import { useAuth } from '../../context/AuthContext';
import { useAuditLogs } from '../../services/api';
import { StatCard } from '../common/StatCard';
import { Badge } from '../common/Badge';

const ageDistributionData = [
  { group: '18-29', count: 48 },
  { group: '30-44', count: 85 },
  { group: '45-59', count: 120 },
  { group: '60-74', count: 165 },
  { group: '75+', count: 92 }
];

const diseasePrevalenceData = [
  { name: 'Cardiovascular (I10-I25)', value: 42, color: '#3b82f6' },
  { name: 'Endocrine/Diabetes (E11)', value: 38, color: '#8b5cf6' },
  { name: 'Respiratory (J44-J45)', value: 25, color: '#10b981' },
  { name: 'Renal (N18)', value: 18, color: '#f59e0b' }
];

export const ResearcherDashboardView: React.FC = () => {
  const navigate = useNavigate();
  const { user } = useAuth();
  const { data: auditLogs } = useAuditLogs();

  return (
    <div className="space-y-8 animate-in fade-in duration-200">
      {/* Research Welcome Banner */}
      <div className="p-6 md:p-8 rounded-3xl bg-gradient-to-r from-amber-700 via-orange-800 to-slate-900 text-white shadow-xl relative overflow-hidden flex flex-col md:flex-row items-start md:items-center justify-between gap-6">
        <div className="relative z-10 max-w-2xl space-y-2">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-white/10 backdrop-blur-md border border-white/20 text-xs font-semibold">
            <Lock className="w-4 h-4 text-amber-300" />
            <span>HIPAA § 164.514(b) Safe Harbor De-Identification Pipeline</span>
          </div>
          <h1 className="text-2xl md:text-3xl font-extrabold tracking-tight">
            Clinical Research & Epidemiology Workspace
          </h1>
          <p className="text-sm text-amber-100/90 leading-relaxed">
            Welcome, {user?.name || 'Research Fellow'}. Explore pseudonymized clinical datasets, execute Safe Harbor cohort filters, and export research variables without accessing direct patient identifiers.
          </p>
          <div className="flex flex-wrap items-center gap-4 pt-1 text-xs text-amber-200">
            <span>Access Mode: <strong>De-Identified Variables Only</strong></span>
            <span>•</span>
            <span>PII Redaction: <strong>18 Direct Identifiers Masked</strong></span>
          </div>
        </div>

        {/* Action Button */}
        <div className="relative z-10 flex flex-wrap items-center gap-3 shrink-0">
          <button
            onClick={() => navigate('/research')}
            className="flex items-center gap-2 px-5 py-3 rounded-2xl bg-white text-amber-900 font-bold text-sm hover:bg-amber-50 transition-all shadow-lg shadow-black/10 hover:shadow-xl active:scale-95"
          >
            <Filter className="w-4 h-4" />
            <span>Open Cohort Query Builder</span>
          </button>
        </div>
      </div>

      {/* Quick Metrics */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
        <StatCard
          title="De-Identified Records"
          value="510+"
          subtitle="Pseudonymized patient profiles"
          icon={DatabaseZap}
          color="amber"
        />
        <StatCard
          title="Clinical Variables"
          value="42"
          subtitle="ICD-10, Labs, Meds, Vitals"
          icon={Layers}
          color="blue"
        />
        <StatCard
          title="Anonymization Status"
          value="100%"
          subtitle="Zero raw PII exposed"
          icon={ShieldCheck}
          color="emerald"
        />
        <StatCard
          title="Data Export Formats"
          value="CSV / JSON"
          subtitle="Safe Harbor compliant"
          icon={FileSpreadsheet}
          color="purple"
        />
      </div>

      {/* Main Charts & Analytics */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-8">
        {/* Left: Cohort Demographics & Query Builder Card */}
        <div className="lg:col-span-8 space-y-8">
          {/* Query Builder Entry Card */}
          <div className="p-6 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200/80 dark:border-slate-800/80 shadow-xs">
            <div className="flex items-center justify-between mb-4">
              <div>
                <h3 className="text-base font-bold text-slate-900 dark:text-white">
                  Safe Harbor Cohort Explorer
                </h3>
                <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
                  Filter by age band, gender, disease code, and clinical parameters
                </p>
              </div>
              <button
                onClick={() => navigate('/research')}
                className="text-xs font-semibold text-amber-600 dark:text-amber-400 hover:underline flex items-center gap-1"
              >
                <span>Full Tool</span>
                <ArrowRight className="w-3.5 h-3.5" />
              </button>
            </div>

            <div className="p-5 rounded-2xl bg-amber-50/60 dark:bg-amber-950/30 border border-amber-200/60 dark:border-amber-800/40 space-y-4">
              <div className="flex items-start gap-3">
                <CheckCircle2 className="w-5 h-5 text-amber-600 dark:text-amber-400 shrink-0 mt-0.5" />
                <div className="text-xs text-slate-700 dark:text-slate-300 space-y-1">
                  <p className="font-bold text-slate-900 dark:text-white">Research Data Governance Policy Active</p>
                  <p className="text-slate-600 dark:text-slate-400">
                    Patient names, telephone numbers, emails, residential addresses, and MRNs are strictly excluded from all research SQL projections. Only synthetic pseudonymous hashes and clinical features are returned.
                  </p>
                </div>
              </div>
              <div className="flex flex-wrap gap-2 pt-1">
                <button
                  onClick={() => navigate('/research')}
                  className="px-4 py-2 rounded-xl bg-amber-600 hover:bg-amber-700 text-white font-bold text-xs shadow-xs transition-colors"
                >
                  Configure Cohort Filter
                </button>
                <button
                  onClick={() => navigate('/audit-logs')}
                  className="px-4 py-2 rounded-xl border border-slate-300 dark:border-slate-700 hover:bg-white dark:hover:bg-slate-800 text-slate-700 dark:text-slate-200 text-xs font-semibold transition-colors"
                >
                  Review Export Audit Trail
                </button>
              </div>
            </div>
          </div>

          {/* Age Distribution Chart */}
          <div className="p-6 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200/80 dark:border-slate-800/80 shadow-xs">
            <h3 className="text-base font-bold text-slate-900 dark:text-white mb-1">
              Cohort Age Group Distribution
            </h3>
            <p className="text-xs text-slate-500 dark:text-slate-400 mb-6">
              De-identified age cohort clustering (aggregated bands)
            </p>
            <div className="h-64 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={ageDistributionData} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#334155" opacity={0.15} />
                  <XAxis dataKey="group" tick={{ fontSize: 11 }} />
                  <YAxis tick={{ fontSize: 11 }} />
                  <Tooltip
                    contentStyle={{ borderRadius: '12px', fontSize: '12px' }}
                    formatter={(val: any) => [`${val} patients`, 'Cohort Size']}
                  />
                  <Bar dataKey="count" fill="#f59e0b" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>

        {/* Right Column: Disease Prevalence & Compliance */}
        <div className="lg:col-span-4 space-y-6">
          {/* Prevalence Card */}
          <div className="p-6 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200/80 dark:border-slate-800/80 shadow-xs">
            <h3 className="text-sm font-bold text-slate-900 dark:text-white mb-1">
              Primary Disease Categories
            </h3>
            <p className="text-xs text-slate-500 dark:text-slate-400 mb-4">
              ICD-10 clinical diagnosis distribution
            </p>
            <div className="space-y-3">
              {diseasePrevalenceData.map((d) => (
                <div key={d.name} className="flex items-center justify-between text-xs">
                  <div className="flex items-center gap-2">
                    <span className="w-2.5 h-2.5 rounded-full shrink-0" style={{ backgroundColor: d.color }} />
                    <span className="font-medium text-slate-700 dark:text-slate-300">{d.name}</span>
                  </div>
                  <span className="font-bold text-slate-900 dark:text-white">{d.value}%</span>
                </div>
              ))}
            </div>
          </div>

          {/* Compliance Checklist Card */}
          <div className="p-6 rounded-3xl bg-slate-900 text-white shadow-xl space-y-4">
            <div className="flex items-center gap-2 text-amber-400">
              <ShieldCheck className="w-5 h-5" />
              <h4 className="text-xs font-bold uppercase tracking-wider">Research Access Rules</h4>
            </div>
            <div className="space-y-2 text-xs text-slate-300">
              <div className="flex items-center gap-2">
                <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0" />
                <span>Zero clinical identity disclosures</span>
              </div>
              <div className="flex items-center gap-2">
                <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0" />
                <span>Appointments and clinical charts blocked</span>
              </div>
              <div className="flex items-center gap-2">
                <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0" />
                <span>All CSV/JSON exports logged in audit index</span>
              </div>
            </div>
            <div className="pt-2 border-t border-slate-800 text-[11px] text-slate-400">
              IRB Protocol Approval #CH-RES-2026-09
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
