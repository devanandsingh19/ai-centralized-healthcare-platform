import React, { useState } from 'react';
import {
  Building2,
  Search,
  Filter,
  Plus,
  RefreshCw,
  MapPin,
  Users,
  Stethoscope,
  Network,
  CheckCircle2,
  Edit,
  ExternalLink,
  ChevronLeft,
  ChevronRight
} from 'lucide-react';
import { useHospitals, useDoctors } from '../services/api';
import { Hospital } from '../types';
import { Badge } from '../components/common/Badge';
import { Modal } from '../components/common/Modal';

export const Hospitals: React.FC = () => {
  const { data: hospitals, isLoading } = useHospitals();
  const { data: doctors } = useDoctors();

  const [searchQuery, setSearchQuery] = useState('');
  const [selectedType, setSelectedType] = useState<string>('ALL');
  const [selectedHospital, setSelectedHospital] = useState<Hospital | null>(null);
  const [isEditModalOpen, setIsEditModalOpen] = useState(false);
  const [isCreateModalOpen, setIsCreateModalOpen] = useState(false);

  // Pagination state
  const [currentPage, setCurrentPage] = useState(1);
  const pageSize = 4;

  const filteredHospitals = (hospitals || []).filter(h => {
    const matchesSearch =
      h.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
      h.code.toLowerCase().includes(searchQuery.toLowerCase()) ||
      h.location.toLowerCase().includes(searchQuery.toLowerCase());
    const matchesType = selectedType === 'ALL' || h.type === selectedType;
    return matchesSearch && matchesType;
  });

  const totalPages = Math.ceil(filteredHospitals.length / pageSize) || 1;
  const paginatedHospitals = filteredHospitals.slice((currentPage - 1) * pageSize, currentPage * pageSize);

  return (
    <div className="space-y-8 animate-in fade-in duration-200">
      {/* Header Bar */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold text-slate-900 dark:text-white tracking-tight">
            Hospital Network Registry
          </h1>
          <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">
            Federated healthcare nodes, connector protocol status, and capacity telemetry.
          </p>
        </div>

        <button
          onClick={() => setIsCreateModalOpen(true)}
          className="px-4 py-2.5 rounded-xl bg-blue-600 hover:bg-blue-700 text-white font-bold text-xs shadow-md shadow-blue-500/20 transition-all flex items-center gap-2 self-start sm:self-auto"
        >
          <Plus className="w-4 h-4" />
          <span>Register New Hospital</span>
        </button>
      </div>

      {/* Filter & Search Toolbar */}
      <div className="p-4 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 flex flex-col md:flex-row items-center justify-between gap-4">
        <div className="relative w-full md:w-80">
          <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-3" />
          <input
            type="text"
            value={searchQuery}
            onChange={e => {
              setSearchQuery(e.target.value);
              setCurrentPage(1);
            }}
            placeholder="Search hospital name, code, location..."
            className="w-full pl-10 pr-4 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-slate-900 dark:text-white text-xs focus:outline-none focus:ring-2 focus:ring-blue-500"
          />
        </div>

        <div className="flex items-center gap-3 w-full md:w-auto overflow-x-auto pb-1 md:pb-0">
          <Filter className="w-4 h-4 text-slate-400 shrink-0" />
          {['ALL', 'Teaching', 'General', 'Specialty', 'Clinic'].map(type => (
            <button
              key={type}
              onClick={() => {
                setSelectedType(type);
                setCurrentPage(1);
              }}
              className={`px-3 py-1.5 rounded-xl text-xs font-semibold whitespace-nowrap transition-colors ${
                selectedType === type
                  ? 'bg-blue-600 text-white shadow-xs'
                  : 'bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-400 hover:bg-slate-200 dark:hover:bg-slate-700'
              }`}
            >
              {type}
            </button>
          ))}
        </div>
      </div>

      {/* Main Grid View */}
      {isLoading ? (
        <div className="py-12 text-center text-slate-400 text-sm">Loading hospital network telemetry...</div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {paginatedHospitals.map(hosp => {
            const hospitalDocs = (doctors || []).filter(d => d.hospitalId === hosp.id);
            return (
              <div
                key={hosp.id}
                className="p-6 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs hover:shadow-md transition-all flex flex-col justify-between space-y-4"
              >
                <div>
                  {/* Card Header */}
                  <div className="flex items-start justify-between gap-3">
                    <div className="flex items-center gap-3">
                      <div className="w-12 h-12 rounded-2xl bg-blue-50 dark:bg-blue-950 text-blue-600 dark:text-blue-400 flex items-center justify-center font-bold text-lg border border-blue-200 dark:border-blue-800 shrink-0">
                        <Building2 className="w-6 h-6" />
                      </div>
                      <div>
                        <div className="flex items-center gap-2">
                          <h3 className="font-extrabold text-base text-slate-900 dark:text-white leading-tight">
                            {hosp.name}
                          </h3>
                          <span className="text-[10px] font-mono font-bold px-2 py-0.5 rounded bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-400">
                            {hosp.code}
                          </span>
                        </div>
                        <p className="text-xs text-slate-500 dark:text-slate-400 flex items-center gap-1 mt-1">
                          <MapPin className="w-3.5 h-3.5 text-slate-400 shrink-0" />
                          <span>{hosp.location}</span>
                        </p>
                      </div>
                    </div>

                    <Badge variant={hosp.status === 'Active' ? 'success' : 'warning'}>
                      {hosp.status}
                    </Badge>
                  </div>

                  {/* Interoperability Details */}
                  <div className="mt-4 p-3.5 rounded-2xl bg-slate-50 dark:bg-slate-800/60 border border-slate-200/70 dark:border-slate-700/60 grid grid-cols-2 gap-3 text-xs">
                    <div>
                      <span className="text-slate-400 text-[10px] font-bold uppercase">Connector Type</span>
                      <p className="font-bold text-slate-800 dark:text-slate-200 flex items-center gap-1.5 mt-0.5">
                        <Network className="w-3.5 h-3.5 text-blue-500" />
                        <span>{hosp.connectorType} Protocol</span>
                      </p>
                    </div>
                    <div>
                      <span className="text-slate-400 text-[10px] font-bold uppercase">Sync Telemetry</span>
                      <p className="font-semibold text-emerald-600 dark:text-emerald-400 flex items-center gap-1 mt-0.5">
                        <CheckCircle2 className="w-3.5 h-3.5" />
                        <span>{hosp.lastSync}</span>
                      </p>
                    </div>
                  </div>

                  {/* Capacity Metrics */}
                  <div className="mt-4 grid grid-cols-3 gap-2 text-center text-xs">
                    <div className="p-2.5 rounded-xl bg-slate-100/60 dark:bg-slate-800/40">
                      <span className="text-[10px] text-slate-400 font-bold uppercase">Beds</span>
                      <p className="font-bold text-slate-900 dark:text-white mt-0.5">{hosp.bedCapacity}</p>
                    </div>
                    <div className="p-2.5 rounded-xl bg-slate-100/60 dark:bg-slate-800/40">
                      <span className="text-[10px] text-slate-400 font-bold uppercase">Doctors</span>
                      <p className="font-bold text-slate-900 dark:text-white mt-0.5">{hosp.activeDoctors}</p>
                    </div>
                    <div className="p-2.5 rounded-xl bg-slate-100/60 dark:bg-slate-800/40">
                      <span className="text-[10px] text-slate-400 font-bold uppercase">MPI Patients</span>
                      <p className="font-bold text-slate-900 dark:text-white mt-0.5">{hosp.activePatients}</p>
                    </div>
                  </div>

                  {/* Departments Tag Cloud */}
                  <div className="mt-4">
                    <span className="text-[10px] text-slate-400 font-bold uppercase block mb-1.5">
                      Departments ({hosp.departments.length})
                    </span>
                    <div className="flex flex-wrap gap-1.5">
                      {hosp.departments.map(dept => (
                        <span
                          key={dept}
                          className="px-2 py-0.5 rounded-md text-[10px] font-medium bg-blue-50 dark:bg-blue-950 text-blue-700 dark:text-blue-300 border border-blue-200/60 dark:border-blue-800/60"
                        >
                          {dept}
                        </span>
                      ))}
                    </div>
                  </div>
                </div>

                {/* Footer Buttons */}
                <div className="pt-4 border-t border-slate-100 dark:border-slate-800 flex items-center justify-between">
                  <button
                    onClick={() => setSelectedHospital(hosp)}
                    className="text-xs font-bold text-blue-600 dark:text-blue-400 hover:underline flex items-center gap-1"
                  >
                    <span>Inspect Node Details</span>
                    <ExternalLink className="w-3.5 h-3.5" />
                  </button>

                  <button
                    onClick={() => {
                      setSelectedHospital(hosp);
                      setIsEditModalOpen(true);
                    }}
                    className="p-2 rounded-xl text-slate-400 hover:text-slate-600 dark:hover:text-slate-200 hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors"
                    title="Edit Node Config"
                  >
                    <Edit className="w-4 h-4" />
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* Pagination Footer */}
      <div className="p-4 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 flex items-center justify-between text-xs">
        <span className="text-slate-500 dark:text-slate-400">
          Showing {paginatedHospitals.length} of {filteredHospitals.length} Hospital Nodes
        </span>
        <div className="flex items-center gap-2">
          <button
            disabled={currentPage === 1}
            onClick={() => setCurrentPage(p => Math.max(1, p - 1))}
            className="p-2 rounded-xl bg-slate-100 dark:bg-slate-800 disabled:opacity-40"
          >
            <ChevronLeft className="w-4 h-4" />
          </button>
          <span className="font-bold text-slate-700 dark:text-slate-300">
            Page {currentPage} of {totalPages}
          </span>
          <button
            disabled={currentPage === totalPages}
            onClick={() => setCurrentPage(p => Math.min(totalPages, p + 1))}
            className="p-2 rounded-xl bg-slate-100 dark:bg-slate-800 disabled:opacity-40"
          >
            <ChevronRight className="w-4 h-4" />
          </button>
        </div>
      </div>

      {/* Hospital Detail Modal */}
      {selectedHospital && !isEditModalOpen && (
        <Modal
          isOpen={!!selectedHospital}
          onClose={() => setSelectedHospital(null)}
          title={selectedHospital.name}
          subtitle={`Node Code: ${selectedHospital.code} • ${selectedHospital.type} Node`}
          maxWidth="4xl"
        >
          <div className="space-y-6">
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <div className="p-4 rounded-2xl bg-slate-50 dark:bg-slate-800">
                <span className="text-[10px] font-bold text-slate-400 uppercase">Connector Type</span>
                <p className="text-sm font-bold text-blue-600 dark:text-blue-400 mt-1">{selectedHospital.connectorType}</p>
              </div>
              <div className="p-4 rounded-2xl bg-slate-50 dark:bg-slate-800">
                <span className="text-[10px] font-bold text-slate-400 uppercase">Sync Status</span>
                <p className="text-sm font-bold text-emerald-600 dark:text-emerald-400 mt-1">{selectedHospital.syncStatus} ({selectedHospital.lastSync})</p>
              </div>
              <div className="p-4 rounded-2xl bg-slate-50 dark:bg-slate-800">
                <span className="text-[10px] font-bold text-slate-400 uppercase">Contact Email</span>
                <p className="text-sm font-semibold text-slate-800 dark:text-slate-200 mt-1">{selectedHospital.contactEmail}</p>
              </div>
            </div>

            <div>
              <h4 className="text-sm font-bold text-slate-900 dark:text-white mb-2">Hospital Departments</h4>
              <div className="flex flex-wrap gap-2">
                {selectedHospital.departments.map(d => (
                  <span key={d} className="px-3 py-1 rounded-xl bg-blue-100 dark:bg-blue-950 text-blue-700 dark:text-blue-300 text-xs font-semibold">
                    {d}
                  </span>
                ))}
              </div>
            </div>
          </div>
        </Modal>
      )}

      {/* Create/Edit Modal */}
      {(isCreateModalOpen || isEditModalOpen) && (
        <Modal
          isOpen={isCreateModalOpen || isEditModalOpen}
          onClose={() => {
            setIsCreateModalOpen(false);
            setIsEditModalOpen(false);
          }}
          title={isCreateModalOpen ? 'Register Hospital Node' : `Edit ${selectedHospital?.name}`}
          subtitle="Configure interoperability connector and capacity telemetry."
        >
          <form
            onSubmit={e => {
              e.preventDefault();
              setIsCreateModalOpen(false);
              setIsEditModalOpen(false);
            }}
            className="space-y-4 text-xs"
          >
            <div>
              <label className="block font-bold text-slate-700 dark:text-slate-300 mb-1">Hospital Name</label>
              <input
                type="text"
                defaultValue={selectedHospital?.name || ''}
                className="w-full p-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800"
                placeholder="e.g. Saint Jude Regional Center"
              />
            </div>
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block font-bold text-slate-700 dark:text-slate-300 mb-1">Node Code</label>
                <input
                  type="text"
                  defaultValue={selectedHospital?.code || ''}
                  className="w-full p-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 font-mono"
                  placeholder="SJM-CENTRAL"
                />
              </div>
              <div>
                <label className="block font-bold text-slate-700 dark:text-slate-300 mb-1">Connector Protocol</label>
                <select
                  defaultValue={selectedHospital?.connectorType || 'FHIR'}
                  className="w-full p-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800"
                >
                  <option value="FHIR">FHIR R4</option>
                  <option value="REST">REST API</option>
                  <option value="Database">SQL Database Direct</option>
                  <option value="CSV">CSV Batch Ingestion</option>
                </select>
              </div>
            </div>
            <div className="pt-4 flex justify-end gap-2">
              <button
                type="button"
                onClick={() => {
                  setIsCreateModalOpen(false);
                  setIsEditModalOpen(false);
                }}
                className="px-4 py-2 rounded-xl bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300 font-semibold"
              >
                Cancel
              </button>
              <button
                type="submit"
                className="px-4 py-2 rounded-xl bg-blue-600 text-white font-bold"
              >
                Save Configuration
              </button>
            </div>
          </form>
        </Modal>
      )}
    </div>
  );
};
