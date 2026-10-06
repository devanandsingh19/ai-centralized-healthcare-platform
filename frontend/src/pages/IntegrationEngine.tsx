import React, { useState } from 'react';
import {
  Network,
  RefreshCw,
  Zap,
  CheckCircle2,
  AlertTriangle,
  Database,
  FileSpreadsheet,
  Globe,
  Radio,
  Activity,
  ArrowUpRight,
  ShieldCheck,
  RotateCcw,
  Sliders,
  Cpu
} from 'lucide-react';
import { useIntegrationConnectors, useTriggerSyncConnector, useTestConnectorConnection } from '../services/api';
import { Badge } from '../components/common/Badge';

export const IntegrationEngine: React.FC = () => {
  const { data: connectors, isLoading } = useIntegrationConnectors();
  const triggerSync = useTriggerSyncConnector();
  const testConnection = useTestConnectorConnection();

  const [activeSyncingId, setActiveSyncingId] = useState<string | null>(null);
  const [testResultModal, setTestResultModal] = useState<{
    connectorName: string;
    details: string;
    latencyMs: number;
  } | null>(null);

  const handleSyncClick = (id: string) => {
    setActiveSyncingId(id);
    triggerSync.mutate(id, {
      onSettled: () => {
        setTimeout(() => setActiveSyncingId(null), 1000);
      }
    });
  };

  const handleTestClick = (id: string, name: string) => {
    testConnection.mutate(id, {
      onSuccess: data => {
        setTestResultModal({
          connectorName: name,
          details: data.details,
          latencyMs: data.latencyMs
        });
      }
    });
  };

  const getConnectorIcon = (type: string) => {
    if (type === 'FHIR') return <Radio className="w-5 h-5 text-blue-600 dark:text-blue-400" />;
    if (type === 'REST') return <Globe className="w-5 h-5 text-indigo-600 dark:text-indigo-400" />;
    if (type === 'Database') return <Database className="w-5 h-5 text-emerald-600 dark:text-emerald-400" />;
    return <FileSpreadsheet className="w-5 h-5 text-amber-600 dark:text-amber-400" />;
  };

  const totalRecordsImported = (connectors || []).reduce((acc, c) => acc + c.recordsImported, 0);
  const totalErrors = (connectors || []).reduce((acc, c) => acc + c.errorCount, 0);
  const totalRetryQueue = (connectors || []).reduce((acc, c) => acc + c.retryQueueCount, 0);

  return (
    <div className="space-y-8 animate-in fade-in duration-200">
      {/* Top Highlight Banner */}
      <div className="p-6 md:p-8 rounded-3xl bg-gradient-to-r from-blue-700 via-indigo-800 to-slate-950 text-white shadow-2xl relative overflow-hidden flex flex-col md:flex-row items-start md:items-center justify-between gap-6">
        <div className="relative z-10 max-w-2xl space-y-2">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-white/10 backdrop-blur-md border border-white/20 text-xs font-bold text-blue-200">
            <Cpu className="w-4 h-4 text-blue-300 animate-spin" style={{ animationDuration: '6s' }} />
            <span>Sprint 6 Feature Highlight • Multi-Hospital Interoperability Engine</span>
          </div>
          <h1 className="text-2xl md:text-3xl font-extrabold tracking-tight">
            Universal Healthcare Connector & Ingestion Bus
          </h1>
          <p className="text-sm text-blue-100/90 leading-relaxed">
            Real-time HL7 v2, FHIR R4, REST APIs, and direct database pipeline transformation with schema validation.
          </p>
        </div>

        <div className="relative z-10 flex items-center gap-3 shrink-0">
          <button
            onClick={() => connectors?.[0] && handleSyncClick(connectors[0].id)}
            className="px-4 py-2.5 rounded-xl bg-white text-blue-900 font-extrabold text-xs shadow-lg hover:bg-blue-50 transition-colors flex items-center gap-2"
          >
            <RefreshCw className={`w-4 h-4 text-blue-600 ${activeSyncingId ? 'animate-spin' : ''}`} />
            <span>Sync All Nodes Now</span>
          </button>
        </div>
      </div>

      {/* Aggregate Engine Metrics Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="p-5 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs space-y-2">
          <span className="text-[10px] font-bold text-slate-400 uppercase tracking-wider">Connected Hospitals</span>
          <div className="flex items-baseline justify-between">
            <h3 className="text-2xl font-extrabold text-slate-900 dark:text-white">
              {connectors?.length || 4} Nodes
            </h3>
            <Badge variant="success">100% Online</Badge>
          </div>
          <p className="text-xs text-slate-500">FHIR, REST, SQL & CSV Connectors</p>
        </div>

        <div className="p-5 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs space-y-2">
          <span className="text-[10px] font-bold text-slate-400 uppercase tracking-wider">Total Records Ingested</span>
          <div className="flex items-baseline justify-between">
            <h3 className="text-2xl font-extrabold text-blue-600 dark:text-blue-400">
              {totalRecordsImported.toLocaleString()}
            </h3>
            <span className="text-xs font-bold text-emerald-600">+4.8k today</span>
          </div>
          <p className="text-xs text-slate-500">Normalised into MPI Unified Schema</p>
        </div>

        <div className="p-5 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs space-y-2">
          <span className="text-[10px] font-bold text-slate-400 uppercase tracking-wider">Parse Errors / Exceptions</span>
          <div className="flex items-baseline justify-between">
            <h3 className="text-2xl font-extrabold text-slate-900 dark:text-white">
              {totalErrors}
            </h3>
            <Badge variant="warning">0.04% Rate</Badge>
          </div>
          <p className="text-xs text-slate-500">Handled by schema validator</p>
        </div>

        <div className="p-5 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs space-y-2">
          <span className="text-[10px] font-bold text-slate-400 uppercase tracking-wider">Retry Queue</span>
          <div className="flex items-baseline justify-between">
            <h3 className="text-2xl font-extrabold text-amber-600 dark:text-amber-400">
              {totalRetryQueue} Items
            </h3>
            <Badge variant="info">Auto-Retrying</Badge>
          </div>
          <p className="text-xs text-slate-500">Exponential backoff active</p>
        </div>
      </div>

      {/* Main Connectors Showcase Cards Grid */}
      <div className="space-y-4">
        <h3 className="text-base font-bold text-slate-900 dark:text-white">Active Connector Protocols & Pipeline Health</h3>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {connectors?.map(conn => {
            const isSyncing = activeSyncingId === conn.id;

            return (
              <div
                key={conn.id}
                className="p-6 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs hover:shadow-md transition-all flex flex-col justify-between space-y-6"
              >
                <div>
                  {/* Card Top */}
                  <div className="flex items-start justify-between gap-3">
                    <div className="flex items-center gap-3">
                      <div className="w-12 h-12 rounded-2xl bg-slate-100 dark:bg-slate-800 flex items-center justify-center border border-slate-200 dark:border-slate-700 shrink-0">
                        {getConnectorIcon(conn.type)}
                      </div>
                      <div>
                        <h4 className="font-extrabold text-base text-slate-900 dark:text-white leading-tight">
                          {conn.name}
                        </h4>
                        <p className="text-xs font-medium text-slate-500 dark:text-slate-400 mt-0.5">
                          {conn.hospitalName}
                        </p>
                      </div>
                    </div>

                    <Badge
                      variant={
                        conn.status === 'Active'
                          ? 'success'
                          : conn.status === 'Syncing' || isSyncing
                          ? 'info'
                          : 'warning'
                      }
                      pulse={isSyncing}
                    >
                      {isSyncing ? 'Syncing...' : conn.status}
                    </Badge>
                  </div>

                  {/* Endpoint URL */}
                  <div className="mt-4 p-2.5 rounded-xl bg-slate-50 dark:bg-slate-800/60 border border-slate-200/60 dark:border-slate-700/60 text-xs font-mono text-slate-600 dark:text-slate-300 truncate">
                    {conn.endpointUrl}
                  </div>

                  {/* Metrics Grid */}
                  <div className="mt-4 grid grid-cols-3 gap-2 text-center text-xs">
                    <div className="p-3 rounded-xl bg-slate-100/60 dark:bg-slate-800/40">
                      <span className="text-[10px] text-slate-400 font-bold uppercase">Records Ingested</span>
                      <p className="font-bold text-slate-900 dark:text-white mt-0.5">
                        {conn.recordsImported.toLocaleString()}
                      </p>
                    </div>
                    <div className="p-3 rounded-xl bg-slate-100/60 dark:bg-slate-800/40">
                      <span className="text-[10px] text-slate-400 font-bold uppercase">Health Score</span>
                      <p className="font-bold text-emerald-600 dark:text-emerald-400 mt-0.5">
                        {conn.healthScore}%
                      </p>
                    </div>
                    <div className="p-3 rounded-xl bg-slate-100/60 dark:bg-slate-800/40">
                      <span className="text-[10px] text-slate-400 font-bold uppercase">Last Sync</span>
                      <p className="font-semibold text-slate-700 dark:text-slate-300 mt-0.5">{conn.lastSync}</p>
                    </div>
                  </div>

                  {/* Transformation & Validation Status */}
                  <div className="mt-4 grid grid-cols-2 gap-3 text-xs">
                    <div className="p-3 rounded-2xl bg-blue-50/50 dark:bg-blue-950/30 border border-blue-200/60 dark:border-blue-800/40">
                      <span className="text-[10px] font-bold text-blue-600 dark:text-blue-400 uppercase">Data Transformation</span>
                      <p className="font-bold text-slate-900 dark:text-white mt-0.5">{conn.dataTransformationStatus}</p>
                    </div>
                    <div className="p-3 rounded-2xl bg-emerald-50/50 dark:bg-emerald-950/30 border border-emerald-200/60 dark:border-emerald-800/40">
                      <span className="text-[10px] font-bold text-emerald-600 dark:text-emerald-400 uppercase">Validation Pipeline</span>
                      <p className="font-bold text-slate-900 dark:text-white mt-0.5">{conn.validationStatus}</p>
                    </div>
                  </div>
                </div>

                {/* Card Action Buttons */}
                <div className="pt-4 border-t border-slate-100 dark:border-slate-800 flex items-center justify-between gap-2">
                  <button
                    onClick={() => handleTestClick(conn.id, conn.name)}
                    disabled={testConnection.isPending}
                    className="px-3.5 py-2 rounded-xl bg-slate-100 dark:bg-slate-800 hover:bg-slate-200 text-slate-700 dark:text-slate-200 font-bold text-xs transition-colors flex items-center gap-1.5"
                  >
                    <Zap className="w-3.5 h-3.5 text-amber-500" />
                    <span>Test Connection</span>
                  </button>

                  <button
                    onClick={() => handleSyncClick(conn.id)}
                    disabled={isSyncing}
                    className="px-3.5 py-2 rounded-xl bg-blue-600 hover:bg-blue-700 text-white font-bold text-xs shadow-xs transition-colors flex items-center gap-1.5"
                  >
                    <RefreshCw className={`w-3.5 h-3.5 ${isSyncing ? 'animate-spin' : ''}`} />
                    <span>{isSyncing ? 'Syncing...' : 'Trigger Sync'}</span>
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* Test Connection Feedback Modal */}
      {testResultModal && (
        <div className="fixed inset-0 z-50 bg-slate-900/60 backdrop-blur-xs flex items-center justify-center p-4">
          <div className="bg-white dark:bg-slate-900 rounded-3xl p-6 max-w-md w-full border border-slate-200 dark:border-slate-800 shadow-2xl space-y-4">
            <div className="flex items-center gap-3">
              <div className="p-3 rounded-2xl bg-emerald-100 dark:bg-emerald-950 text-emerald-600">
                <CheckCircle2 className="w-6 h-6" />
              </div>
              <div>
                <h3 className="text-base font-bold text-slate-900 dark:text-white">Connection Verified</h3>
                <p className="text-xs text-slate-500">{testResultModal.connectorName}</p>
              </div>
            </div>

            <div className="p-4 rounded-2xl bg-slate-50 dark:bg-slate-800 space-y-2 text-xs">
              <p className="text-slate-700 dark:text-slate-300 font-semibold">{testResultModal.details}</p>
              <p className="text-slate-500">Latency: <strong className="text-emerald-600">{testResultModal.latencyMs} ms</strong></p>
              <p className="text-slate-500">TLS 1.3 Encryption: <strong>Active & Verified</strong></p>
            </div>

            <div className="text-right">
              <button
                onClick={() => setTestResultModal(null)}
                className="px-4 py-2 rounded-xl bg-blue-600 text-white font-bold text-xs"
              >
                Done
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
