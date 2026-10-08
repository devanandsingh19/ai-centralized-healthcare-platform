import React from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { ThemeProvider } from './context/ThemeContext';
import { AuthProvider, useAuth, SystemRole } from './context/AuthContext';
import { NotificationProvider } from './context/NotificationContext';
import { Layout } from './components/layout/Layout';
import { Login } from './pages/Login';
import { Dashboard } from './pages/Dashboard';
import { Hospitals } from './pages/Hospitals';
import { Doctors } from './pages/Doctors';
import { Patients } from './pages/Patients';
import { Appointments } from './pages/Appointments';
import { MedicalRecords } from './pages/MedicalRecords';
import { Laboratory } from './pages/Laboratory';
import { Prescriptions } from './pages/Prescriptions';
import { MedicalDocuments } from './pages/MedicalDocuments';
import { MedicalImaging } from './pages/MedicalImaging';
import { IntegrationEngine } from './pages/IntegrationEngine';
import { AiModule } from './pages/AiModule';
import { ResearchModule } from './pages/ResearchModule';
import { Security } from './pages/Security';
import { Settings } from './pages/Settings';

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      refetchOnWindowFocus: false,
      staleTime: 1000 * 60 * 5, // 5 mins
    },
  },
});

const ProtectedRoute: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { isAuthenticated } = useAuth();
  if (!isAuthenticated) {
    return <Navigate to="/login" replace />;
  }
  return <>{children}</>;
};

const RoleRoute: React.FC<{
  allowedRoles: SystemRole[];
  children: React.ReactNode;
}> = ({ allowedRoles, children }) => {
  const { user } = useAuth();
  if (!user || !user.role || !allowedRoles.includes(user.role)) {
    return <Navigate to="/" replace />;
  }
  return <>{children}</>;
};

export const App: React.FC = () => {
  return (
    <QueryClientProvider client={queryClient}>
      <ThemeProvider>
        <AuthProvider>
          <NotificationProvider>
            <BrowserRouter>
              <Routes>
                <Route path="/login" element={<Login />} />
                <Route
                  path="/"
                  element={
                    <ProtectedRoute>
                      <Layout />
                    </ProtectedRoute>
                  }
                >
                  <Route index element={<Dashboard />} />
                  <Route
                    path="hospitals"
                    element={
                      <RoleRoute allowedRoles={['super_admin', 'hospital_admin']}>
                        <Hospitals />
                      </RoleRoute>
                    }
                  />
                  <Route
                    path="doctors"
                    element={
                      <RoleRoute allowedRoles={['super_admin', 'hospital_admin', 'doctor']}>
                        <Doctors />
                      </RoleRoute>
                    }
                  />
                  <Route
                    path="patients"
                    element={
                      <RoleRoute allowedRoles={['super_admin', 'hospital_admin', 'doctor']}>
                        <Patients />
                      </RoleRoute>
                    }
                  />
                  <Route
                    path="appointments"
                    element={
                      <RoleRoute allowedRoles={['super_admin', 'hospital_admin', 'doctor', 'patient']}>
                        <Appointments />
                      </RoleRoute>
                    }
                  />
                  <Route
                    path="medical-records"
                    element={
                      <RoleRoute allowedRoles={['super_admin', 'hospital_admin', 'doctor', 'patient']}>
                        <MedicalRecords />
                      </RoleRoute>
                    }
                  />
                  <Route
                    path="laboratory"
                    element={
                      <RoleRoute allowedRoles={['super_admin', 'hospital_admin', 'doctor', 'patient']}>
                        <Laboratory />
                      </RoleRoute>
                    }
                  />
                  <Route
                    path="prescriptions"
                    element={
                      <RoleRoute allowedRoles={['super_admin', 'hospital_admin', 'doctor', 'patient']}>
                        <Prescriptions />
                      </RoleRoute>
                    }
                  />
                  <Route
                    path="medical-documents"
                    element={
                      <RoleRoute allowedRoles={['super_admin', 'hospital_admin', 'doctor', 'patient']}>
                        <MedicalDocuments />
                      </RoleRoute>
                    }
                  />
                  <Route
                    path="medical-imaging"
                    element={
                      <RoleRoute allowedRoles={['super_admin', 'hospital_admin', 'doctor', 'patient']}>
                        <MedicalImaging />
                      </RoleRoute>
                    }
                  />
                  <Route
                    path="integration"
                    element={
                      <RoleRoute allowedRoles={['super_admin', 'hospital_admin']}>
                        <IntegrationEngine />
                      </RoleRoute>
                    }
                  />
                  <Route
                    path="ai"
                    element={
                      <RoleRoute allowedRoles={['super_admin', 'hospital_admin', 'doctor']}>
                        <AiModule />
                      </RoleRoute>
                    }
                  />
                  <Route
                    path="research"
                    element={
                      <RoleRoute allowedRoles={['super_admin', 'researcher']}>
                        <ResearchModule />
                      </RoleRoute>
                    }
                  />
                  <Route
                    path="security"
                    element={
                      <RoleRoute allowedRoles={['super_admin', 'hospital_admin']}>
                        <Security />
                      </RoleRoute>
                    }
                  />
                  <Route
                    path="audit-logs"
                    element={
                      <RoleRoute allowedRoles={['super_admin', 'hospital_admin', 'researcher']}>
                        <Security />
                      </RoleRoute>
                    }
                  />
                  <Route path="settings" element={<Settings />} />
                  <Route path="*" element={<Navigate to="/" replace />} />
                </Route>
              </Routes>
            </BrowserRouter>
          </NotificationProvider>
        </AuthProvider>
      </ThemeProvider>
    </QueryClientProvider>
  );
};

export default App;
