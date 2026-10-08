import React from 'react';
import { useAuth } from '../context/AuthContext';
import { PatientPortalDashboardView } from '../components/dashboard/PatientPortalDashboardView';
import { ResearcherDashboardView } from '../components/dashboard/ResearcherDashboardView';
import { DoctorDashboardView } from '../components/dashboard/DoctorDashboardView';
import { HospitalAdminDashboardView } from '../components/dashboard/HospitalAdminDashboardView';
import { AdminDashboardView } from '../components/dashboard/AdminDashboardView';

export const Dashboard: React.FC = () => {
  const { user, isPatient, isResearcher, isDoctor, isHospitalAdmin, isSuperAdmin } = useAuth();

  // Role-aware dashboard routing
  if (isPatient) {
    return <PatientPortalDashboardView />;
  }

  if (isResearcher) {
    return <ResearcherDashboardView />;
  }

  if (isDoctor) {
    return <DoctorDashboardView />;
  }

  if (isHospitalAdmin) {
    return <HospitalAdminDashboardView />;
  }

  // Super Admin or Platform Default
  return <AdminDashboardView />;
};

export default Dashboard;
