import React, { useState } from 'react';
import { TestTube2, AlertTriangle, Plus, Search, Filter, CheckCircle2, TrendingUp } from 'lucide-react';
import { ResponsiveContainer, LineChart, Line, XAxis, YAxis, Tooltip, CartesianGrid } from 'recharts';
import { useLabOrders } from '../services/api';
import { Badge } from '../components/common/Badge';

const labTrendData = [
  { date: '2026-07-10', potassium: 4.2, glucose: 108 },
  { date: '2026-07-20', potassium: 4.5, glucose: 114 },
  { date: '2026-08-01', potassium: 5.0, glucose: 110 },
  { date: '2026-08-06', potassium: 6.3, glucose: 112 }
];

export const Laboratory: React.FC = () => {
  const { data: labOrders, isLoading } = useLabOrders();
  const [filterCategory, setFilterCategory] = useState('ALL');

  const filteredOrders = (labOrders || []).filter(l => filterCategory === 'ALL' || l.category === filterCategory);

  return (
    <div className="space-y-8 animate-in fade-in duration-200">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold text-slate-900 dark:text-white tracking-tight">
            Laboratory Diagnostics & Critical Results
          </h1>
          <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">
            Pathology orders, critical result alerts, reference ranges, and trend analysis.
          </p>
        </div>

        <button className="px-4 py-2.5 rounded-xl bg-blue-600 hover:bg-blue-700 text-white font-bold text-xs shadow-md shadow-blue-500/20 transition-all flex items-center gap-2 self-start sm:self-auto">
          <Plus className="w-4 h-4" />
          <span>New Lab Requisition</span>
        </button>
      </div>

      {/* Critical Alert Banner if critical result exists */}
      <div className="p-5 rounded-3xl bg-rose-50 dark:bg-rose-950/80 border border-rose-200 dark:border-rose-800 flex items-center justify-between shadow-xs">
        <div className="flex items-center gap-3">
          <div className="p-2.5 rounded-2xl bg-rose-600 text-white animate-bounce shrink-0">
            <AlertTriangle className="w-6 h-6" />
          </div>
          <div>
            <h4 className="text-sm font-bold text-rose-900 dark:text-rose-100">CRITICAL LAB RESULT NOTIFICATION</h4>
            <p className="text-xs text-rose-700 dark:text-rose-300">
              Serum Potassium (6.3 mmol/L - Reference: 3.5-5.1) for Patient David K. Henderson (MRN-4491028).
            </p>
          </div>
        </div>
        <Badge variant="danger" pulse>Physician Notified</Badge>
      </div>

      {/* Trend Chart */}
      <div className="p-6 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 space-y-4">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="text-base font-bold text-slate-900 dark:text-white">Longitudinal Lab Trend Analysis</h3>
            <p className="text-xs text-slate-500">Serum Potassium (K+) & Fasting Glucose tracking over time</p>
          </div>
          <Badge variant="info">Patient MRN-4491028</Badge>
        </div>
        <div className="h-60 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={labTrendData}>
              <CartesianGrid strokeDasharray="3 3" vertical={false} opacity={0.3} />
              <XAxis dataKey="date" tick={{ fontSize: 11 }} />
              <YAxis tick={{ fontSize: 11 }} />
              <Tooltip contentStyle={{ backgroundColor: '#0f172a', borderRadius: '12px', color: '#fff', fontSize: '12px' }} />
              <Line type="monotone" dataKey="potassium" stroke="#ef4444" strokeWidth={3} name="Potassium (mmol/L)" />
              <Line type="monotone" dataKey="glucose" stroke="#3b82f6" strokeWidth={2} name="Glucose (mg/dL)" />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Lab Orders Table */}
      <div className="p-6 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 space-y-4 shadow-xs">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <h3 className="text-base font-bold text-slate-900 dark:text-white">Active Laboratory Orders</h3>

          <div className="flex items-center gap-2">
            {['ALL', 'Biochemistry', 'Hematology'].map(cat => (
              <button
                key={cat}
                onClick={() => setFilterCategory(cat)}
                className={`px-3 py-1 rounded-xl text-xs font-semibold ${
                  filterCategory === cat ? 'bg-blue-600 text-white' : 'bg-slate-100 dark:bg-slate-800 text-slate-600'
                }`}
              >
                {cat}
              </button>
            ))}
          </div>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-slate-200 dark:border-slate-800 text-slate-400 font-bold uppercase">
                <th className="py-3 px-4">Order #</th>
                <th className="py-3 px-4">Patient</th>
                <th className="py-3 px-4">Test Name</th>
                <th className="py-3 px-4">Result</th>
                <th className="py-3 px-4">Ref Range</th>
                <th className="py-3 px-4">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {filteredOrders.map(lab => (
                <tr key={lab.id} className="hover:bg-slate-50/50 dark:hover:bg-slate-800/50">
                  <td className="py-3.5 px-4 font-mono font-bold text-slate-900 dark:text-white">{lab.orderNumber}</td>
                  <td className="py-3.5 px-4 font-semibold text-slate-800 dark:text-slate-200">{lab.patientName}</td>
                  <td className="py-3.5 px-4 font-bold text-blue-600 dark:text-blue-400">{lab.testName}</td>
                  <td className="py-3.5 px-4 font-bold">
                    <span className={lab.isCritical ? 'text-rose-600 font-extrabold' : 'text-slate-800 dark:text-slate-200'}>
                      {lab.resultValue || 'Pending'} {lab.unit}
                    </span>
                  </td>
                  <td className="py-3.5 px-4 text-slate-500">{lab.referenceRange || 'N/A'}</td>
                  <td className="py-3.5 px-4">
                    <Badge variant={lab.isCritical ? 'danger' : lab.status === 'Completed' ? 'success' : 'info'}>
                      {lab.status}
                    </Badge>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
