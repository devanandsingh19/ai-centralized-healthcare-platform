import React from 'react';
import { NavLink } from 'react-router-dom';
import {
  LayoutDashboard,
  Building2,
  Stethoscope,
  Users,
  Calendar,
  FileText,
  TestTube2,
  Pill,
  FolderKanban,
  Binary,
  Network,
  Sparkles,
  DatabaseZap,
  ShieldCheck,
  ClipboardList,
  Settings,
  ChevronLeft,
  ChevronRight,
  Activity,
  HeartPulse
} from 'lucide-react';
import { useAuth } from '../../context/AuthContext';

interface SidebarProps {
  collapsed: boolean;
  onToggleCollapse: () => void;
}

interface NavItem {
  name: string;
  path: string;
  icon: React.ElementType;
  badge?: string;
  badgeColor?: string;
  highlight?: boolean;
}

interface NavGroup {
  groupName?: string;
  items: NavItem[];
}

export const Sidebar: React.FC<SidebarProps> = ({ collapsed, onToggleCollapse }) => {
  const { user, isSuperAdmin, isHospitalAdmin, isDoctor, isPatient, isResearcher } = useAuth();

  // Dynamically compute role-scoped navigation groups
  const getNavGroups = (): NavGroup[] => {
    if (isPatient) {
      return [
        {
          items: [
            { name: 'Patient Portal', path: '/', icon: LayoutDashboard }
          ]
        },
        {
          groupName: 'My Health Care',
          items: [
            { name: 'My Appointments', path: '/appointments', icon: Calendar },
            { name: 'Medical Records', path: '/medical-records', icon: FileText },
            { name: 'Lab Results', path: '/laboratory', icon: TestTube2 },
            { name: 'Prescriptions', path: '/prescriptions', icon: Pill },
            { name: 'My Documents', path: '/medical-documents', icon: FolderKanban },
            { name: 'Imaging Studies', path: '/medical-imaging', icon: Binary }
          ]
        },
        {
          groupName: 'Account',
          items: [
            { name: 'Settings', path: '/settings', icon: Settings }
          ]
        }
      ];
    }

    if (isResearcher) {
      return [
        {
          items: [
            { name: 'Research Dashboard', path: '/', icon: LayoutDashboard }
          ]
        },
        {
          groupName: 'Research Informatics',
          items: [
            {
              name: 'Safe Harbor Datasets',
              path: '/research',
              icon: DatabaseZap,
              highlight: true
            },
            { name: 'Research Audit Logs', path: '/audit-logs', icon: ClipboardList }
          ]
        },
        {
          groupName: 'System',
          items: [
            { name: 'Settings', path: '/settings', icon: Settings }
          ]
        }
      ];
    }

    if (isDoctor) {
      return [
        {
          items: [
            { name: 'Clinical Dashboard', path: '/', icon: LayoutDashboard }
          ]
        },
        {
          groupName: 'Patient Care',
          items: [
            { name: 'My Patients', path: '/patients', icon: Users },
            { name: 'Appointments Schedule', path: '/appointments', icon: Calendar },
            { name: 'Encounters & Notes', path: '/medical-records', icon: FileText },
            { name: 'Laboratory Orders', path: '/laboratory', icon: TestTube2 },
            { name: 'Prescriptions & Rx', path: '/prescriptions', icon: Pill },
            { name: 'Medical Documents', path: '/medical-documents', icon: FolderKanban },
            { name: 'Medical Imaging', path: '/medical-imaging', icon: Binary }
          ]
        },
        {
          groupName: 'Clinical Decision Support',
          items: [
            {
              name: 'Clinical AI Insights',
              path: '/ai',
              icon: Sparkles,
              highlight: true
            }
          ]
        },
        {
          groupName: 'System',
          items: [
            { name: 'Audit Logs', path: '/audit-logs', icon: ClipboardList },
            { name: 'Settings', path: '/settings', icon: Settings }
          ]
        }
      ];
    }

    if (isHospitalAdmin) {
      return [
        {
          items: [
            { name: 'Hospital Operations', path: '/', icon: LayoutDashboard }
          ]
        },
        {
          groupName: 'Facility Care & Staff',
          items: [
            { name: 'Facility Doctors', path: '/doctors', icon: Stethoscope },
            { name: 'Hospital Patients', path: '/patients', icon: Users },
            { name: 'Scheduling Roster', path: '/appointments', icon: Calendar },
            { name: 'Laboratory Orders', path: '/laboratory', icon: TestTube2 },
            { name: 'Medical Documents', path: '/medical-documents', icon: FolderKanban },
            { name: 'Medical Imaging', path: '/medical-imaging', icon: Binary }
          ]
        },
        {
          groupName: 'Interoperability & Audit',
          items: [
            {
              name: 'Integration Connectors',
              path: '/integration',
              icon: Network,
              highlight: true
            },
            { name: 'Facility Audit Logs', path: '/audit-logs', icon: ClipboardList },
            { name: 'Settings', path: '/settings', icon: Settings }
          ]
        }
      ];
    }

    // Default: Super Admin
    return [
      {
        items: [
          { name: 'System Dashboard', path: '/', icon: LayoutDashboard }
        ]
      },
      {
        groupName: 'Platform Network',
        items: [
          { name: 'Hospitals', path: '/hospitals', icon: Building2 },
          { name: 'Physicians & Staff', path: '/doctors', icon: Stethoscope },
          { name: 'Master Patient Index', path: '/patients', icon: Users },
          { name: 'System Appointments', path: '/appointments', icon: Calendar },
          { name: 'Clinical Records', path: '/medical-records', icon: FileText },
          { name: 'Laboratory', path: '/laboratory', icon: TestTube2 },
          { name: 'Prescriptions', path: '/prescriptions', icon: Pill },
          { name: 'Medical Documents', path: '/medical-documents', icon: FolderKanban },
          { name: 'Medical Imaging', path: '/medical-imaging', icon: Binary }
        ]
      },
      {
        groupName: 'Platform Core',
        items: [
          {
            name: 'Integration Engine',
            path: '/integration',
            icon: Network,
            highlight: true
          },
          {
            name: 'Clinical AI Engine',
            path: '/ai',
            icon: Sparkles
          },
          {
            name: 'Research Pipeline',
            path: '/research',
            icon: DatabaseZap
          }
        ]
      },
      {
        groupName: 'Governance & Security',
        items: [
          { name: 'Security & IAM', path: '/security', icon: ShieldCheck },
          { name: 'Platform Audit Logs', path: '/audit-logs', icon: ClipboardList },
          { name: 'Settings', path: '/settings', icon: Settings }
        ]
      }
    ];
  };

  const navGroups = getNavGroups();

  const getRoleBadge = () => {
    if (isPatient) return 'Patient Portal';
    if (isResearcher) return 'Research Analytics';
    if (isDoctor) return 'Clinical Care';
    if (isHospitalAdmin) return 'Hospital Operations';
    return 'Platform Governance';
  };

  return (
    <aside
      className={`fixed top-0 left-0 bottom-0 z-30 bg-white dark:bg-slate-900 border-r border-slate-200/90 dark:border-slate-800/90 flex flex-col transition-all duration-300 ease-in-out ${
        collapsed ? 'w-20' : 'w-64'
      }`}
    >
      {/* Branding Header */}
      <div className="h-16 flex items-center justify-between px-4 border-b border-slate-200/80 dark:border-slate-800/80">
        <NavLink to="/" className="flex items-center gap-3 overflow-hidden">
          <div className="w-10 h-10 rounded-xl bg-gradient-to-tr from-blue-700 to-indigo-500 flex items-center justify-center text-white shadow-md shadow-blue-500/20 shrink-0">
            {isPatient ? <HeartPulse className="w-6 h-6" /> : <Activity className="w-6 h-6" />}
          </div>
          {!collapsed && (
            <div className="flex flex-col overflow-hidden">
              <span className="font-bold text-slate-900 dark:text-white tracking-tight text-base leading-tight truncate">
                OmniHealth
              </span>
              <span className="text-[10px] font-semibold tracking-wider text-blue-600 dark:text-blue-400 uppercase truncate">
                {getRoleBadge()}
              </span>
            </div>
          )}
        </NavLink>

        <button
          onClick={onToggleCollapse}
          className="p-1.5 rounded-lg text-slate-400 hover:text-slate-600 dark:hover:text-slate-200 hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors"
          title={collapsed ? 'Expand Sidebar' : 'Collapse Sidebar'}
        >
          {collapsed ? <ChevronRight className="w-5 h-5" /> : <ChevronLeft className="w-5 h-5" />}
        </button>
      </div>

      {/* Navigation list */}
      <div className="flex-1 overflow-y-auto py-4 px-3 space-y-6">
        {navGroups.map((group, gIdx) => (
          <div key={gIdx} className="space-y-1">
            {!collapsed && group.groupName && (
              <h3 className="px-3 text-[11px] font-bold text-slate-400 dark:text-slate-500 uppercase tracking-wider mb-2">
                {group.groupName}
              </h3>
            )}

            {group.items.map((item) => {
              const Icon = item.icon;
              return (
                <NavLink
                  key={item.path}
                  to={item.path}
                  end={item.path === '/'}
                  className={({ isActive }) =>
                    `group relative flex items-center gap-3 px-3 py-2.5 rounded-xl font-medium text-sm transition-all duration-200 ${
                      isActive
                        ? item.highlight
                          ? 'bg-blue-600 text-white shadow-md shadow-blue-500/25 font-semibold'
                          : 'bg-blue-50 dark:bg-blue-950/60 text-blue-700 dark:text-blue-300 font-semibold'
                        : item.highlight
                        ? 'bg-blue-50/70 dark:bg-blue-950/30 text-blue-700 dark:text-blue-400 hover:bg-blue-100/70 border border-blue-200/50 dark:border-blue-800/40'
                        : 'text-slate-600 dark:text-slate-400 hover:bg-slate-100/80 dark:hover:bg-slate-800/70 hover:text-slate-900 dark:hover:text-slate-100'
                    }`
                  }
                  title={collapsed ? item.name : undefined}
                >
                  {({ isActive }) => (
                    <>
                      <Icon
                        className={`w-5 h-5 shrink-0 transition-transform duration-200 group-hover:scale-110 ${
                          isActive
                            ? item.highlight
                              ? 'text-white'
                              : 'text-blue-600 dark:text-blue-400'
                            : item.highlight
                            ? 'text-blue-600 dark:text-blue-400'
                            : 'text-slate-400 dark:text-slate-500 group-hover:text-slate-600 dark:group-hover:text-slate-300'
                        }`}
                      />

                      {!collapsed && (
                        <span className="flex-1 truncate">{item.name}</span>
                      )}

                      {!collapsed && item.badge && (
                        <span
                          className={`text-[10px] font-bold px-2 py-0.5 rounded-full shrink-0 ${
                            item.badgeColor ||
                            (isActive
                              ? 'bg-blue-200/80 text-blue-900 dark:bg-blue-800 dark:text-blue-100'
                              : 'bg-slate-100 text-slate-600 dark:bg-slate-800 dark:text-slate-400')
                          }`}
                        >
                          {item.badge}
                        </span>
                      )}

                      {/* Tooltip in collapsed mode */}
                      {collapsed && (
                        <div className="absolute left-full ml-3 px-2.5 py-1.5 bg-slate-900 text-white text-xs font-semibold rounded-md shadow-xl whitespace-nowrap opacity-0 pointer-events-none group-hover:opacity-100 transition-opacity z-50">
                          {item.name}
                        </div>
                      )}
                    </>
                  )}
                </NavLink>
              );
            })}
          </div>
        ))}
      </div>

      {/* Role & Facility Status Footer */}
      <div className="p-3 border-t border-slate-200/80 dark:border-slate-800/80 bg-slate-50/50 dark:bg-slate-950/40">
        {!collapsed ? (
          <div className="flex items-center justify-between p-2.5 rounded-xl bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700/80 shadow-xs">
            <div className="flex items-center gap-2.5 overflow-hidden">
              <span className="relative flex h-2.5 w-2.5 shrink-0">
                <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75"></span>
                <span className="relative inline-flex rounded-full h-2.5 w-2.5 bg-emerald-500"></span>
              </span>
              <div className="flex flex-col overflow-hidden">
                <span className="text-xs font-semibold text-slate-800 dark:text-slate-200 truncate">
                  {user?.roleDisplayName || 'Authenticated User'}
                </span>
                <span className="text-[10px] text-slate-500 dark:text-slate-400 truncate">
                  {user?.hospitalName || 'Central Platform'}
                </span>
              </div>
            </div>
          </div>
        ) : (
          <div className="flex justify-center p-1" title={`${user?.roleDisplayName}: ${user?.hospitalName}`}>
            <span className="relative flex h-3 w-3">
              <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75"></span>
              <span className="relative inline-flex rounded-full h-3 w-3 bg-emerald-500"></span>
            </span>
          </div>
        )}
      </div>
    </aside>
  );
};
