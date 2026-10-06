import React from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { ThemeProvider } from './context/ThemeContext';
import { AuthProvider, useAuth } from './context/AuthContext';
import { NotificationProvider } from './context/NotificationContext';
import { Layout } from './components/layout/Layout';
import { Login } from './pages/Login';
import { Dashboard } from './pages/Dashboard';
import { Hospitals } from './pages/Hospitals';
import { Doctors } from './pages/Doctors';
import { Patients } from './pages/Patients';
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
                  <Route path="hospitals" element={<Hospitals />} />
                  <Route path="doctors" element={<Doctors />} />
                  <Route path="patients" element={<Patients />} />
                  <Route path="appointments" element={<Dashboard />} />
                  <Route path="medical-records" element={<MedicalRecords />} />
                  <Route path="laboratory" element={<Laboratory />} />
                  <Route path="prescriptions" element={<Prescriptions />} />
                  <Route path="medical-documents" element={<MedicalDocuments />} />
                  <Route path="medical-imaging" element={<MedicalImaging />} />
                  <Route path="integration" element={<IntegrationEngine />} />
                  <Route path="ai" element={<AiModule />} />
                  <Route path="research" element={<ResearchModule />} />
                  <Route path="security" element={<Security />} />
                  <Route path="audit-logs" element={<Security />} />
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
