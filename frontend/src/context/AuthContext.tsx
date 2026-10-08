import React, { createContext, useContext, useState } from 'react';
import { apiClient } from '../services/apiClient';

export type SystemRole = 'super_admin' | 'hospital_admin' | 'doctor' | 'patient' | 'researcher';

export interface UserProfile {
  id: string;
  name: string;
  email: string;
  role: SystemRole;
  roleDisplayName: string;
  title: string;
  hospitalName: string;
  hospitalId: string | null;
  patientId: string | null;
  permissions: string[];
  avatar: string;
}

interface AuthContextType {
  user: UserProfile | null;
  isAuthenticated: boolean;
  isSuperAdmin: boolean;
  isHospitalAdmin: boolean;
  isDoctor: boolean;
  isPatient: boolean;
  isResearcher: boolean;
  login: (email: string, password?: string, rememberMe?: boolean) => Promise<boolean>;
  logout: () => void;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<UserProfile | null>(() => {
    const savedUser = localStorage.getItem('auth_user');
    const token = localStorage.getItem('auth_token');
    if (savedUser && token) {
      try {
        return JSON.parse(savedUser);
      } catch {
        return null;
      }
    }
    return null;
  });

  const login = async (email: string, password?: string, rememberMe?: boolean): Promise<boolean> => {
    // Call real backend authentication endpoint
    const res = await apiClient.post('/auth/login', {
      username: email,
      password: password || '',
    });

    if (!res.data?.access_token) {
      throw new Error('Authentication failed: no access token returned');
    }

    const token = res.data.access_token;
    localStorage.setItem('auth_token', token);

    // Call real /auth/me endpoint to load actual user identity, hospital_id, patient_id, and RBAC roles
    const meRes = await apiClient.get('/auth/me');
    const me = meRes.data;

    const rawRole = (me.roles?.[0]?.name || 'doctor').toLowerCase();
    let mappedRole: SystemRole = 'doctor';
    let roleDisplayName = 'Attending Physician';
    let title = 'Clinical Physician';

    if (rawRole.includes('super_admin') || (rawRole.includes('admin') && !rawRole.includes('hospital'))) {
      mappedRole = 'super_admin';
      roleDisplayName = 'Platform Administrator';
      title = 'Super Administrator';
    } else if (rawRole.includes('hospital_admin')) {
      mappedRole = 'hospital_admin';
      roleDisplayName = 'Hospital Administrator';
      title = 'Facility Operations Director';
    } else if (rawRole.includes('patient')) {
      mappedRole = 'patient';
      roleDisplayName = 'Registered Patient';
      title = 'Patient Portal User';
    } else if (rawRole.includes('researcher')) {
      mappedRole = 'researcher';
      roleDisplayName = 'Research Scientist';
      title = 'Clinical Informatics Researcher';
    } else if (rawRole.includes('doctor')) {
      mappedRole = 'doctor';
      roleDisplayName = 'Attending Physician';
      title = 'Specialist Physician';
    }

    const hospitalName = me.hospital_id
      ? (String(me.hospital_id).startsWith('b932') ? 'City Memorial General Hospital' : 'Apex Regional Healthcare Center')
      : 'Central Healthcare Platform';

    const authenticatedUser: UserProfile = {
      id: me.id,
      name: `${me.first_name || ''} ${me.last_name || ''}`.trim() || me.email,
      email: me.email,
      role: mappedRole,
      roleDisplayName: roleDisplayName,
      title: title,
      hospitalName: hospitalName,
      hospitalId: me.hospital_id || null,
      patientId: me.patient_id || null,
      permissions: me.permissions || [],
      avatar: me.avatar_url || 'https://images.unsplash.com/photo-1559839734-2b71ea197ec2?auto=format&fit=crop&q=80&w=200',
    };

    setUser(authenticatedUser);
    localStorage.setItem('auth_user', JSON.stringify(authenticatedUser));
    return true;
  };

  const logout = () => {
    setUser(null);
    localStorage.removeItem('auth_token');
    localStorage.removeItem('auth_user');
  };

  const isSuperAdmin = user?.role === 'super_admin';
  const isHospitalAdmin = user?.role === 'hospital_admin';
  const isDoctor = user?.role === 'doctor';
  const isPatient = user?.role === 'patient';
  const isResearcher = user?.role === 'researcher';

  return (
    <AuthContext.Provider
      value={{
        user,
        isAuthenticated: !!user,
        isSuperAdmin,
        isHospitalAdmin,
        isDoctor,
        isPatient,
        isResearcher,
        login,
        logout,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
};
