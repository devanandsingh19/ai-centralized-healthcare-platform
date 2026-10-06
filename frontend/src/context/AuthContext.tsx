import React, { createContext, useContext, useState } from 'react';
import { apiClient } from '../services/apiClient';

export interface UserProfile {
  id: string;
  name: string;
  email: string;
  role: 'Administrator' | 'Physician' | 'Nurse' | 'Lab Technician' | 'Auditor';
  title: string;
  hospitalName: string;
  avatar: string;
}

interface AuthContextType {
  user: UserProfile | null;
  isAuthenticated: boolean;
  login: (email: string, password?: string, rememberMe?: boolean) => Promise<boolean>;
  logout: () => void;
}

const defaultUser: UserProfile = {
  id: 'usr-admin-1',
  name: 'Dr. Alexandra Vance',
  email: 'alexandra.vance@central-health.org',
  role: 'Administrator',
  title: 'Chief Medical Information Officer & Platform Admin',
  hospitalName: 'Saint Jude Central Medical Center',
  avatar: 'https://images.unsplash.com/photo-1559839734-2b71ea197ec2?auto=format&fit=crop&q=80&w=200'
};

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

    // Call real /auth/me endpoint to load actual user identity and RBAC roles
    const meRes = await apiClient.get('/auth/me');
    const me = meRes.data;

    const roleName = me.roles?.[0]?.name || 'doctor';
    let mappedRole: UserProfile['role'] = 'Physician';
    if (roleName === 'super_admin' || roleName === 'hospital_admin') {
      mappedRole = 'Administrator';
    } else if (roleName === 'researcher') {
      mappedRole = 'Auditor';
    }

    const authenticatedUser: UserProfile = {
      id: me.id,
      name: `${me.first_name} ${me.last_name}`,
      email: me.email,
      role: mappedRole,
      title: me.roles?.[0]?.display_name || (roleName === 'doctor' ? 'Attending Physician' : 'System Staff'),
      hospitalName: 'All India Central Medical Institute',
      avatar: 'https://images.unsplash.com/photo-1559839734-2b71ea197ec2?auto=format&fit=crop&q=80&w=200',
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

  return (
    <AuthContext.Provider value={{ user, isAuthenticated: !!user, login, logout }}>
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
