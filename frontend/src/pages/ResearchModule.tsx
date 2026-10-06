import React, { useState, useEffect } from 'react';
import {
  DatabaseZap,
  Shield,
  Download,
  Filter,
  CheckCircle2,
  Lock,
  Layers,
  FileSpreadsheet,
  FileCode,
  AlertCircle,
  RefreshCw,
  Search,
  Sparkles,
  KeyRound,
  EyeOff
} from 'lucide-react';
import { apiClient } from '../services/apiClient';

interface ResearchDomain {
  id: string;
  name: string;
  description: string;
  icd10_prefix: string;
  allowed_variables: string[];
}

interface DeidentifiedRecord {
  pseudo_patient_id: string;
  age?: number;
  gender?: string;
  blood_group?: string;
  systolic_bp?: number;
  diastolic_bp?: number;
  heart_rate?: number;
  bmi?: number;
  oxygen_saturation?: number;
  fasting_glucose_mg_dl?: number;
  hba1c_percent?: number;
  serum_creatinine_mg_dl?: number;
  icd10_codes?: string;
  primary_conditions?: string;
  active_regimens?: string;
}

interface DatasetPreviewResponse {
  domain_id: string;
  domain_name: string;
  total_records: number;
  generated_at: string;
  pii_redacted_fields: string[];
  pseudonymization_method: string;
  included_variables: string[];
  records: DeidentifiedRecord[];
}

export const ResearchModule: React.FC = () => {
  const [domains, setDomains] = useState<ResearchDomain[]>([]);
  const [selectedDomain, setSelectedDomain] = useState<string>('ALL');
  const [genderFilter, setGenderFilter] = useState<string>('all');
  const [ageMin, setAgeMin] = useState<number>(18);
  const [ageMax, setAgeMax] = useState<number>(90);
  const [selectedVariables, setSelectedVariables] = useState<string[]>([
    'demographics',
    'vitals',
    'labs',
    'diagnoses',
    'medications',
  ]);

  const [dataset, setDataset] = useState<DatasetPreviewResponse | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(false);
  const [isExporting, setIsExporting] = useState<string | null>(null);
  const [errorMessage, setErrorMessage] = useState<string>('');

  // Fetch approved research domains on component mount
  useEffect(() => {
    async function loadDomains() {
      try {
        const res = await apiClient.get<ResearchDomain[]>('/research/domains');
        if (Array.isArray(res.data)) {
          setDomains(res.data);
        }
      } catch (err: any) {
        setErrorMessage('Failed to load approved research domains from backend API.');
      }
    }
    loadDomains();
  }, []);

  const toggleVariable = (varName: string) => {
    setSelectedVariables(prev =>
      prev.includes(varName) ? prev.filter(v => v !== varName) : [...prev, varName]
    );
  };

  const handleGeneratePreview = async () => {
    setIsLoading(true);
    setErrorMessage('');
    try {
      const payload = {
        domain_id: selectedDomain,
        gender: genderFilter,
        age_min: ageMin,
        age_max: ageMax,
        included_variables: selectedVariables,
      };
      const res = await apiClient.post<DatasetPreviewResponse>('/research/datasets/preview', payload);
      setDataset(res.data);
    } catch (err: any) {
      setErrorMessage(
        err.response?.data?.message || err.response?.data?.detail || 'Error generating de-identified research cohort.'
      );
    } finally {
      setIsLoading(false);
    }
  };

  const handleExport = async (format: 'csv' | 'json') => {
    setIsExporting(format);
    setErrorMessage('');
    try {
      const payload = {
        domain_id: selectedDomain,
        gender: genderFilter,
        age_min: ageMin,
        age_max: ageMax,
        included_variables: selectedVariables,
        format,
      };

      const res = await apiClient.post('/research/datasets/export', payload, {
        responseType: 'blob',
      });

      const blob = new Blob([res.data], {
        type: format === 'csv' ? 'text/csv' : 'application/json',
      });
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      const timestamp = new Date().toISOString().replace(/[-:T.]/g, '').slice(0, 14);
      link.setAttribute('download', `research_cohort_${selectedDomain.toLowerCase()}_${timestamp}.${format}`);
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
    } catch (err: any) {
      setErrorMessage('Export failed. Please verify API connection.');
    } finally {
      setIsExporting(null);
    }
  };

  return (
    <div className="space-y-8 animate-in fade-in duration-200">
      {/* Banner */}
      <div className="p-6 md:p-8 rounded-3xl bg-gradient-to-r from-amber-700 via-amber-800 to-slate-950 text-white shadow-xl relative overflow-hidden flex flex-col md:flex-row items-start md:items-center justify-between gap-6">
        <div className="relative z-10 max-w-2xl space-y-2">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-white/10 backdrop-blur-md border border-white/20 text-xs font-bold text-amber-200">
            <Lock className="w-4 h-4 text-amber-300" />
            <span>HIPAA Safe Harbor & Zero-PII De-Identification</span>
          </div>
          <h1 className="text-2xl md:text-3xl font-extrabold tracking-tight">
            Clinical Research Dataset Engine
          </h1>
          <p className="text-sm text-amber-100/90 leading-relaxed">
            Extract IRB-approved research cohorts from the centralized clinical database. Direct patient identifiers
            are cryptographically stripped and longitudinal trajectory is preserved via HMAC-SHA256 keyed pseudonymization.
          </p>
        </div>

        <div className="relative z-10 flex flex-col gap-2 bg-white/10 backdrop-blur-md p-4 rounded-2xl border border-white/20 text-xs">
          <div className="flex items-center gap-2 text-emerald-300 font-bold">
            <Shield className="w-4 h-4" />
            <span>Audited Export Pipeline</span>
          </div>
          <span className="text-amber-200">Direct PII: Redacted</span>
          <span className="text-amber-200">Pseudonymization: HMAC-SHA256</span>
        </div>
      </div>

      {errorMessage && (
        <div className="p-4 rounded-2xl bg-rose-50 dark:bg-rose-950/60 border border-rose-200 dark:border-rose-800 text-rose-700 dark:text-rose-300 text-sm flex items-center gap-3">
          <AlertCircle className="w-5 h-5 shrink-0" />
          <span>{errorMessage}</span>
        </div>
      )}

      {/* Query & Filter Builder */}
      <div className="p-6 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs space-y-6">
        <div className="flex items-center justify-between border-b border-slate-100 dark:border-slate-800 pb-4">
          <div className="flex items-center gap-2">
            <Filter className="w-5 h-5 text-amber-600 dark:text-amber-400" />
            <h2 className="text-lg font-bold text-slate-900 dark:text-white">
              Cohort Query & Variable Selector
            </h2>
          </div>
          <span className="text-xs font-medium text-slate-500">Live Database Extraction</span>
        </div>

        {/* Domain Selection */}
        <div className="space-y-3">
          <label className="text-xs font-bold text-slate-700 dark:text-slate-300 uppercase tracking-wider block">
            Approved Research Domain
          </label>
          <div className="grid grid-cols-1 md:grid-cols-3 lg:grid-cols-5 gap-3">
            {domains.map(d => (
              <button
                key={d.id}
                type="button"
                onClick={() => setSelectedDomain(d.id)}
                className={`p-4 rounded-2xl text-left border transition-all flex flex-col justify-between space-y-2 ${
                  selectedDomain === d.id
                    ? 'border-amber-500 bg-amber-50/70 dark:bg-amber-950/50 text-amber-900 dark:text-amber-100 shadow-sm'
                    : 'border-slate-200 dark:border-slate-800 hover:border-slate-300 dark:hover:border-slate-700 text-slate-700 dark:text-slate-300'
                }`}
              >
                <div>
                  <span className="text-xs font-extrabold uppercase tracking-wider block mb-1 text-amber-600 dark:text-amber-400">
                    {d.id}
                  </span>
                  <span className="text-sm font-bold block leading-snug">{d.name}</span>
                </div>
                <p className="text-xs text-slate-500 dark:text-slate-400 line-clamp-2 mt-1">
                  {d.description}
                </p>
              </button>
            ))}
          </div>
        </div>

        {/* Filter Controls */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6 pt-2">
          {/* Gender */}
          <div className="space-y-2">
            <label className="text-xs font-bold text-slate-700 dark:text-slate-300 uppercase tracking-wider block">
              Gender Filter
            </label>
            <select
              value={genderFilter}
              onChange={e => setGenderFilter(e.target.value)}
              className="w-full px-4 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-slate-900 dark:text-white text-sm focus:ring-2 focus:ring-amber-500 focus:outline-hidden"
            >
              <option value="all">All Cohorts (Inclusive)</option>
              <option value="male">Male</option>
              <option value="female">Female</option>
            </select>
          </div>

          {/* Age Min */}
          <div className="space-y-2">
            <label className="text-xs font-bold text-slate-700 dark:text-slate-300 uppercase tracking-wider block">
              Minimum Age: {ageMin} yrs
            </label>
            <input
              type="range"
              min="0"
              max="100"
              value={ageMin}
              onChange={e => setAgeMin(Number(e.target.value))}
              className="w-full accent-amber-600"
            />
          </div>

          {/* Age Max */}
          <div className="space-y-2">
            <label className="text-xs font-bold text-slate-700 dark:text-slate-300 uppercase tracking-wider block">
              Maximum Age: {ageMax} yrs
            </label>
            <input
              type="range"
              min="0"
              max="100"
              value={ageMax}
              onChange={e => setAgeMax(Number(e.target.value))}
              className="w-full accent-amber-600"
            />
          </div>
        </div>

        {/* Variable Selection */}
        <div className="space-y-3 pt-2">
          <label className="text-xs font-bold text-slate-700 dark:text-slate-300 uppercase tracking-wider block">
            Allowed De-Identified Variables
          </label>
          <div className="flex flex-wrap gap-3">
            {[
              { id: 'demographics', label: 'Age & Sex (Direct PII Stripped)' },
              { id: 'vitals', label: 'Vital Signs & Hemodynamics (BP, HR, BMI)' },
              { id: 'labs', label: 'Metabolic Lab Biomarkers (Glucose, HbA1c, Creatinine)' },
              { id: 'diagnoses', label: 'ICD-10 Categorized Diagnoses' },
              { id: 'medications', label: 'Active Pharmacotherapy & Regimens' },
            ].map(item => (
              <label
                key={item.id}
                className={`inline-flex items-center gap-2 px-3.5 py-2 rounded-xl text-xs font-bold cursor-pointer border transition-all ${
                  selectedVariables.includes(item.id)
                    ? 'border-amber-500 bg-amber-50 dark:bg-amber-950/50 text-amber-900 dark:text-amber-200'
                    : 'border-slate-200 dark:border-slate-800 text-slate-500 dark:text-slate-400 hover:border-slate-300'
                }`}
              >
                <input
                  type="checkbox"
                  checked={selectedVariables.includes(item.id)}
                  onChange={() => toggleVariable(item.id)}
                  className="rounded text-amber-600 focus:ring-amber-500 w-4 h-4"
                />
                <span>{item.label}</span>
              </label>
            ))}
          </div>
        </div>

        {/* Actions Bar */}
        <div className="pt-4 border-t border-slate-100 dark:border-slate-800 flex flex-wrap items-center justify-between gap-4">
          <button
            type="button"
            onClick={handleGeneratePreview}
            disabled={isLoading}
            className="px-6 py-3 rounded-2xl bg-amber-600 hover:bg-amber-700 text-white font-bold text-sm shadow-md shadow-amber-600/20 transition-all flex items-center gap-2 disabled:opacity-50"
          >
            {isLoading ? (
              <RefreshCw className="w-4 h-4 animate-spin" />
            ) : (
              <DatabaseZap className="w-4 h-4" />
            )}
            <span>Generate De-Identified Dataset</span>
          </button>

          <div className="flex items-center gap-3">
            <button
              type="button"
              disabled={!dataset || isExporting !== null}
              onClick={() => handleExport('csv')}
              className="px-4 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 hover:bg-slate-50 dark:hover:bg-slate-800 text-slate-700 dark:text-slate-200 font-semibold text-xs flex items-center gap-2 disabled:opacity-40 transition-all"
            >
              <FileSpreadsheet className="w-4 h-4 text-emerald-600" />
              <span>{isExporting === 'csv' ? 'Exporting...' : 'Download CSV'}</span>
            </button>
            <button
              type="button"
              disabled={!dataset || isExporting !== null}
              onClick={() => handleExport('json')}
              className="px-4 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 hover:bg-slate-50 dark:hover:bg-slate-800 text-slate-700 dark:text-slate-200 font-semibold text-xs flex items-center gap-2 disabled:opacity-40 transition-all"
            >
              <FileCode className="w-4 h-4 text-blue-600" />
              <span>{isExporting === 'json' ? 'Exporting...' : 'Download JSON'}</span>
            </button>
          </div>
        </div>
      </div>

      {/* Dataset Preview Table */}
      {dataset && (
        <div className="p-6 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs space-y-4">
          <div className="flex flex-col md:flex-row md:items-center justify-between gap-2 border-b border-slate-100 dark:border-slate-800 pb-4">
            <div>
              <div className="flex items-center gap-2">
                <CheckCircle2 className="w-5 h-5 text-emerald-500" />
                <h3 className="text-base font-extrabold text-slate-900 dark:text-white">
                  {dataset.domain_name} — De-Identified Cohort Preview
                </h3>
              </div>
              <p className="text-xs text-slate-500 mt-1">
                Extracted {dataset.total_records} record(s) on {new Date(dataset.generated_at).toLocaleString()}.
                Direct identifiers stripped; longitudinal linkage preserved via HMAC-SHA256.
              </p>
            </div>
            <div className="flex items-center gap-2">
              <span className="px-3 py-1 rounded-full bg-emerald-100 dark:bg-emerald-950 text-emerald-800 dark:text-emerald-300 text-xs font-bold border border-emerald-200 dark:border-emerald-800">
                {dataset.total_records} Records
              </span>
              <span className="px-3 py-1 rounded-full bg-amber-100 dark:bg-amber-950 text-amber-800 dark:text-amber-300 text-xs font-bold border border-amber-200 dark:border-amber-800">
                Audit Trail Recorded
              </span>
            </div>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-50 dark:bg-slate-800/60 text-slate-500 dark:text-slate-400 font-bold uppercase tracking-wider border-b border-slate-200 dark:border-slate-800">
                <tr>
                  <th className="px-4 py-3">Pseudonymized ID</th>
                  <th className="px-4 py-3">Age / Sex</th>
                  <th className="px-4 py-3">Vitals (BP / HR / BMI)</th>
                  <th className="px-4 py-3">Biomarkers (Glucose / HbA1c / Creatinine)</th>
                  <th className="px-4 py-3">Diagnoses (ICD-10)</th>
                  <th className="px-4 py-3">Active Regimen</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800 text-slate-700 dark:text-slate-300">
                {dataset.records.length === 0 ? (
                  <tr>
                    <td colSpan={6} className="px-4 py-8 text-center text-slate-400">
                      No records matched the selected research domain and demographic criteria.
                    </td>
                  </tr>
                ) : (
                  dataset.records.map((r, i) => (
                    <tr key={i} className="hover:bg-slate-50/60 dark:hover:bg-slate-800/40 transition-colors">
                      <td className="px-4 py-3 font-mono font-bold text-amber-600 dark:text-amber-400 flex items-center gap-1.5">
                        <KeyRound className="w-3.5 h-3.5 text-slate-400 shrink-0" />
                        <span>{r.pseudo_patient_id}</span>
                      </td>
                      <td className="px-4 py-3">
                        <span className="font-semibold text-slate-900 dark:text-white">
                          {r.age ?? '—'} yrs
                        </span>{' '}
                        / <span className="capitalize">{r.gender ?? '—'}</span>
                      </td>
                      <td className="px-4 py-3">
                        {r.systolic_bp && r.diastolic_bp ? (
                          <span>
                            {r.systolic_bp}/{r.diastolic_bp} mmHg, {r.heart_rate} bpm, BMI {r.bmi}
                          </span>
                        ) : (
                          <span className="text-slate-400">—</span>
                        )}
                      </td>
                      <td className="px-4 py-3">
                        {r.fasting_glucose_mg_dl !== undefined || r.hba1c_percent !== undefined ? (
                          <div className="space-y-0.5">
                            <div>Glu: <span className="font-semibold">{r.fasting_glucose_mg_dl ?? '—'}</span> mg/dL</div>
                            <div>HbA1c: <span className="font-semibold">{r.hba1c_percent ?? '—'}</span>%</div>
                            <div>Cr: <span className="font-semibold">{r.serum_creatinine_mg_dl ?? '—'}</span> mg/dL</div>
                          </div>
                        ) : (
                          <span className="text-slate-400">—</span>
                        )}
                      </td>
                      <td className="px-4 py-3 max-w-xs">
                        <span className="font-mono text-xs font-semibold text-blue-600 dark:text-blue-400">
                          {r.icd10_codes || '—'}
                        </span>
                        <p className="text-slate-500 dark:text-slate-400 truncate">
                          {r.primary_conditions || '—'}
                        </p>
                      </td>
                      <td className="px-4 py-3 max-w-xs truncate text-slate-600 dark:text-slate-300">
                        {r.active_regimens || '—'}
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Compliance & Privacy Guarantees */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        <div className="p-6 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs space-y-3">
          <div className="w-10 h-10 rounded-2xl bg-amber-50 dark:bg-amber-950 text-amber-600 dark:text-amber-400 flex items-center justify-center border border-amber-200 dark:border-amber-800">
            <EyeOff className="w-5 h-5" />
          </div>
          <h3 className="font-bold text-sm text-slate-900 dark:text-white">
            HIPAA Safe Harbor De-Identification
          </h3>
          <p className="text-xs text-slate-500 dark:text-slate-400 leading-relaxed">
            All 18 direct identifiers (patient names, phone numbers, email addresses, national Aadhaar IDs,
            street addresses, MRNs) are stripped before serialization.
          </p>
        </div>

        <div className="p-6 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs space-y-3">
          <div className="w-10 h-10 rounded-2xl bg-emerald-50 dark:bg-emerald-950 text-emerald-600 dark:text-emerald-400 flex items-center justify-center border border-emerald-200 dark:border-emerald-800">
            <KeyRound className="w-5 h-5" />
          </div>
          <h3 className="font-bold text-sm text-slate-900 dark:text-white">
            Keyed Pseudonymization
          </h3>
          <p className="text-xs text-slate-500 dark:text-slate-400 leading-relaxed">
            Longitudinal records are linkable using an isolated HMAC-SHA256 salted token.
            The cryptographic secret key remains in the backend vault and is never exposed to research queries.
          </p>
        </div>

        <div className="p-6 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs space-y-3">
          <div className="w-10 h-10 rounded-2xl bg-blue-50 dark:bg-blue-950 text-blue-600 dark:text-blue-400 flex items-center justify-center border border-blue-200 dark:border-blue-800">
            <Shield className="w-5 h-5" />
          </div>
          <h3 className="font-bold text-sm text-slate-900 dark:text-white">
            Immutable Audit Logging
          </h3>
          <p className="text-xs text-slate-500 dark:text-slate-400 leading-relaxed">
            Every query execution, filter permutation, and CSV/JSON export action is appended to
            the system audit logs (`security.audit_logs`) with user identity, timestamp, and IP address.
          </p>
        </div>
      </div>
    </div>
  );
};
