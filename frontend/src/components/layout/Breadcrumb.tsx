import React from 'react';
import { useLocation, Link } from 'react-router-dom';
import { ChevronRight, Home } from 'lucide-react';

const pathNameMap: Record<string, string> = {
  '': 'Dashboard',
  'dashboard': 'Enterprise Dashboard',
  'hospitals': 'Hospital Network',
  'doctors': 'Medical Staff & Physicians',
  'patients': 'Master Patient Index (MPI)',
  'appointments': 'Appointment Schedule',
  'medical-records': 'SOAP & Clinical Records',
  'laboratory': 'Laboratory Diagnostics',
  'prescriptions': 'E-Prescriptions & Pharmacy',
  'medical-documents': 'Medical Documents',
  'medical-imaging': 'Medical Imaging & DICOM',
  'integration': 'Integration Engine',
  'ai': 'AI Intelligence Hub',
  'research': 'Clinical Research & Data Hub',
  'security': 'Security & Compliance',
  'audit-logs': 'Audit Logs',
  'settings': 'System Settings',
  'profile': 'User Profile'
};

export const Breadcrumb: React.FC = () => {
  const location = useLocation();
  const pathnames = location.pathname.split('/').filter((x) => x);

  return (
    <nav className="flex items-center text-sm font-medium text-slate-500 dark:text-slate-400 py-3 px-6 bg-white/60 dark:bg-slate-900/60 border-b border-slate-200/80 dark:border-slate-800/80 backdrop-blur-sm transition-colors">
      <Link
        to="/"
        className="flex items-center gap-1.5 hover:text-blue-600 dark:hover:text-blue-400 transition-colors"
      >
        <Home className="w-4 h-4 text-blue-600 dark:text-blue-400" />
        <span>Enterprise</span>
      </Link>

      {pathnames.length === 0 && (
        <>
          <ChevronRight className="w-4 h-4 mx-1.5 text-slate-400 dark:text-slate-600" />
          <span className="text-slate-900 dark:text-slate-100 font-semibold">Dashboard</span>
        </>
      )}

      {pathnames.map((value, index) => {
        const to = `/${pathnames.slice(0, index + 1).join('/')}`;
        const isLast = index === pathnames.length - 1;
        const displayName = pathNameMap[value] || value.charAt(0).toUpperCase() + value.slice(1);

        return (
          <React.Fragment key={to}>
            <ChevronRight className="w-4 h-4 mx-1.5 text-slate-400 dark:text-slate-600" />
            {isLast ? (
              <span className="text-slate-900 dark:text-slate-100 font-semibold">{displayName}</span>
            ) : (
              <Link to={to} className="hover:text-blue-600 dark:hover:text-blue-400 transition-colors">
                {displayName}
              </Link>
            )}
          </React.Fragment>
        );
      })}
    </nav>
  );
};
