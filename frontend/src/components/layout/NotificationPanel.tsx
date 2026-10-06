import React from 'react';
import { X, CheckCheck, Trash2, Bell, AlertTriangle, Info, CheckCircle2, TestTube2, Network, Calendar, ShieldAlert } from 'lucide-react';
import { useNotificationsContext } from '../../context/NotificationContext';
import { useNavigate } from 'react-router-dom';

export const NotificationPanel: React.FC = () => {
  const { notifications, isPanelOpen, closePanel, markAsRead, markAllAsRead, clearNotifications } = useNotificationsContext();
  const navigate = useNavigate();

  if (!isPanelOpen) return null;

  const getSeverityIcon = (severity: string, type: string) => {
    if (type === 'lab') return <TestTube2 className="w-5 h-5 text-purple-600 dark:text-purple-400" />;
    if (type === 'connector') return <Network className="w-5 h-5 text-amber-600 dark:text-amber-400" />;
    if (type === 'appointment') return <Calendar className="w-5 h-5 text-blue-600 dark:text-blue-400" />;
    if (severity === 'critical') return <ShieldAlert className="w-5 h-5 text-red-600 dark:text-red-400" />;
    if (severity === 'warning') return <AlertTriangle className="w-5 h-5 text-amber-500" />;
    if (severity === 'success') return <CheckCircle2 className="w-5 h-5 text-emerald-500" />;
    return <Info className="w-5 h-5 text-blue-500" />;
  };

  return (
    <div className="fixed inset-0 z-50 overflow-hidden bg-slate-900/40 backdrop-blur-xs transition-opacity animate-in fade-in duration-200">
      <div className="absolute inset-0" onClick={closePanel} />
      <div className="fixed inset-y-0 right-0 max-w-full flex pl-10">
        <div className="w-screen max-w-md bg-white dark:bg-slate-900 shadow-2xl border-l border-slate-200 dark:border-slate-800 flex flex-col">
          {/* Header */}
          <div className="p-5 border-b border-slate-200 dark:border-slate-800 flex items-center justify-between bg-slate-50/70 dark:bg-slate-950/50">
            <div className="flex items-center gap-2.5">
              <div className="p-2 rounded-xl bg-blue-100 dark:bg-blue-950/80 text-blue-600 dark:text-blue-400">
                <Bell className="w-5 h-5" />
              </div>
              <div>
                <h2 className="text-base font-bold text-slate-900 dark:text-white">Notifications</h2>
                <p className="text-xs text-slate-500 dark:text-slate-400">Real-time enterprise alerts & lab triggers</p>
              </div>
            </div>
            <button
              onClick={closePanel}
              className="p-2 rounded-lg text-slate-400 hover:text-slate-600 dark:hover:text-slate-200 hover:bg-slate-200/60 dark:hover:bg-slate-800 transition-colors"
            >
              <X className="w-5 h-5" />
            </button>
          </div>

          {/* Action bar */}
          {notifications.length > 0 && (
            <div className="px-5 py-2.5 bg-white dark:bg-slate-900 border-b border-slate-100 dark:border-slate-800/80 flex items-center justify-between text-xs">
              <button
                onClick={markAllAsRead}
                className="flex items-center gap-1.5 text-blue-600 dark:text-blue-400 hover:underline font-medium"
              >
                <CheckCheck className="w-4 h-4" />
                <span>Mark all as read</span>
              </button>
              <button
                onClick={clearNotifications}
                className="flex items-center gap-1.5 text-slate-500 hover:text-red-600 dark:hover:text-red-400 font-medium"
              >
                <Trash2 className="w-3.5 h-3.5" />
                <span>Clear all</span>
              </button>
            </div>
          )}

          {/* List */}
          <div className="flex-1 overflow-y-auto p-4 space-y-3">
            {notifications.length === 0 ? (
              <div className="h-full flex flex-col items-center justify-center text-center p-6 text-slate-400">
                <Bell className="w-12 h-12 stroke-1 mb-3 text-slate-300 dark:text-slate-700" />
                <p className="text-sm font-semibold text-slate-600 dark:text-slate-400">No new notifications</p>
                <p className="text-xs text-slate-400 mt-1">All clinical triggers & connector events cleared.</p>
              </div>
            ) : (
              notifications.map((item) => (
                <div
                  key={item.id}
                  onClick={() => {
                    markAsRead(item.id);
                    if (item.link) {
                      closePanel();
                      navigate(item.link);
                    }
                  }}
                  className={`p-4 rounded-2xl border transition-all cursor-pointer relative group ${
                    !item.read
                      ? 'bg-blue-50/50 dark:bg-blue-950/20 border-blue-200 dark:border-blue-800/60 shadow-xs'
                      : 'bg-white dark:bg-slate-800/50 border-slate-200/80 dark:border-slate-800 hover:border-slate-300 dark:hover:border-slate-700'
                  }`}
                >
                  <div className="flex gap-3">
                    <div className="p-2 rounded-xl bg-white dark:bg-slate-800 shadow-2xs shrink-0 self-start">
                      {getSeverityIcon(item.severity, item.type)}
                    </div>
                    <div className="flex-1 min-w-0">
                      <div className="flex items-start justify-between gap-2">
                        <h4 className="text-xs font-bold text-slate-900 dark:text-white leading-tight">
                          {item.title}
                        </h4>
                        <span className="text-[10px] text-slate-400 whitespace-nowrap">{item.timestamp}</span>
                      </div>
                      <p className="text-xs text-slate-600 dark:text-slate-300 mt-1 leading-relaxed">
                        {item.message}
                      </p>
                    </div>
                  </div>
                  {!item.read && (
                    <span className="absolute top-3 right-3 w-2 h-2 rounded-full bg-blue-600 dark:bg-blue-400" />
                  )}
                </div>
              ))
            )}
          </div>
        </div>
      </div>
    </div>
  );
};
