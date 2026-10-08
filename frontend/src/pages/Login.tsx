import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useForm } from 'react-hook-form';
import { Activity, Lock, Mail, ShieldCheck, CheckCircle2, ArrowRight, Hospital as HospitalIcon } from 'lucide-react';
import { useAuth } from '../context/AuthContext';

interface LoginFormInputs {
  email: string;
  password?: string;
  rememberMe?: boolean;
}

export const Login: React.FC = () => {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [errorMsg, setErrorMsg] = useState('');
  const [isForgotPasswordOpen, setIsForgotPasswordOpen] = useState(false);
  const [resetEmailSent, setResetEmailSent] = useState(false);

  const {
    register,
    handleSubmit,
    setValue,
    formState: { errors, isSubmitting }
  } = useForm<LoginFormInputs>({
    defaultValues: {
      email: 'doctor1@centralhealth.local',
      password: 'DoctorDemo#2026!Care',
      rememberMe: true
    }
  });

  const onSubmit = async (data: LoginFormInputs) => {
    try {
      setErrorMsg('');
      const success = await login(data.email, data.password, data.rememberMe);
      if (success) {
        navigate('/');
      }
    } catch {
      setErrorMsg('Invalid credentials or authentication error.');
    }
  };

  const handleQuickDemoLogin = (email: string, password: string) => {
    setValue('email', email);
    setValue('password', password);
    login(email, password, true).then(() => navigate('/'));
  };

  return (
    <div className="min-h-screen bg-slate-900 flex items-center justify-center p-4 md:p-8 font-sans">
      <div className="w-full max-w-5xl grid grid-cols-1 lg:grid-cols-12 rounded-3xl overflow-hidden shadow-2xl border border-slate-800 bg-slate-900/90">
        
        {/* Left Branding & Illustration (5 cols) */}
        <div className="lg:col-span-5 bg-gradient-to-br from-blue-700 via-indigo-700 to-slate-900 p-8 md:p-12 text-white flex flex-col justify-between relative overflow-hidden">
          {/* Subtle background glow */}
          <div className="absolute top-0 right-0 -mt-10 -mr-10 w-64 h-64 bg-blue-400/20 rounded-full blur-3xl" />
          <div className="absolute bottom-0 left-0 -mb-10 -ml-10 w-64 h-64 bg-indigo-500/20 rounded-full blur-3xl" />

          {/* Top Brand */}
          <div className="relative z-10">
            <div className="flex items-center gap-3">
              <div className="w-12 h-12 rounded-2xl bg-white/10 backdrop-blur-md flex items-center justify-center border border-white/20 shadow-lg">
                <Activity className="w-7 h-7 text-blue-200" />
              </div>
              <div>
                <h1 className="text-2xl font-extrabold tracking-tight">OmniHealth</h1>
                <p className="text-xs font-semibold text-blue-200 uppercase tracking-widest">Enterprise Platform</p>
              </div>
            </div>
          </div>

          {/* Hospital Illustration Card */}
          <div className="my-8 relative z-10 p-6 rounded-2xl bg-white/10 backdrop-blur-md border border-white/15 shadow-xl">
            <div className="flex items-center gap-3 mb-4">
              <HospitalIcon className="w-8 h-8 text-blue-300" />
              <div>
                <h3 className="font-bold text-sm text-white">Centralized Interoperability</h3>
                <p className="text-xs text-blue-100">Sprint 6 Multi-Node Federated EHR</p>
              </div>
            </div>
            <div className="space-y-2 text-xs text-blue-100/90">
              <div className="flex items-center gap-2">
                <CheckCircle2 className="w-4 h-4 text-emerald-300 shrink-0" />
                <span>HL7 v2 & FHIR R4 Real-time Connectors</span>
              </div>
              <div className="flex items-center gap-2">
                <CheckCircle2 className="w-4 h-4 text-emerald-300 shrink-0" />
                <span>Master Patient Index (MPI) Merge engine</span>
              </div>
              <div className="flex items-center gap-2">
                <CheckCircle2 className="w-4 h-4 text-emerald-300 shrink-0" />
                <span>HIPAA-Compliant Break-Glass Security</span>
              </div>
            </div>
          </div>

          {/* Footer Info */}
          <div className="relative z-10 text-xs text-blue-200/80 border-t border-white/10 pt-4 flex items-center justify-between">
            <span>Enterprise System v6.2.0</span>
            <span className="font-medium">Ready for Review</span>
          </div>
        </div>

        {/* Right Form Area (7 cols) */}
        <div className="lg:col-span-7 bg-white dark:bg-slate-900 p-8 md:p-12 flex flex-col justify-between">
          <div>
            <div className="mb-8">
              <h2 className="text-2xl font-bold text-slate-900 dark:text-white tracking-tight">
                Sign in to Enterprise Portal
              </h2>
              <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
                Enter your credentials to access the centralized healthcare platform.
              </p>
            </div>

            {errorMsg && (
              <div className="mb-6 p-4 rounded-xl bg-rose-50 dark:bg-rose-950/60 border border-rose-200 dark:border-rose-800 text-rose-700 dark:text-rose-300 text-xs font-semibold">
                {errorMsg}
              </div>
            )}

            <form onSubmit={handleSubmit(onSubmit)} className="space-y-5">
              <div>
                <label className="block text-xs font-bold text-slate-700 dark:text-slate-300 uppercase tracking-wider mb-2">
                  Hospital Email
                </label>
                <div className="relative">
                  <Mail className="w-5 h-5 text-slate-400 absolute left-3.5 top-3" />
                  <input
                    type="email"
                    {...register('email', { required: 'Email is required' })}
                    className="w-full pl-11 pr-4 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-slate-900 dark:text-white text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                    placeholder="doctor@hospital.org"
                  />
                </div>
                {errors.email && (
                  <p className="text-xs text-rose-500 mt-1">{errors.email.message}</p>
                )}
              </div>

              <div>
                <label className="block text-xs font-bold text-slate-700 dark:text-slate-300 uppercase tracking-wider mb-2">
                  Password
                </label>
                <div className="relative">
                  <Lock className="w-5 h-5 text-slate-400 absolute left-3.5 top-3" />
                  <input
                    type="password"
                    {...register('password', { required: 'Password is required' })}
                    className="w-full pl-11 pr-4 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-slate-900 dark:text-white text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                    placeholder="••••••••••••"
                  />
                </div>
                {errors.password && (
                  <p className="text-xs text-rose-500 mt-1">{errors.password.message}</p>
                )}
              </div>

              <div className="flex items-center justify-between text-xs">
                <label className="flex items-center gap-2 cursor-pointer text-slate-600 dark:text-slate-400 font-medium">
                  <input
                    type="checkbox"
                    {...register('rememberMe')}
                    className="w-4 h-4 rounded text-blue-600 focus:ring-blue-500 border-slate-300 dark:border-slate-700"
                  />
                  <span>Remember Me</span>
                </label>
                <button
                  type="button"
                  onClick={() => setIsForgotPasswordOpen(true)}
                  className="text-blue-600 dark:text-blue-400 hover:underline font-semibold"
                >
                  Forgot Password?
                </button>
              </div>

              <button
                type="submit"
                disabled={isSubmitting}
                className="w-full py-3 px-6 rounded-xl bg-blue-600 hover:bg-blue-700 text-white font-bold text-sm shadow-md shadow-blue-500/25 transition-all flex items-center justify-center gap-2"
              >
                <span>Sign In to Dashboard</span>
                <ArrowRight className="w-4 h-4" />
              </button>
            </form>

            {/* Presentation Quick Login Preset Buttons */}
            <div className="mt-8 pt-6 border-t border-slate-200 dark:border-slate-800">
              <p className="text-xs font-bold text-slate-400 uppercase tracking-wider mb-3">
                Select Persona for Real Role-Based Evaluation
              </p>
              <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
                <button
                  type="button"
                  onClick={() => handleQuickDemoLogin('admin1@centralhealth.local', 'AdminDemo#2026!Secure')}
                  className="px-3 py-2 rounded-xl bg-slate-100 dark:bg-slate-800 hover:bg-blue-50 dark:hover:bg-blue-950/60 text-slate-700 dark:text-slate-300 text-xs font-medium text-left flex items-center gap-2 border border-slate-200 dark:border-slate-700"
                >
                  <ShieldCheck className="w-4 h-4 text-blue-600 shrink-0" />
                  <span className="truncate">1. Super Admin</span>
                </button>
                <button
                  type="button"
                  onClick={() => handleQuickDemoLogin('hospitaladmin1@centralhealth.local', 'AdminDemo#2026!Secure')}
                  className="px-3 py-2 rounded-xl bg-slate-100 dark:bg-slate-800 hover:bg-blue-50 dark:hover:bg-blue-950/60 text-slate-700 dark:text-slate-300 text-xs font-medium text-left flex items-center gap-2 border border-slate-200 dark:border-slate-700"
                >
                  <HospitalIcon className="w-4 h-4 text-indigo-600 shrink-0" />
                  <span className="truncate">2. Hosp Admin (A)</span>
                </button>
                <button
                  type="button"
                  onClick={() => handleQuickDemoLogin('doctor1@centralhealth.local', 'DoctorDemo#2026!Care')}
                  className="px-3 py-2 rounded-xl bg-slate-100 dark:bg-slate-800 hover:bg-blue-50 dark:hover:bg-blue-950/60 text-slate-700 dark:text-slate-300 text-xs font-medium text-left flex items-center gap-2 border border-slate-200 dark:border-slate-700"
                >
                  <Activity className="w-4 h-4 text-emerald-600 shrink-0" />
                  <span className="truncate">3. Doctor (Cardio A)</span>
                </button>
                <button
                  type="button"
                  onClick={() => handleQuickDemoLogin('patient1@centralhealth.local', 'PatientDemo#2026!Self')}
                  className="px-3 py-2 rounded-xl bg-slate-100 dark:bg-slate-800 hover:bg-blue-50 dark:hover:bg-blue-950/60 text-slate-700 dark:text-slate-300 text-xs font-medium text-left flex items-center gap-2 border border-slate-200 dark:border-slate-700"
                >
                  <CheckCircle2 className="w-4 h-4 text-teal-600 shrink-0" />
                  <span className="truncate">4. Patient (A)</span>
                </button>
                <button
                  type="button"
                  onClick={() => handleQuickDemoLogin('researcher1@centralhealth.local', 'ResearchDemo#2026!Data')}
                  className="px-3 py-2 rounded-xl bg-slate-100 dark:bg-slate-800 hover:bg-blue-50 dark:hover:bg-blue-950/60 text-slate-700 dark:text-slate-300 text-xs font-medium text-left flex items-center gap-2 border border-slate-200 dark:border-slate-700"
                >
                  <Lock className="w-4 h-4 text-amber-600 shrink-0" />
                  <span className="truncate">5. Researcher</span>
                </button>
                <button
                  type="button"
                  onClick={() => handleQuickDemoLogin('hospitaladmin2@centralhealth.local', 'AdminDemo#2026!Secure')}
                  className="px-3 py-2 rounded-xl bg-slate-100 dark:bg-slate-800 hover:bg-blue-50 dark:hover:bg-blue-950/60 text-slate-700 dark:text-slate-300 text-xs font-medium text-left flex items-center gap-2 border border-slate-200 dark:border-slate-700"
                >
                  <HospitalIcon className="w-4 h-4 text-purple-600 shrink-0" />
                  <span className="truncate">6. Hosp Admin (B)</span>
                </button>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Forgot Password Modal */}
      {isForgotPasswordOpen && (
        <div className="fixed inset-0 z-50 bg-slate-900/60 backdrop-blur-xs flex items-center justify-center p-4">
          <div className="bg-white dark:bg-slate-900 rounded-3xl p-6 max-w-md w-full border border-slate-200 dark:border-slate-800 shadow-2xl">
            <h3 className="text-lg font-bold text-slate-900 dark:text-white">Reset Hospital Credentials</h3>
            <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">
              Enter your enterprise email address. We will send a secure password reset token.
            </p>

            {resetEmailSent ? (
              <div className="mt-4 p-3 rounded-xl bg-emerald-50 dark:bg-emerald-950 text-emerald-700 dark:text-emerald-300 text-xs font-semibold">
                Password reset link dispatched to your inbox!
              </div>
            ) : (
              <div className="mt-4 space-y-4">
                <input
                  type="email"
                  placeholder="name@hospital.org"
                  className="w-full px-4 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm"
                />
                <button
                  onClick={() => setResetEmailSent(true)}
                  className="w-full py-2.5 rounded-xl bg-blue-600 text-white font-bold text-xs"
                >
                  Send Reset Instructions
                </button>
              </div>
            )}

            <div className="mt-4 text-right">
              <button
                onClick={() => {
                  setIsForgotPasswordOpen(false);
                  setResetEmailSent(false);
                }}
                className="text-xs font-semibold text-slate-500 hover:text-slate-800 dark:hover:text-slate-200"
              >
                Close
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
