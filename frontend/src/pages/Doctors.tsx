import React, { useState } from 'react';
import {
  Stethoscope,
  Search,
  Filter,
  Star,
  Mail,
  Phone,
  Building2,
  Calendar,
  Users,
  Award,
  CheckCircle2,
  Plus
} from 'lucide-react';
import { useDoctors } from '../services/api';
import { Doctor } from '../types';
import { Badge } from '../components/common/Badge';
import { Modal } from '../components/common/Modal';

export const Doctors: React.FC = () => {
  const { data: doctors, isLoading } = useDoctors();
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedSpecialty, setSelectedSpecialty] = useState('ALL');
  const [selectedDoctor, setSelectedDoctor] = useState<Doctor | null>(null);
  const [isAddDoctorModalOpen, setIsAddDoctorModalOpen] = useState(false);

  const filteredDoctors = (doctors || []).filter(doc => {
    const matchesSearch =
      doc.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
      doc.specialization.toLowerCase().includes(searchQuery.toLowerCase()) ||
      doc.hospitalName.toLowerCase().includes(searchQuery.toLowerCase());
    const matchesSpecialty = selectedSpecialty === 'ALL' || doc.department === selectedSpecialty;
    return matchesSearch && matchesSpecialty;
  });

  return (
    <div className="space-y-8 animate-in fade-in duration-200">
      {/* Page Title */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold text-slate-900 dark:text-white tracking-tight">
            Attending Medical Staff Directory
          </h1>
          <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">
            Multi-specialty physicians, credentials, availability rosters, and hospital affiliations.
          </p>
        </div>

        <button
          onClick={() => setIsAddDoctorModalOpen(true)}
          className="px-4 py-2.5 rounded-xl bg-blue-600 hover:bg-blue-700 text-white font-bold text-xs shadow-md shadow-blue-500/20 transition-all flex items-center gap-2 self-start sm:self-auto"
        >
          <Plus className="w-4 h-4" />
          <span>Add Attending Physician</span>
        </button>
      </div>

      {/* Filter Toolbar */}
      <div className="p-4 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 flex flex-col md:flex-row items-center justify-between gap-4">
        <div className="relative w-full md:w-80">
          <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-3" />
          <input
            type="text"
            value={searchQuery}
            onChange={e => setSearchQuery(e.target.value)}
            placeholder="Search physician name, specialty, hospital..."
            className="w-full pl-10 pr-4 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-slate-900 dark:text-white text-xs focus:outline-none focus:ring-2 focus:ring-blue-500"
          />
        </div>

        <div className="flex items-center gap-3 w-full md:w-auto overflow-x-auto pb-1 md:pb-0">
          <Filter className="w-4 h-4 text-slate-400 shrink-0" />
          {['ALL', 'Cardiology', 'Neurology', 'Pulmonology', 'Emergency'].map(spec => (
            <button
              key={spec}
              onClick={() => setSelectedSpecialty(spec)}
              className={`px-3 py-1.5 rounded-xl text-xs font-semibold whitespace-nowrap transition-colors ${
                selectedSpecialty === spec
                  ? 'bg-blue-600 text-white shadow-xs'
                  : 'bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-400 hover:bg-slate-200 dark:hover:bg-slate-700'
              }`}
            >
              {spec}
            </button>
          ))}
        </div>
      </div>

      {/* Doctors Grid */}
      {isLoading ? (
        <div className="py-12 text-center text-slate-400 text-sm">Loading staff directory...</div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-2 gap-6">
          {filteredDoctors.map(doc => (
            <div
              key={doc.id}
              className="p-6 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs hover:shadow-md transition-all flex flex-col justify-between space-y-4"
            >
              <div>
                <div className="flex items-start gap-4">
                  <img
                    src={doc.avatar}
                    alt={doc.name}
                    className="w-16 h-16 rounded-2xl object-cover ring-2 ring-blue-500/20 shadow-md shrink-0"
                  />
                  <div className="flex-1 min-w-0">
                    <div className="flex items-start justify-between gap-2">
                      <h3 className="font-extrabold text-base text-slate-900 dark:text-white leading-tight truncate">
                        {doc.name}
                      </h3>
                      <Badge variant={doc.status === 'Available' ? 'success' : 'warning'} size="sm">
                        {doc.status}
                      </Badge>
                    </div>
                    <p className="text-xs font-semibold text-blue-600 dark:text-blue-400 mt-0.5">
                      {doc.title}
                    </p>
                    <p className="text-xs text-slate-500 dark:text-slate-400 mt-1 flex items-center gap-1.5 truncate">
                      <Building2 className="w-3.5 h-3.5 text-slate-400 shrink-0" />
                      <span>{doc.hospitalName}</span>
                    </p>
                  </div>
                </div>

                {/* Rating & Patients Summary */}
                <div className="mt-4 p-3 rounded-2xl bg-slate-50 dark:bg-slate-800/60 border border-slate-200/70 dark:border-slate-700/60 grid grid-cols-3 gap-2 text-center text-xs">
                  <div>
                    <span className="text-[10px] text-slate-400 font-bold uppercase">Rating</span>
                    <p className="font-bold text-amber-500 flex items-center justify-center gap-1 mt-0.5">
                      <Star className="w-3.5 h-3.5 fill-amber-400" />
                      <span>{doc.rating}</span>
                    </p>
                  </div>
                  <div>
                    <span className="text-[10px] text-slate-400 font-bold uppercase">Active Patients</span>
                    <p className="font-bold text-slate-900 dark:text-white mt-0.5">{doc.totalPatients}</p>
                  </div>
                  <div>
                    <span className="text-[10px] text-slate-400 font-bold uppercase">License</span>
                    <p className="font-mono text-[10px] font-bold text-slate-700 dark:text-slate-300 truncate mt-0.5">
                      {doc.licenseNumber}
                    </p>
                  </div>
                </div>

                {/* Availability Schedule */}
                <div className="mt-3 text-xs flex items-center gap-2 text-slate-600 dark:text-slate-300">
                  <Calendar className="w-4 h-4 text-blue-500 shrink-0" />
                  <span className="truncate">{doc.availability}</span>
                </div>
              </div>

              {/* Action */}
              <div className="pt-4 border-t border-slate-100 dark:border-slate-800 flex items-center justify-between">
                <div className="flex items-center gap-3 text-xs text-slate-500">
                  <span className="flex items-center gap-1">
                    <Mail className="w-3.5 h-3.5 text-slate-400" />
                    <span className="truncate max-w-[140px]">{doc.email}</span>
                  </span>
                </div>

                <button
                  onClick={() => setSelectedDoctor(doc)}
                  className="px-3.5 py-1.5 rounded-xl bg-blue-50 dark:bg-blue-950 text-blue-600 dark:text-blue-400 hover:bg-blue-100 font-bold text-xs transition-colors"
                >
                  View Profile
                </button>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Doctor Profile Modal */}
      {selectedDoctor && (
        <Modal
          isOpen={!!selectedDoctor}
          onClose={() => setSelectedDoctor(null)}
          title={selectedDoctor.name}
          subtitle={`${selectedDoctor.specialization} • ${selectedDoctor.hospitalName}`}
        >
          <div className="space-y-6">
            <div className="flex items-center gap-4">
              <img
                src={selectedDoctor.avatar}
                alt={selectedDoctor.name}
                className="w-20 h-20 rounded-2xl object-cover ring-2 ring-blue-500/20"
              />
              <div>
                <h3 className="text-lg font-bold text-slate-900 dark:text-white">{selectedDoctor.name}</h3>
                <p className="text-xs font-semibold text-blue-600 dark:text-blue-400">{selectedDoctor.title}</p>
                <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">License: {selectedDoctor.licenseNumber}</p>
              </div>
            </div>

            <div className="grid grid-cols-2 gap-4 text-xs">
              <div className="p-4 rounded-2xl bg-slate-50 dark:bg-slate-800">
                <span className="text-[10px] font-bold text-slate-400 uppercase">Hospital Affiliation</span>
                <p className="font-bold text-slate-800 dark:text-slate-200 mt-1">{selectedDoctor.hospitalName}</p>
              </div>
              <div className="p-4 rounded-2xl bg-slate-50 dark:bg-slate-800">
                <span className="text-[10px] font-bold text-slate-400 uppercase">Department</span>
                <p className="font-bold text-slate-800 dark:text-slate-200 mt-1">{selectedDoctor.department}</p>
              </div>
            </div>
          </div>
        </Modal>
      )}

      {/* Add Doctor Modal */}
      {isAddDoctorModalOpen && (
        <Modal
          isOpen={isAddDoctorModalOpen}
          onClose={() => setIsAddDoctorModalOpen(false)}
          title="Register Physician Profile"
          subtitle="Add attending physician to multi-hospital EHR roster."
        >
          <form
            onSubmit={e => {
              e.preventDefault();
              setIsAddDoctorModalOpen(false);
            }}
            className="space-y-4 text-xs"
          >
            <div>
              <label className="block font-bold text-slate-700 dark:text-slate-300 mb-1">Physician Full Name</label>
              <input
                type="text"
                placeholder="Dr. Jonathan Reed, MD"
                className="w-full p-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800"
              />
            </div>
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block font-bold text-slate-700 dark:text-slate-300 mb-1">Specialization</label>
                <input
                  type="text"
                  placeholder="Interventional Cardiology"
                  className="w-full p-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800"
                />
              </div>
              <div>
                <label className="block font-bold text-slate-700 dark:text-slate-300 mb-1">License Number</label>
                <input
                  type="text"
                  placeholder="MA-LIC-998124"
                  className="w-full p-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 font-mono"
                />
              </div>
            </div>
            <div className="pt-4 flex justify-end gap-2">
              <button
                type="button"
                onClick={() => setIsAddDoctorModalOpen(false)}
                className="px-4 py-2 rounded-xl bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300 font-semibold"
              >
                Cancel
              </button>
              <button type="submit" className="px-4 py-2 rounded-xl bg-blue-600 text-white font-bold">
                Create Staff Entry
              </button>
            </div>
          </form>
        </Modal>
      )}
    </div>
  );
};
