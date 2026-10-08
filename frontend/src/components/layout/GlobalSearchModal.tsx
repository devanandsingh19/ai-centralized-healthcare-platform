import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { Search, X, Users, Stethoscope, Building2, FileText, ArrowRight } from 'lucide-react';
import { usePatients, useDoctors, useHospitals, useEncounters } from '../../services/api';

interface GlobalSearchModalProps {
  isOpen: boolean;
  onClose: () => void;
}

export const GlobalSearchModal: React.FC<GlobalSearchModalProps> = ({ isOpen, onClose }) => {
  const [query, setQuery] = useState('');
  const navigate = useNavigate();

  const { data: patients } = usePatients();
  const { data: doctors } = useDoctors();
  const { data: hospitals } = useHospitals();
  const { data: encounters } = useEncounters();

  // Keyboard shortcut listener (⌘K / Ctrl+K)
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key === 'k') {
        e.preventDefault();
        if (isOpen) {
          onClose();
        } else {
          // Open triggered by parent
        }
      }
      if (e.key === 'Escape' && isOpen) {
        onClose();
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [isOpen, onClose]);

  if (!isOpen) return null;

  const trimmed = query.trim().toLowerCase();

  const filteredPatients = trimmed && patients
    ? patients.filter(
        p =>
          p.name.toLowerCase().includes(trimmed) ||
          p.mrn.toLowerCase().includes(trimmed) ||
          p.mpiId.toLowerCase().includes(trimmed) ||
          p.summary.toLowerCase().includes(trimmed)
      ).slice(0, 5)
    : [];

  const filteredDoctors = trimmed && doctors
    ? doctors.filter(
        d =>
          d.name.toLowerCase().includes(trimmed) ||
          d.specialization.toLowerCase().includes(trimmed) ||
          d.department.toLowerCase().includes(trimmed) ||
          d.hospitalName.toLowerCase().includes(trimmed)
      ).slice(0, 5)
    : [];

  const filteredHospitals = trimmed && hospitals
    ? hospitals.filter(
        h =>
          h.name.toLowerCase().includes(trimmed) ||
          h.code.toLowerCase().includes(trimmed) ||
          h.departments.some(d => d.toLowerCase().includes(trimmed))
      ).slice(0, 5)
    : [];

  const filteredEncounters = trimmed && encounters
    ? encounters.filter(
        e =>
          e.patientName.toLowerCase().includes(trimmed) ||
          e.doctorName.toLowerCase().includes(trimmed) ||
          e.chiefComplaint.toLowerCase().includes(trimmed) ||
          e.diagnosis.toLowerCase().includes(trimmed)
      ).slice(0, 5)
    : [];

  const hasResults =
    filteredPatients.length > 0 ||
    filteredDoctors.length > 0 ||
    filteredHospitals.length > 0 ||
    filteredEncounters.length > 0;

  const handleSelect = (path: string) => {
    onClose();
    setQuery('');
    navigate(path);
  };

  return (
    <div className="fixed inset-0 z-50 overflow-y-auto p-4 sm:p-6 md:p-20 bg-slate-900/60 backdrop-blur-sm animate-in fade-in duration-150">
      <div className="mx-auto max-w-2xl transform overflow-hidden rounded-2xl bg-white dark:bg-slate-900 shadow-2xl border border-slate-200 dark:border-slate-800 transition-all">
        {/* Search Input Bar */}
        <div className="relative flex items-center px-4 border-b border-slate-200 dark:border-slate-800">
          <Search className="w-5 h-5 text-slate-400 shrink-0" />
          <input
            type="text"
            value={query}
            onChange={e => setQuery(e.target.value)}
            placeholder="Search patients, doctors, hospitals, MRNs, SOAP notes..."
            className="w-full bg-transparent border-0 px-4 py-4 text-base font-medium text-slate-900 dark:text-white placeholder-slate-400 focus:outline-none focus:ring-0"
            autoFocus
          />
          {query && (
            <button
              onClick={() => setQuery('')}
              className="p-1 rounded-md text-slate-400 hover:text-slate-600 dark:hover:text-slate-200"
            >
              <X className="w-4 h-4" />
            </button>
          )}
          <button
            onClick={onClose}
            className="ml-2 px-2.5 py-1 text-xs font-semibold rounded-md bg-slate-100 dark:bg-slate-800 text-slate-500 hover:text-slate-800 dark:hover:text-slate-200"
          >
            ESC
          </button>
        </div>

        {/* Results Body */}
        <div className="max-h-[60vh] overflow-y-auto p-4 space-y-6">
          {!trimmed && (
            <div className="py-8 text-center text-slate-400">
              <p className="text-sm font-medium">Type to search across the entire healthcare ecosystem</p>
              <div className="flex flex-wrap items-center justify-center gap-2 mt-4 text-xs">
                <span className="px-2.5 py-1 rounded-full bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300">
                  Try: "Michael Vance"
                </span>
                <span className="px-2.5 py-1 rounded-full bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300">
                  Try: "MRN-8849102"
                </span>
                <span className="px-2.5 py-1 rounded-full bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300">
                  Try: "Cardiology"
                </span>
                <span className="px-2.5 py-1 rounded-full bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300">
                  Try: "Saint Jude"
                </span>
              </div>
            </div>
          )}

          {trimmed && !hasResults && (
            <div className="py-12 text-center text-slate-400">
              <p className="text-sm font-semibold text-slate-600 dark:text-slate-300">No matching records found</p>
              <p className="text-xs mt-1">Check spelling or search by MRN code.</p>
            </div>
          )}

          {/* Patients Section */}
          {filteredPatients.length > 0 && (
            <div>
              <h3 className="text-xs font-bold text-slate-400 uppercase tracking-wider px-2 mb-2 flex items-center gap-1.5">
                <Users className="w-3.5 h-3.5 text-blue-500" />
                <span>Patients ({filteredPatients.length})</span>
              </h3>
              <div className="space-y-1">
                {filteredPatients.map(patient => (
                  <button
                    key={patient.id}
                    onClick={() => handleSelect(`/patients?id=${patient.id}`)}
                    className="w-full text-left p-3 rounded-xl hover:bg-blue-50 dark:hover:bg-blue-950/40 flex items-center justify-between group transition-colors border border-transparent hover:border-blue-200 dark:hover:border-blue-800"
                  >
                    <div>
                      <div className="flex items-center gap-2">
                        <span className="text-sm font-bold text-slate-900 dark:text-white group-hover:text-blue-600 dark:group-hover:text-blue-400">
                          {patient.name}
                        </span>
                        <span className="text-[11px] font-mono font-semibold px-2 py-0.5 rounded bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-400">
                          {patient.mrn}
                        </span>
                        {patient.isMergeCandidate && (
                          <span className="text-[10px] font-extrabold px-2 py-0.5 rounded-full bg-amber-100 dark:bg-amber-950 text-amber-700 dark:text-amber-300">
                            MPI Candidate
                          </span>
                        )}
                      </div>
                      <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5 truncate max-w-lg">
                        {patient.summary}
                      </p>
                    </div>
                    <ArrowRight className="w-4 h-4 text-slate-400 opacity-0 group-hover:opacity-100 group-hover:translate-x-1 transition-all shrink-0" />
                  </button>
                ))}
              </div>
            </div>
          )}

          {/* Doctors Section */}
          {filteredDoctors.length > 0 && (
            <div>
              <h3 className="text-xs font-bold text-slate-400 uppercase tracking-wider px-2 mb-2 flex items-center gap-1.5">
                <Stethoscope className="w-3.5 h-3.5 text-indigo-500" />
                <span>Doctors ({filteredDoctors.length})</span>
              </h3>
              <div className="space-y-1">
                {filteredDoctors.map(doctor => (
                  <button
                    key={doctor.id}
                    onClick={() => handleSelect(`/doctors?id=${doctor.id}`)}
                    className="w-full text-left p-3 rounded-xl hover:bg-slate-100 dark:hover:bg-slate-800/80 flex items-center justify-between group transition-colors"
                  >
                    <div>
                      <span className="text-sm font-bold text-slate-900 dark:text-white group-hover:text-blue-600 dark:group-hover:text-blue-400">
                        {doctor.name}
                      </span>
                      <p className="text-xs text-slate-500 dark:text-slate-400">
                        {doctor.specialization} • {doctor.hospitalName}
                      </p>
                    </div>
                    <ArrowRight className="w-4 h-4 text-slate-400 opacity-0 group-hover:opacity-100 group-hover:translate-x-1 transition-all shrink-0" />
                  </button>
                ))}
              </div>
            </div>
          )}

          {/* Hospitals Section */}
          {filteredHospitals.length > 0 && (
            <div>
              <h3 className="text-xs font-bold text-slate-400 uppercase tracking-wider px-2 mb-2 flex items-center gap-1.5">
                <Building2 className="w-3.5 h-3.5 text-emerald-500" />
                <span>Hospitals ({filteredHospitals.length})</span>
              </h3>
              <div className="space-y-1">
                {filteredHospitals.map(hospital => (
                  <button
                    key={hospital.id}
                    onClick={() => handleSelect(`/hospitals?id=${hospital.id}`)}
                    className="w-full text-left p-3 rounded-xl hover:bg-slate-100 dark:hover:bg-slate-800/80 flex items-center justify-between group transition-colors"
                  >
                    <div>
                      <div className="flex items-center gap-2">
                        <span className="text-sm font-bold text-slate-900 dark:text-white group-hover:text-blue-600 dark:group-hover:text-blue-400">
                          {hospital.name}
                        </span>
                        <span className="text-[10px] font-bold px-2 py-0.5 rounded bg-emerald-100 dark:bg-emerald-950 text-emerald-700 dark:text-emerald-300">
                          Connector: {hospital.connectorType}
                        </span>
                      </div>
                      <p className="text-xs text-slate-500 dark:text-slate-400">{hospital.location}</p>
                    </div>
                    <ArrowRight className="w-4 h-4 text-slate-400 opacity-0 group-hover:opacity-100 group-hover:translate-x-1 transition-all shrink-0" />
                  </button>
                ))}
              </div>
            </div>
          )}

          {/* Encounters Section */}
          {filteredEncounters.length > 0 && (
            <div>
              <h3 className="text-xs font-bold text-slate-400 uppercase tracking-wider px-2 mb-2 flex items-center gap-1.5">
                <FileText className="w-3.5 h-3.5 text-purple-500" />
                <span>Medical Encounters ({filteredEncounters.length})</span>
              </h3>
              <div className="space-y-1">
                {filteredEncounters.map(encounter => (
                  <button
                    key={encounter.id}
                    onClick={() => handleSelect(`/medical-records`)}
                    className="w-full text-left p-3 rounded-xl hover:bg-slate-100 dark:hover:bg-slate-800/80 flex items-center justify-between group transition-colors"
                  >
                    <div>
                      <span className="text-sm font-bold text-slate-900 dark:text-white group-hover:text-blue-600 dark:group-hover:text-blue-400">
                        {encounter.patientName} - {encounter.diagnosis}
                      </span>
                      <p className="text-xs text-slate-500 dark:text-slate-400 truncate max-w-lg">
                        {encounter.chiefComplaint}
                      </p>
                    </div>
                    <ArrowRight className="w-4 h-4 text-slate-400 opacity-0 group-hover:opacity-100 group-hover:translate-x-1 transition-all shrink-0" />
                  </button>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
