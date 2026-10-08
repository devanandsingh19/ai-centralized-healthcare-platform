import React, { useState } from 'react';
import { ShieldCheck, ShieldAlert, Key, Lock, Users, AlertTriangle, Eye, CheckCircle2, Clock } from 'lucide-react';
import { useAuditLogs, useBreakGlassEvents } from '../services/api';
import { Badge } from '../components/common/Badge';

export const Security: React.FC = () => {
  const { data: auditLogs } = useAuditLogs();
  const { data: breakGlass } = useBreakGlassEvents();

  const [activeTab, setActiveTab] = useState<'Audit Logs' | 'Break Glass' | 'Sessions & Keys' | 'Permissions'>('Audit Logs');

  return (
    <div className="space-y-8 animate-in fade-in duration-200">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold text-slate-900 dark:text-white tracking-tight">
            Security Governance & Compliance Audit
          </h1>
          <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">
            HIPAA audit trail, emergency Break Glass overrides, active sessions, API keys, and RBAC matrix.
          </p>
        </div>

        <Badge variant="success">HIPAA Compliant Audit Logged</Badge>
      </div>

      {/* Security Navigation Tabs */}
      <div className="bg-white dark:bg-slate-900 rounded-2xl border border-slate-200 dark:border-slate-800 p-1.5 flex items-center gap-2">
        {['Audit Logs', 'Break Glass', 'Sessions & Keys', 'Permissions'].map(tab => (
          <button
            key={tab}
            onClick={() => setActiveTab(tab as any)}
            className={`px-4 py-2 rounded-xl text-xs font-bold transition-all ${
              activeTab === tab
                ? 'bg-blue-600 text-white shadow-xs'
                : 'text-slate-600 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800'
            }`}
          >
            {tab}
          </button>
        ))}
      </div>

      {/* Tab 1: Audit Logs */}
      {activeTab === 'Audit Logs' && (
        <div className="p-6 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 space-y-4 shadow-xs">
          <h3 className="text-base font-bold text-slate-900 dark:text-white">HIPAA Access & Audit Logs</h3>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-200 dark:border-slate-800 text-slate-400 font-bold uppercase">
                  <th className="py-3 px-4">Timestamp</th>
                  <th className="py-3 px-4">User</th>
                  <th className="py-3 px-4">Role</th>
                  <th className="py-3 px-4">Action</th>
                  <th className="py-3 px-4">Target Resource</th>
                  <th className="py-3 px-4">IP Address</th>
                  <th className="py-3 px-4">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {auditLogs?.map(log => (
                  <tr key={log.id} className="hover:bg-slate-50/50 dark:hover:bg-slate-800/50">
                    <td className="py-3.5 px-4 font-mono text-slate-500">{log.timestamp}</td>
                    <td className="py-3.5 px-4 font-bold text-slate-900 dark:text-white">{log.userName}</td>
                    <td className="py-3.5 px-4 text-slate-600 dark:text-slate-400">{log.userRole}</td>
                    <td className="py-3.5 px-4 font-mono font-bold text-blue-600 dark:text-blue-400">{log.action}</td>
                    <td className="py-3.5 px-4 font-medium text-slate-800 dark:text-slate-200">{log.resource}</td>
                    <td className="py-3.5 px-4 font-mono text-slate-500">{log.ipAddress}</td>
                    <td className="py-3.5 px-4">
                      <Badge variant={log.status === 'SUCCESS' ? 'success' : log.status === 'WARNING' ? 'warning' : 'danger'}>
                        {log.status}
                      </Badge>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Tab 2: Break Glass */}
      {activeTab === 'Break Glass' && (
        <div className="space-y-4">
          <div className="p-5 rounded-3xl bg-amber-50 dark:bg-amber-950/60 border border-amber-200 dark:border-amber-800 flex items-center gap-3">
            <ShieldAlert className="w-6 h-6 text-amber-600 shrink-0" />
            <p className="text-xs text-amber-900 dark:text-amber-200 leading-relaxed font-semibold">
              Emergency Break Glass events allow attending physicians to bypass standard permission boundaries for emergency patient care. Every event triggers mandatory supervisor review.
            </p>
          </div>

          <div className="p-6 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 space-y-4 shadow-xs">
            <h3 className="text-base font-bold text-slate-900 dark:text-white">Logged Break Glass Overrides</h3>
            <div className="space-y-3">
              {breakGlass?.map(bg => (
                <div key={bg.id} className="p-4 rounded-2xl bg-slate-50 dark:bg-slate-800 border border-slate-200/80 dark:border-slate-700/80 flex items-start justify-between">
                  <div className="space-y-1">
                    <div className="flex items-center gap-2">
                      <h4 className="text-xs font-bold text-slate-900 dark:text-white">{bg.doctorName}</h4>
                      <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-slate-200 dark:bg-slate-700 font-bold">
                        Target: {bg.patientName} ({bg.patientMrn})
                      </span>
                    </div>
                    <p className="text-xs text-slate-700 dark:text-slate-300 font-medium">{bg.reason}</p>
                    <p className="text-[10px] text-slate-400">Timestamp: {bg.timestamp} • Approved by: {bg.approvedBy}</p>
                  </div>

                  <Badge variant={bg.status === 'ACTIVE' ? 'warning' : 'success'} size="sm">
                    {bg.status}
                  </Badge>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Tab 3: Sessions & Keys */}
      {activeTab === 'Sessions & Keys' && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <div className="p-6 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 space-y-4 shadow-xs">
            <h3 className="text-base font-bold text-slate-900 dark:text-white">Active System Sessions</h3>
            <div className="p-4 rounded-2xl bg-slate-50 dark:bg-slate-800 flex items-center justify-between text-xs">
              <div>
                <h4 className="font-bold text-slate-900 dark:text-white">Dr. Alexandra Vance (You)</h4>
                <p className="text-slate-500 mt-0.5">Role: CMIO & Admin • IP: 192.168.1.104</p>
              </div>
              <Badge variant="success" size="sm">Current Session</Badge>
            </div>
          </div>

          <div className="p-6 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 space-y-4 shadow-xs">
            <h3 className="text-base font-bold text-slate-900 dark:text-white">API Keys & Tokens</h3>
            <div className="p-4 rounded-2xl bg-slate-50 dark:bg-slate-800 flex items-center justify-between text-xs">
              <div>
                <h4 className="font-mono font-bold text-slate-900 dark:text-white">demo_api_key_********</h4>
                <p className="text-slate-500 mt-0.5">Expires: 2027-12-31 • Role-scoped synthetic token</p>
              </div>
              <Badge variant="info" size="sm">Active (Masked)</Badge>
            </div>
          </div>
        </div>
      )}

      {/* Tab 4: Permissions */}
      {activeTab === 'Permissions' && (
        <div className="p-6 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 space-y-4 shadow-xs">
          <h3 className="text-base font-bold text-slate-900 dark:text-white">Role Permission Matrix (RBAC)</h3>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-200 dark:border-slate-800 text-slate-400 font-bold uppercase">
                  <th className="py-3 px-4">Role</th>
                  <th className="py-3 px-4">View Patient Record</th>
                  <th className="py-3 px-4">Write SOAP Notes</th>
                  <th className="py-3 px-4">Integration Admin</th>
                  <th className="py-3 px-4">Break Glass Override</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                <tr className="hover:bg-slate-50/50 dark:hover:bg-slate-800/50">
                  <td className="py-3 px-4 font-bold text-slate-900 dark:text-white">Administrator</td>
                  <td className="py-3 px-4 text-emerald-500 font-bold">✓ Allowed</td>
                  <td className="py-3 px-4 text-emerald-500 font-bold">✓ Allowed</td>
                  <td className="py-3 px-4 text-emerald-500 font-bold">✓ Allowed</td>
                  <td className="py-3 px-4 text-emerald-500 font-bold">✓ Allowed</td>
                </tr>
                <tr className="hover:bg-slate-50/50 dark:hover:bg-slate-800/50">
                  <td className="py-3 px-4 font-bold text-slate-900 dark:text-white">Attending Physician</td>
                  <td className="py-3 px-4 text-emerald-500 font-bold">✓ Allowed</td>
                  <td className="py-3 px-4 text-emerald-500 font-bold">✓ Allowed</td>
                  <td className="py-3 px-4 text-rose-500 font-bold">✗ Denied</td>
                  <td className="py-3 px-4 text-amber-500 font-bold">⚠️ Break Glass Only</td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
};
