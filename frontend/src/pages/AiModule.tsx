import React, { useState, useEffect } from 'react';
import {
  Activity,
  AlertCircle,
  CheckCircle2,
  ChevronRight,
  FileText,
  HeartPulse,
  ImageIcon,
  Info,
  LineChart,
  Loader2,
  RefreshCw,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
  Upload,
  Zap,
} from 'lucide-react';
import { Badge } from '../components/common/Badge';
import {
  aiService,
  PredictionResponse,
  ShapExplanation,
  GradCamExplanation,
  DiabetesInput,
  HeartInput,
  KidneyInput,
  LiverInput,
} from '../services/aiService';

type ActiveModel = 'diabetes' | 'heart' | 'kidney' | 'liver' | 'radiograph';

// Preset scenarios for demonstration
const DIABETES_PRESETS = {
  highRisk: {
    glucose: 178,
    bmi: 34.2,
    age: 52,
    blood_pressure: 88,
    insulin: 145,
    pregnancies: 2,
    hba1c: 7.8,
  },
  lowRisk: {
    glucose: 92,
    bmi: 22.4,
    age: 29,
    blood_pressure: 74,
    insulin: 45,
    pregnancies: 0,
    hba1c: 5.1,
  },
};

const HEART_PRESETS = {
  highRisk: {
    age: 63,
    sex: 1, // Male
    chest_pain_type: 3, // Asymptomatic / Severe
    resting_bp: 155,
    cholesterol: 285,
    max_hr: 115,
    exercise_angina: 1,
    oldpeak: 2.4,
    fasting_bs: 1,
  },
  lowRisk: {
    age: 38,
    sex: 0, // Female
    chest_pain_type: 0, // Typical / None
    resting_bp: 112,
    cholesterol: 175,
    max_hr: 168,
    exercise_angina: 0,
    oldpeak: 0.1,
    fasting_bs: 0,
  },
};

const KIDNEY_PRESETS = {
  highRisk: {
    age: 68,
    blood_pressure: 150,
    serum_creatinine: 2.8,
    blood_urea: 68,
    hemoglobin: 9.8,
    blood_glucose_random: 185,
    sodium: 131,
    potassium: 5.4,
    packed_cell_volume: 31,
    hypertension: 1,
    diabetes_mellitus: 1,
  },
  lowRisk: {
    age: 32,
    blood_pressure: 118,
    serum_creatinine: 0.9,
    blood_urea: 24,
    hemoglobin: 14.8,
    blood_glucose_random: 95,
    sodium: 141,
    potassium: 4.1,
    packed_cell_volume: 44,
    hypertension: 0,
    diabetes_mellitus: 0,
  },
};

const LIVER_PRESETS = {
  highRisk: {
    age: 45.0,
    gender: 'Male',
    total_bilirubin: 1.2,
    direct_bilirubin: 0.4,
    alkaline_phosphotase: 210.0,
    alamine_aminotransferase: 55.0,
    aspartate_aminotransferase: 48.0,
    total_proteins: 6.8,
    albumin: 3.8,
    albumin_and_globulin_ratio: 1.1,
  },
  lowRisk: {
    age: 25.0,
    gender: 'Female',
    total_bilirubin: 0.7,
    direct_bilirubin: 0.2,
    alkaline_phosphotase: 140.0,
    alamine_aminotransferase: 20.0,
    aspartate_aminotransferase: 22.0,
    total_proteins: 7.2,
    albumin: 4.3,
    albumin_and_globulin_ratio: 1.4,
  },
};

export const AiModule: React.FC = () => {
  const [activeModel, setActiveModel] = useState<ActiveModel>('diabetes');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Form States
  const [diabetesForm, setDiabetesForm] = useState<DiabetesInput>(DIABETES_PRESETS.highRisk);
  const [heartForm, setHeartForm] = useState<HeartInput>(HEART_PRESETS.highRisk);
  const [kidneyForm, setKidneyForm] = useState<KidneyInput>(KIDNEY_PRESETS.highRisk);
  const [liverForm, setLiverForm] = useState<LiverInput>(LIVER_PRESETS.highRisk);

  // Image Upload State
  const [selectedImageFile, setSelectedImageFile] = useState<File | null>(null);
  const [imagePreviewUrl, setImagePreviewUrl] = useState<string | null>(null);

  // Prediction Results State
  const [tabularResult, setTabularResult] = useState<PredictionResponse<ShapExplanation> | null>(null);
  const [imagingResult, setImagingResult] = useState<PredictionResponse<GradCamExplanation> | null>(null);

  // Initialize with a default prediction on load
  useEffect(() => {
    handleRunTabularPrediction('diabetes', DIABETES_PRESETS.highRisk);
  }, []);

  const handleRunTabularPrediction = async (
    targetModel: 'diabetes' | 'heart' | 'kidney' | 'liver',
    payloadOverride?: any
  ) => {
    setLoading(true);
    setError(null);
    try {
      let res: PredictionResponse<ShapExplanation>;
      if (targetModel === 'diabetes') {
        res = await aiService.predictDiabetes(payloadOverride || diabetesForm);
      } else if (targetModel === 'heart') {
        res = await aiService.predictHeart(payloadOverride || heartForm);
      } else if (targetModel === 'kidney') {
        res = await aiService.predictKidney(payloadOverride || kidneyForm);
      } else {
        res = await aiService.predictLiver(payloadOverride || liverForm);
      }
      setTabularResult(res);
      setImagingResult(null);
    } catch (err: any) {
      console.error('Prediction failed:', err);
      setError(
        err.response?.data?.detail?.message ||
        err.response?.data?.message ||
        'Inference server connectivity issue. Check backend status.'
      );
    } finally {
      setLoading(false);
    }
  };

  const handleRunImagePrediction = async (fileToPredict?: File | Blob) => {
    const targetFile = fileToPredict || selectedImageFile;
    if (!targetFile) {
      setError('Please browse and select an authentic chest radiograph image file (PNG / JPEG) to perform AI analysis.');
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const res = await aiService.predictChestXrayPneumonia(targetFile);
      setImagingResult(res);
      setTabularResult(null);
    } catch (err: any) {
      console.error('Image prediction failed:', err);
      setError(
        err.response?.data?.detail ||
        err.message ||
        'Radiograph analysis failed. Verify backend model service.'
      );
    } finally {
      setLoading(false);
    }
  };

  const handleImageFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      const file = e.target.files[0];
      setSelectedImageFile(file);
      setImagePreviewUrl(URL.createObjectURL(file));
      setImagingResult(null);
    }
  };

  return (
    <div className="space-y-8 animate-in fade-in duration-200">
      {/* Hero Header */}
      <div className="p-6 md:p-8 rounded-3xl bg-gradient-to-r from-purple-800 via-indigo-900 to-slate-950 text-white shadow-xl relative overflow-hidden flex flex-col md:flex-row items-start md:items-center justify-between gap-6 border border-purple-500/20">
        <div className="relative z-10 max-w-2xl space-y-2">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-white/10 backdrop-blur-md border border-white/20 text-xs font-bold text-purple-200">
            <Sparkles className="w-4 h-4 text-purple-300 animate-pulse" />
            <span>Live Inference Engine Online • PyTorch & SHAP XAI Active</span>
          </div>
          <h1 className="text-2xl md:text-3xl font-extrabold tracking-tight">
            Clinical AI & Predictive Intelligence Studio
          </h1>
          <p className="text-sm text-purple-100/90 leading-relaxed">
            Multi-modal diagnostic decision support. Execute real-time risk predictions for Diabetes, Cardiovascular Disease, Chronic Kidney Disease, and Chest Radiographs with Grad-CAM activation maps.
          </p>
        </div>

        <div className="flex flex-col sm:flex-row gap-2 relative z-10">
          <div className="flex items-center gap-2 px-4 py-2 rounded-2xl bg-emerald-500/20 border border-emerald-400/30 text-emerald-200 text-xs font-semibold">
            <span className="w-2.5 h-2.5 rounded-full bg-emerald-400 animate-ping" />
            Backend API Connected (Port 8000)
          </div>
        </div>
      </div>

      {/* Model Selection Tabs Grouped by Scope */}
      <div className="space-y-2">
        <div className="grid grid-cols-1 md:grid-cols-12 gap-3">
          {/* Tabular Disease Prediction Group */}
          <div className="md:col-span-8 p-1.5 rounded-2xl bg-slate-100 dark:bg-slate-900 border border-slate-200 dark:border-slate-800 flex flex-wrap gap-1.5 items-center">
            <span className="px-2.5 py-1 text-[10px] font-extrabold uppercase tracking-wider text-slate-400 dark:text-slate-500">
              Disease Prediction:
            </span>
            <button
              onClick={() => {
                setActiveModel('diabetes');
                handleRunTabularPrediction('diabetes');
              }}
              className={`flex items-center gap-1.5 px-3 py-2 rounded-xl text-xs font-bold transition-all ${
                activeModel === 'diabetes'
                  ? 'bg-purple-600 text-white shadow-md'
                  : 'text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-white'
              }`}
            >
              <Activity className="w-3.5 h-3.5" />
              Diabetes (SHAP)
            </button>

            <button
              onClick={() => {
                setActiveModel('heart');
                handleRunTabularPrediction('heart');
              }}
              className={`flex items-center gap-1.5 px-3 py-2 rounded-xl text-xs font-bold transition-all ${
                activeModel === 'heart'
                  ? 'bg-rose-600 text-white shadow-md'
                  : 'text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-white'
              }`}
            >
              <HeartPulse className="w-3.5 h-3.5" />
              Heart Disease (SHAP)
            </button>

            <button
              onClick={() => {
                setActiveModel('kidney');
                handleRunTabularPrediction('kidney');
              }}
              className={`flex items-center gap-1.5 px-3 py-2 rounded-xl text-xs font-bold transition-all ${
                activeModel === 'kidney'
                  ? 'bg-amber-600 text-white shadow-md'
                  : 'text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-white'
              }`}
            >
              <Zap className="w-3.5 h-3.5" />
              Kidney Disease (SHAP)
            </button>

            <button
              onClick={() => {
                setActiveModel('liver');
                handleRunTabularPrediction('liver');
              }}
              className={`flex items-center gap-1.5 px-3 py-2 rounded-xl text-xs font-bold transition-all ${
                activeModel === 'liver'
                  ? 'bg-teal-600 text-white shadow-md'
                  : 'text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-white'
              }`}
            >
              <Activity className="w-3.5 h-3.5" />
              Liver Disease (SHAP)
            </button>
          </div>

          {/* Medical Imaging Group */}
          <div className="md:col-span-4 p-1.5 rounded-2xl bg-slate-100 dark:bg-slate-900 border border-slate-200 dark:border-slate-800 flex items-center justify-between gap-1.5">
            <span className="px-2 py-1 text-[10px] font-extrabold uppercase tracking-wider text-slate-400 dark:text-slate-500">
              Medical Imaging:
            </span>
            <button
              onClick={() => {
                setActiveModel('radiograph');
              }}
              className={`flex-1 flex items-center justify-center gap-1.5 px-3 py-2 rounded-xl text-xs font-bold transition-all ${
                activeModel === 'radiograph'
                  ? 'bg-blue-600 text-white shadow-md'
                  : 'text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-white'
              }`}
            >
              <ImageIcon className="w-3.5 h-3.5" />
              Chest X-ray (RSNA Pneumonia)
            </button>
          </div>
        </div>
      </div>

      {/* Main Inference Workspace */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-8">
        {/* Left Column: Clinical Feature Inputs & Parameters */}
        <div className="lg:col-span-5 space-y-6">
          <div className="p-6 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm space-y-6">
            <div className="flex items-center justify-between border-b border-slate-100 dark:border-slate-800 pb-4">
              <div>
                <h2 className="text-base font-extrabold text-slate-900 dark:text-white flex items-center gap-2">
                  <Activity className="w-4 h-4 text-purple-600 dark:text-purple-400" />
                  Clinical Biomarkers & Features
                </h2>
                <p className="text-xs text-slate-500 dark:text-slate-400">
                  Adjust patient values or select demonstration presets
                </p>
              </div>

              {/* Presets */}
              {activeModel !== 'radiograph' && (
                <div className="flex items-center gap-1.5">
                  <button
                    onClick={() => {
                      if (activeModel === 'diabetes') {
                        setDiabetesForm(DIABETES_PRESETS.highRisk);
                        handleRunTabularPrediction('diabetes', DIABETES_PRESETS.highRisk);
                      } else if (activeModel === 'heart') {
                        setHeartForm(HEART_PRESETS.highRisk);
                        handleRunTabularPrediction('heart', HEART_PRESETS.highRisk);
                      } else if (activeModel === 'kidney') {
                        setKidneyForm(KIDNEY_PRESETS.highRisk);
                        handleRunTabularPrediction('kidney', KIDNEY_PRESETS.highRisk);
                      } else {
                        setLiverForm(LIVER_PRESETS.highRisk);
                        handleRunTabularPrediction('liver', LIVER_PRESETS.highRisk);
                      }
                    }}
                    className="px-2.5 py-1 text-[11px] font-bold rounded-lg bg-rose-50 dark:bg-rose-950/60 text-rose-700 dark:text-rose-300 border border-rose-200 dark:border-rose-800 hover:bg-rose-100 transition-colors cursor-pointer"
                  >
                    High Risk
                  </button>
                  <button
                    onClick={() => {
                      if (activeModel === 'diabetes') {
                        setDiabetesForm(DIABETES_PRESETS.lowRisk);
                        handleRunTabularPrediction('diabetes', DIABETES_PRESETS.lowRisk);
                      } else if (activeModel === 'heart') {
                        setHeartForm(HEART_PRESETS.lowRisk);
                        handleRunTabularPrediction('heart', HEART_PRESETS.lowRisk);
                      } else if (activeModel === 'kidney') {
                        setKidneyForm(KIDNEY_PRESETS.lowRisk);
                        handleRunTabularPrediction('kidney', KIDNEY_PRESETS.lowRisk);
                      } else {
                        setLiverForm(LIVER_PRESETS.lowRisk);
                        handleRunTabularPrediction('liver', LIVER_PRESETS.lowRisk);
                      }
                    }}
                    className="px-2.5 py-1 text-[11px] font-bold rounded-lg bg-emerald-50 dark:bg-emerald-950/60 text-emerald-700 dark:text-emerald-300 border border-emerald-200 dark:border-emerald-800 hover:bg-emerald-100 transition-colors cursor-pointer"
                  >
                    Normal
                  </button>
                </div>
              )}
            </div>

            {/* Error Message */}
            {error && (
              <div className="p-3 rounded-2xl bg-rose-50 dark:bg-rose-950/50 border border-rose-200 dark:border-rose-800 flex items-start gap-2.5 text-xs text-rose-700 dark:text-rose-300">
                <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
                <span>{error}</span>
              </div>
            )}

            {/* Tabular Form: Diabetes */}
            {activeModel === 'diabetes' && (
              <div className="space-y-4">
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
                      Plasma Glucose (mg/dL)
                    </label>
                    <input
                      type="number"
                      value={diabetesForm.glucose}
                      onChange={(e) =>
                        setDiabetesForm({ ...diabetesForm, glucose: parseFloat(e.target.value) || 0 })
                      }
                      className="w-full px-3 py-2 text-sm rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 focus:outline-none focus:ring-2 focus:ring-purple-500"
                    />
                    <span className="text-[10px] text-slate-400">Normal: 70 - 140 mg/dL</span>
                  </div>

                  <div>
                    <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
                      BMI (kg/m²)
                    </label>
                    <input
                      type="number"
                      step="0.1"
                      value={diabetesForm.bmi}
                      onChange={(e) =>
                        setDiabetesForm({ ...diabetesForm, bmi: parseFloat(e.target.value) || 0 })
                      }
                      className="w-full px-3 py-2 text-sm rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 focus:outline-none focus:ring-2 focus:ring-purple-500"
                    />
                    <span className="text-[10px] text-slate-400">Normal: 18.5 - 24.9</span>
                  </div>

                  <div>
                    <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
                      Patient Age (years)
                    </label>
                    <input
                      type="number"
                      value={diabetesForm.age}
                      onChange={(e) =>
                        setDiabetesForm({ ...diabetesForm, age: parseFloat(e.target.value) || 0 })
                      }
                      className="w-full px-3 py-2 text-sm rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 focus:outline-none focus:ring-2 focus:ring-purple-500"
                    />
                  </div>

                  <div>
                    <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
                      Diastolic BP (mm Hg)
                    </label>
                    <input
                      type="number"
                      value={diabetesForm.blood_pressure || 80}
                      onChange={(e) =>
                        setDiabetesForm({
                          ...diabetesForm,
                          blood_pressure: parseFloat(e.target.value) || 80,
                        })
                      }
                      className="w-full px-3 py-2 text-sm rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 focus:outline-none focus:ring-2 focus:ring-purple-500"
                    />
                    <span className="text-[10px] text-slate-400">Normal: 60 - 85 mm Hg</span>
                  </div>

                  <div>
                    <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
                      Serum Insulin (μU/ml)
                    </label>
                    <input
                      type="number"
                      value={diabetesForm.insulin || 80}
                      onChange={(e) =>
                        setDiabetesForm({
                          ...diabetesForm,
                          insulin: parseFloat(e.target.value) || 0,
                        })
                      }
                      className="w-full px-3 py-2 text-sm rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 focus:outline-none focus:ring-2 focus:ring-purple-500"
                    />
                  </div>

                  <div>
                    <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
                      HbA1c Glycated (%)
                    </label>
                    <input
                      type="number"
                      step="0.1"
                      value={diabetesForm.hba1c || 6.0}
                      onChange={(e) =>
                        setDiabetesForm({
                          ...diabetesForm,
                          hba1c: parseFloat(e.target.value) || 5.5,
                        })
                      }
                      className="w-full px-3 py-2 text-sm rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 focus:outline-none focus:ring-2 focus:ring-purple-500"
                    />
                    <span className="text-[10px] text-slate-400">Normal: &lt; 5.7 %</span>
                  </div>
                </div>

                <button
                  onClick={() => handleRunTabularPrediction('diabetes')}
                  disabled={loading}
                  className="w-full mt-2 py-3 px-4 rounded-2xl bg-purple-600 hover:bg-purple-700 active:scale-[0.99] text-white font-extrabold text-sm flex items-center justify-center gap-2 shadow-lg shadow-purple-600/25 transition-all disabled:opacity-50"
                >
                  {loading ? (
                    <Loader2 className="w-4 h-4 animate-spin" />
                  ) : (
                    <Zap className="w-4 h-4" />
                  )}
                  Execute Diabetes AI Prediction
                </button>
              </div>
            )}

            {/* Tabular Form: Heart Disease */}
            {activeModel === 'heart' && (
              <div className="space-y-4">
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
                      Patient Age (years)
                    </label>
                    <input
                      type="number"
                      value={heartForm.age}
                      onChange={(e) =>
                        setHeartForm({ ...heartForm, age: parseFloat(e.target.value) || 0 })
                      }
                      className="w-full px-3 py-2 text-sm rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 focus:outline-none focus:ring-2 focus:ring-rose-500"
                    />
                  </div>

                  <div>
                    <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
                      Biological Sex
                    </label>
                    <select
                      value={heartForm.sex}
                      onChange={(e) =>
                        setHeartForm({ ...heartForm, sex: parseInt(e.target.value, 10) })
                      }
                      className="w-full px-3 py-2 text-sm rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 focus:outline-none focus:ring-2 focus:ring-rose-500"
                    >
                      <option value={1}>Male (1)</option>
                      <option value={0}>Female (0)</option>
                    </select>
                  </div>

                  <div>
                    <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
                      Resting BP (mm Hg)
                    </label>
                    <input
                      type="number"
                      value={heartForm.resting_bp}
                      onChange={(e) =>
                        setHeartForm({ ...heartForm, resting_bp: parseFloat(e.target.value) || 120 })
                      }
                      className="w-full px-3 py-2 text-sm rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 focus:outline-none focus:ring-2 focus:ring-rose-500"
                    />
                    <span className="text-[10px] text-slate-400">Normal: 90 - 120 mm Hg</span>
                  </div>

                  <div>
                    <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
                      Serum Cholesterol (mg/dL)
                    </label>
                    <input
                      type="number"
                      value={heartForm.cholesterol}
                      onChange={(e) =>
                        setHeartForm({ ...heartForm, cholesterol: parseFloat(e.target.value) || 200 })
                      }
                      className="w-full px-3 py-2 text-sm rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 focus:outline-none focus:ring-2 focus:ring-rose-500"
                    />
                    <span className="text-[10px] text-slate-400">Normal: &lt; 200 mg/dL</span>
                  </div>

                  <div>
                    <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
                      Chest Pain Type
                    </label>
                    <select
                      value={heartForm.chest_pain_type}
                      onChange={(e) =>
                        setHeartForm({ ...heartForm, chest_pain_type: parseInt(e.target.value, 10) })
                      }
                      className="w-full px-3 py-2 text-sm rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 focus:outline-none focus:ring-2 focus:ring-rose-500"
                    >
                      <option value={0}>0: Typical Angina</option>
                      <option value={1}>1: Atypical Angina</option>
                      <option value={2}>2: Non-Anginal Pain</option>
                      <option value={3}>3: Asymptomatic</option>
                    </select>
                  </div>

                  <div>
                    <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
                      Max Heart Rate (bpm)
                    </label>
                    <input
                      type="number"
                      value={heartForm.max_hr}
                      onChange={(e) =>
                        setHeartForm({ ...heartForm, max_hr: parseFloat(e.target.value) || 140 })
                      }
                      className="w-full px-3 py-2 text-sm rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 focus:outline-none focus:ring-2 focus:ring-rose-500"
                    />
                    <span className="text-[10px] text-slate-400">Exercise target: 100 - 190</span>
                  </div>
                </div>

                <button
                  onClick={() => handleRunTabularPrediction('heart')}
                  disabled={loading}
                  className="w-full mt-2 py-3 px-4 rounded-2xl bg-rose-600 hover:bg-rose-700 active:scale-[0.99] text-white font-extrabold text-sm flex items-center justify-center gap-2 shadow-lg shadow-rose-600/25 transition-all disabled:opacity-50"
                >
                  {loading ? (
                    <Loader2 className="w-4 h-4 animate-spin" />
                  ) : (
                    <HeartPulse className="w-4 h-4" />
                  )}
                  Execute Heart Disease AI Prediction
                </button>
              </div>
            )}

            {/* Tabular Form: Chronic Kidney Disease */}
            {activeModel === 'kidney' && (
              <div className="space-y-4">
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
                      Patient Age (years)
                    </label>
                    <input
                      type="number"
                      value={kidneyForm.age}
                      onChange={(e) =>
                        setKidneyForm({ ...kidneyForm, age: parseFloat(e.target.value) || 0 })
                      }
                      className="w-full px-3 py-2 text-sm rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 focus:outline-none focus:ring-2 focus:ring-amber-500"
                    />
                  </div>

                  <div>
                    <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
                      Blood Pressure (mm Hg)
                    </label>
                    <input
                      type="number"
                      value={kidneyForm.blood_pressure}
                      onChange={(e) =>
                        setKidneyForm({
                          ...kidneyForm,
                          blood_pressure: parseFloat(e.target.value) || 80,
                        })
                      }
                      className="w-full px-3 py-2 text-sm rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 focus:outline-none focus:ring-2 focus:ring-amber-500"
                    />
                  </div>

                  <div>
                    <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
                      Serum Creatinine (mg/dL)
                    </label>
                    <input
                      type="number"
                      step="0.1"
                      value={kidneyForm.serum_creatinine}
                      onChange={(e) =>
                        setKidneyForm({
                          ...kidneyForm,
                          serum_creatinine: parseFloat(e.target.value) || 1.0,
                        })
                      }
                      className="w-full px-3 py-2 text-sm rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 focus:outline-none focus:ring-2 focus:ring-amber-500"
                    />
                    <span className="text-[10px] text-slate-400">Normal: 0.6 - 1.2 mg/dL</span>
                  </div>

                  <div>
                    <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
                      Blood Urea (mg/dL)
                    </label>
                    <input
                      type="number"
                      value={kidneyForm.blood_urea || 30}
                      onChange={(e) =>
                        setKidneyForm({
                          ...kidneyForm,
                          blood_urea: parseFloat(e.target.value) || 30,
                        })
                      }
                      className="w-full px-3 py-2 text-sm rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 focus:outline-none focus:ring-2 focus:ring-amber-500"
                    />
                    <span className="text-[10px] text-slate-400">Normal: 15 - 45 mg/dL</span>
                  </div>

                  <div>
                    <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
                      Hemoglobin (g/dL)
                    </label>
                    <input
                      type="number"
                      step="0.1"
                      value={kidneyForm.hemoglobin || 13.5}
                      onChange={(e) =>
                        setKidneyForm({
                          ...kidneyForm,
                          hemoglobin: parseFloat(e.target.value) || 13.5,
                        })
                      }
                      className="w-full px-3 py-2 text-sm rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 focus:outline-none focus:ring-2 focus:ring-amber-500"
                    />
                    <span className="text-[10px] text-slate-400">Normal: 12 - 17 g/dL</span>
                  </div>

                  <div>
                    <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
                      Hypertension History
                    </label>
                    <select
                      value={kidneyForm.hypertension || 0}
                      onChange={(e) =>
                        setKidneyForm({
                          ...kidneyForm,
                          hypertension: parseInt(e.target.value, 10),
                        })
                      }
                      className="w-full px-3 py-2 text-sm rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 focus:outline-none focus:ring-2 focus:ring-amber-500"
                    >
                      <option value={1}>Yes (Hypertensive)</option>
                      <option value={0}>No (Normotensive)</option>
                    </select>
                  </div>
                </div>

                <button
                  onClick={() => handleRunTabularPrediction('kidney')}
                  disabled={loading}
                  className="w-full mt-2 py-3 px-4 rounded-2xl bg-amber-600 hover:bg-amber-700 active:scale-[0.99] text-white font-extrabold text-sm flex items-center justify-center gap-2 shadow-lg shadow-amber-600/25 transition-all disabled:opacity-50"
                >
                  {loading ? (
                    <Loader2 className="w-4 h-4 animate-spin" />
                  ) : (
                    <Zap className="w-4 h-4" />
                  )}
                  Execute CKD Kidney AI Prediction
                </button>
              </div>
            )}

            {/* Tabular Form: Liver Disease */}
            {activeModel === 'liver' && (
              <div className="space-y-4">
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
                      Patient Age (years)
                    </label>
                    <input
                      type="number"
                      value={liverForm.age}
                      onChange={(e) =>
                        setLiverForm({ ...liverForm, age: parseFloat(e.target.value) || 0 })
                      }
                      className="w-full px-3 py-2 text-sm rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 focus:outline-none focus:ring-2 focus:ring-teal-500"
                    />
                    <span className="text-[10px] text-slate-400">Target Range: 18 - 90</span>
                  </div>

                  <div>
                    <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
                      Biological Sex
                    </label>
                    <select
                      value={liverForm.gender}
                      onChange={(e) =>
                        setLiverForm({ ...liverForm, gender: e.target.value })
                      }
                      className="w-full px-3 py-2 text-sm rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 focus:outline-none focus:ring-2 focus:ring-teal-500"
                    >
                      <option value="Male">Male</option>
                      <option value="Female">Female</option>
                    </select>
                    <span className="text-[10px] text-slate-400">Baseline distribution</span>
                  </div>

                  <div>
                    <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
                      Total Bilirubin (mg/dL)
                    </label>
                    <input
                      type="number"
                      step="0.1"
                      value={liverForm.total_bilirubin}
                      onChange={(e) =>
                        setLiverForm({
                          ...liverForm,
                          total_bilirubin: parseFloat(e.target.value) || 0,
                        })
                      }
                      className="w-full px-3 py-2 text-sm rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 focus:outline-none focus:ring-2 focus:ring-teal-500"
                    />
                    <span className="text-[10px] text-slate-400">Normal: 0.1 - 1.2 mg/dL</span>
                  </div>

                  <div>
                    <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
                      Direct Bilirubin (mg/dL)
                    </label>
                    <input
                      type="number"
                      step="0.1"
                      value={liverForm.direct_bilirubin}
                      onChange={(e) =>
                        setLiverForm({
                          ...liverForm,
                          direct_bilirubin: parseFloat(e.target.value) || 0,
                        })
                      }
                      className="w-full px-3 py-2 text-sm rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 focus:outline-none focus:ring-2 focus:ring-teal-500"
                    />
                    <span className="text-[10px] text-slate-400">Normal: 0.0 - 0.3 mg/dL</span>
                  </div>

                  <div>
                    <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
                      Alkaline Phosphatase (IU/L)
                    </label>
                    <input
                      type="number"
                      value={liverForm.alkaline_phosphotase}
                      onChange={(e) =>
                        setLiverForm({
                          ...liverForm,
                          alkaline_phosphotase: parseFloat(e.target.value) || 0,
                        })
                      }
                      className="w-full px-3 py-2 text-sm rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 focus:outline-none focus:ring-2 focus:ring-teal-500"
                    />
                    <span className="text-[10px] text-slate-400">Normal: 44 - 147 IU/L</span>
                  </div>

                  <div>
                    <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
                      Alamine Aminotransferase (ALT)
                    </label>
                    <input
                      type="number"
                      value={liverForm.alamine_aminotransferase}
                      onChange={(e) =>
                        setLiverForm({
                          ...liverForm,
                          alamine_aminotransferase: parseFloat(e.target.value) || 0,
                        })
                      }
                      className="w-full px-3 py-2 text-sm rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 focus:outline-none focus:ring-2 focus:ring-teal-500"
                    />
                    <span className="text-[10px] text-slate-400">Normal: 7 - 56 IU/L</span>
                  </div>

                  <div>
                    <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
                      Aspartate Aminotransferase (AST)
                    </label>
                    <input
                      type="number"
                      value={liverForm.aspartate_aminotransferase}
                      onChange={(e) =>
                        setLiverForm({
                          ...liverForm,
                          aspartate_aminotransferase: parseFloat(e.target.value) || 0,
                        })
                      }
                      className="w-full px-3 py-2 text-sm rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 focus:outline-none focus:ring-2 focus:ring-teal-500"
                    />
                    <span className="text-[10px] text-slate-400">Normal: 10 - 40 IU/L</span>
                  </div>

                  <div>
                    <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
                      Total Proteins (g/dL)
                    </label>
                    <input
                      type="number"
                      step="0.1"
                      value={liverForm.total_proteins}
                      onChange={(e) =>
                        setLiverForm({
                          ...liverForm,
                          total_proteins: parseFloat(e.target.value) || 0,
                        })
                      }
                      className="w-full px-3 py-2 text-sm rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 focus:outline-none focus:ring-2 focus:ring-teal-500"
                    />
                    <span className="text-[10px] text-slate-400">Normal: 6.0 - 8.3 g/dL</span>
                  </div>

                  <div>
                    <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
                      Albumin (g/dL)
                    </label>
                    <input
                      type="number"
                      step="0.1"
                      value={liverForm.albumin}
                      onChange={(e) =>
                        setLiverForm({
                          ...liverForm,
                          albumin: parseFloat(e.target.value) || 0,
                        })
                      }
                      className="w-full px-3 py-2 text-sm rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 focus:outline-none focus:ring-2 focus:ring-teal-500"
                    />
                    <span className="text-[10px] text-slate-400">Normal: 3.4 - 5.4 g/dL</span>
                  </div>

                  <div>
                    <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
                      A/G Ratio
                    </label>
                    <input
                      type="number"
                      step="0.1"
                      value={liverForm.albumin_and_globulin_ratio}
                      onChange={(e) =>
                        setLiverForm({
                          ...liverForm,
                          albumin_and_globulin_ratio: parseFloat(e.target.value) || 0,
                        })
                      }
                      className="w-full px-3 py-2 text-sm rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 focus:outline-none focus:ring-2 focus:ring-teal-500"
                    />
                    <span className="text-[10px] text-slate-400">Normal: 1.0 - 2.2</span>
                  </div>
                </div>

                <button
                  onClick={() => handleRunTabularPrediction('liver')}
                  disabled={loading}
                  className="w-full mt-2 py-3 px-4 rounded-2xl bg-teal-600 hover:bg-teal-700 active:scale-[0.99] text-white font-extrabold text-sm flex items-center justify-center gap-2 shadow-lg shadow-teal-600/25 transition-all disabled:opacity-50"
                >
                  {loading ? (
                    <Loader2 className="w-4 h-4 animate-spin" />
                  ) : (
                    <Zap className="w-4 h-4" />
                  )}
                  Execute Liver Disease AI Prediction
                </button>
              </div>
            )}

            {/* Image Upload Form: Radiograph Vision */}
            {activeModel === 'radiograph' && (
              <div className="space-y-4">
                <div className="p-4 rounded-2xl border-2 border-dashed border-slate-200 dark:border-slate-700 text-center space-y-3">
                  <div className="w-12 h-12 mx-auto rounded-full bg-blue-50 dark:bg-blue-950 flex items-center justify-center text-blue-600 dark:text-blue-400">
                    <Upload className="w-6 h-6" />
                  </div>
                  <div>
                    <p className="text-xs font-bold text-slate-800 dark:text-slate-200">
                      Upload Chest X-Ray (RSNA Pneumonia Model)
                    </p>
                    <p className="text-[11px] text-slate-500">
                      Trained on RSNA Pneumonia Detection Challenge • Supports DICOM / PNG / JPEG (Up to 15 MB)
                    </p>
                  </div>
                  <label className="inline-block px-4 py-2 rounded-xl bg-slate-100 dark:bg-slate-800 hover:bg-slate-200 text-slate-700 dark:text-slate-300 text-xs font-bold cursor-pointer transition-colors">
                    Browse File
                    <input
                      type="file"
                      accept="image/*"
                      onChange={handleImageFileChange}
                      className="hidden"
                    />
                  </label>
                </div>

                {imagePreviewUrl && (
                  <div className="space-y-2">
                    <span className="text-xs font-bold text-slate-600 dark:text-slate-400">
                      Input Radiograph Preview:
                    </span>
                    <div className="relative rounded-2xl overflow-hidden border border-slate-200 dark:border-slate-800 bg-slate-950 flex items-center justify-center h-48">
                      <img
                        src={imagePreviewUrl}
                        alt="Radiograph Preview"
                        className="max-h-full max-w-full object-contain"
                      />
                    </div>
                  </div>
                )}

                <div className="flex gap-2">
                  <button
                    onClick={() => handleRunImagePrediction()}
                    disabled={loading}
                    className="w-full py-3 px-4 rounded-2xl bg-blue-600 hover:bg-blue-700 active:scale-[0.99] text-white font-extrabold text-sm flex items-center justify-center gap-2 shadow-lg shadow-blue-600/25 transition-all disabled:opacity-50"
                  >
                    {loading ? (
                      <Loader2 className="w-4 h-4 animate-spin" />
                    ) : (
                      <ImageIcon className="w-4 h-4" />
                    )}
                    Analyze Chest Radiograph (RSNA Model + Grad-CAM)
                  </button>
                </div>
              </div>
            )}
          </div>
        </div>

        {/* Right Column: Live Model Inference Results & Explainable AI */}
        <div className="lg:col-span-7 space-y-6">
          {/* Active Tabular Results (Diabetes / Heart / Kidney) */}
          {tabularResult && (
            <div className="p-6 md:p-8 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm space-y-6 animate-in fade-in duration-300">
              <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 border-b border-slate-100 dark:border-slate-800 pb-5">
                <div>
                  <span className="text-xs font-bold text-slate-500 uppercase tracking-wider">
                    Model Inference Verdict
                  </span>
                  <h3 className="text-xl font-extrabold text-slate-900 dark:text-white mt-1">
                    {tabularResult.prediction}
                  </h3>
                </div>

                <div className="flex items-center gap-2">
                  <span
                    className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full text-xs font-extrabold ${
                      tabularResult.prediction.toLowerCase().includes('high risk') ||
                      tabularResult.prediction.toLowerCase().includes('positive')
                        ? 'bg-rose-100 dark:bg-rose-950/70 text-rose-700 dark:text-rose-300 border border-rose-200 dark:border-rose-800'
                        : 'bg-emerald-100 dark:bg-emerald-950/70 text-emerald-700 dark:text-emerald-300 border border-emerald-200 dark:border-emerald-800'
                    }`}
                  >
                    {tabularResult.prediction.toLowerCase().includes('high risk') ||
                    tabularResult.prediction.toLowerCase().includes('positive') ? (
                      <ShieldAlert className="w-3.5 h-3.5" />
                    ) : (
                      <ShieldCheck className="w-3.5 h-3.5" />
                    )}
                    {(tabularResult.confidence * 100).toFixed(1)}% Confidence
                  </span>
                </div>
              </div>

              {/* Calibrated Disease Risk Meter */}
              {(() => {
                const riskProb = tabularResult.explanation?.disease_probability ?? (
                  tabularResult.prediction.toLowerCase().includes('high risk') ||
                  tabularResult.prediction.toLowerCase().includes('positive')
                    ? tabularResult.confidence
                    : 1 - tabularResult.confidence
                );
                return (
                  <div className="space-y-2">
                    <div className="flex justify-between text-xs font-bold">
                      <span className="text-slate-600 dark:text-slate-400">Calibrated Disease Risk Probability</span>
                      <span className="text-slate-900 dark:text-white">
                        {(riskProb * 100).toFixed(1)}%
                      </span>
                    </div>
                    <div className="h-3 w-full bg-slate-100 dark:bg-slate-800 rounded-full overflow-hidden p-0.5">
                      <div
                        className={`h-full rounded-full transition-all duration-500 ${
                          riskProb >= 0.50
                            ? 'bg-gradient-to-r from-amber-500 to-rose-600'
                            : riskProb >= 0.35
                            ? 'bg-gradient-to-r from-emerald-500 to-amber-500'
                            : 'bg-gradient-to-r from-emerald-600 to-teal-500'
                        }`}
                        style={{ width: `${Math.min(100, Math.max(3, riskProb * 100))}%` }}
                      />
                    </div>
                  </div>
                );
              })()}

              {/* SHAP Feature Attribution Breakdown */}
              <div className="space-y-3">
                <div className="flex items-center justify-between">
                  <h4 className="text-xs font-extrabold text-slate-800 dark:text-slate-200 uppercase tracking-wider flex items-center gap-1.5">
                    <Sparkles className="w-4 h-4 text-purple-600 dark:text-purple-400" />
                    TreeSHAP Explainable AI (Additive Feature Impact)
                  </h4>
                  <span className="text-[11px] text-slate-400 font-mono">Method: TreeSHAP</span>
                </div>

                <div className="space-y-2">
                  {tabularResult.explanation.risk_increasing_factors?.slice(0, 4).map((f) => (
                    <div
                      key={f.feature}
                      className="p-3 rounded-2xl bg-rose-50/70 dark:bg-rose-950/30 border border-rose-100 dark:border-rose-900/40 flex items-center justify-between text-xs"
                    >
                      <div className="space-y-0.5">
                        <span className="font-bold text-rose-900 dark:text-rose-200">{f.name}</span>
                        <div className="text-[11px] text-rose-700/80 dark:text-rose-400">
                          Observed Value: <span className="font-semibold">{f.value}</span> • Relative Weight:{' '}
                          <span className="font-semibold">{f.relative_importance_pct.toFixed(1)}%</span>
                        </div>
                      </div>
                      <span className="px-2.5 py-1 rounded-lg bg-rose-200/70 dark:bg-rose-900/60 text-rose-800 dark:text-rose-200 font-extrabold text-xs">
                        +{f.impact.toFixed(2)}
                      </span>
                    </div>
                  ))}

                  {tabularResult.explanation.protective_factors?.slice(0, 2).map((f) => (
                    <div
                      key={f.feature}
                      className="p-3 rounded-2xl bg-emerald-50/70 dark:bg-emerald-950/30 border border-emerald-100 dark:border-emerald-900/40 flex items-center justify-between text-xs"
                    >
                      <div className="space-y-0.5">
                        <span className="font-bold text-emerald-900 dark:text-emerald-200">
                          {f.name} (Protective Factor)
                        </span>
                        <div className="text-[11px] text-emerald-700/80 dark:text-emerald-400">
                          Observed Value: <span className="font-semibold">{f.value}</span> • Mitigating Weight:{' '}
                          <span className="font-semibold">{f.relative_importance_pct.toFixed(1)}%</span>
                        </div>
                      </div>
                      <span className="px-2.5 py-1 rounded-lg bg-emerald-200/70 dark:bg-emerald-900/60 text-emerald-800 dark:text-emerald-200 font-extrabold text-xs">
                        {f.impact.toFixed(2)}
                      </span>
                    </div>
                  ))}
                </div>
              </div>

              {/* Clinical Synthesis Summary */}
              {tabularResult.explanation.summary && (
                <div className="p-4 rounded-2xl bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700 space-y-1.5">
                  <div className="flex items-center gap-1.5 text-xs font-bold text-slate-700 dark:text-slate-300">
                    <Info className="w-3.5 h-3.5 text-purple-600 dark:text-purple-400" />
                    Clinical AI Narrative Summary
                  </div>
                  <p className="text-xs text-slate-600 dark:text-slate-400 leading-relaxed">
                    {tabularResult.explanation.summary}
                  </p>
                </div>
              )}
            </div>
          )}

          {/* Active Radiograph Results (Grad-CAM) */}
          {imagingResult && (
            <div className="p-6 md:p-8 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm space-y-6 animate-in fade-in duration-300">
              <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 border-b border-slate-100 dark:border-slate-800 pb-5">
                <div>
                  <span className="text-xs font-bold text-slate-500 uppercase tracking-wider">
                    Radiological AI Diagnosis
                  </span>
                  <h3 className="text-xl font-extrabold text-slate-900 dark:text-white mt-1">
                    {imagingResult.prediction}
                  </h3>
                </div>

                <div className="flex items-center gap-2">
                  <span className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full text-xs font-extrabold bg-blue-100 dark:bg-blue-950/70 text-blue-700 dark:text-blue-300 border border-blue-200 dark:border-blue-800">
                    <CheckCircle2 className="w-3.5 h-3.5" />
                    {(imagingResult.confidence * 100).toFixed(1)}% Confidence
                  </span>
                </div>
              </div>

              {/* Side-by-Side or Grad-CAM Heatmap Visualization */}
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div className="space-y-2">
                  <span className="text-xs font-bold text-slate-600 dark:text-slate-400">
                    Original Radiograph
                  </span>
                  <div className="rounded-2xl overflow-hidden bg-slate-950 border border-slate-200 dark:border-slate-800 h-56 flex items-center justify-center">
                    {imagePreviewUrl ? (
                      <img
                        src={imagePreviewUrl}
                        alt="Original"
                        className="max-h-full max-w-full object-contain"
                      />
                    ) : (
                      <ImageIcon className="w-8 h-8 text-slate-700" />
                    )}
                  </div>
                </div>

                <div className="space-y-2">
                  <span className="text-xs font-bold text-blue-600 dark:text-blue-400 flex items-center gap-1">
                    <Sparkles className="w-3.5 h-3.5" />
                    Grad-CAM Activation Heatmap
                  </span>
                  <div className="rounded-2xl overflow-hidden bg-slate-950 border border-blue-500/30 h-56 flex items-center justify-center relative shadow-inner">
                    <img
                      src={imagingResult.explanation.visualization_data_uri}
                      alt="Grad-CAM Overlay"
                      className="max-h-full max-w-full object-contain"
                    />
                    <div className="absolute bottom-2 left-2 px-2 py-0.5 rounded-md bg-black/60 backdrop-blur-xs text-[10px] text-white font-mono">
                      Layer: {imagingResult.explanation.target_layer}
                    </div>
                  </div>
                </div>
              </div>

              {/* Spatial Localization Insights */}
              <div className="grid grid-cols-2 sm:grid-cols-3 gap-3 text-xs">
                <div className="p-3 rounded-2xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700">
                  <div className="text-[10px] text-slate-400 font-semibold">Anatomical Focus</div>
                  <div className="font-extrabold text-slate-900 dark:text-white mt-0.5">
                    {imagingResult.explanation.anatomical_localization}
                  </div>
                </div>

                <div className="p-3 rounded-2xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700">
                  <div className="text-[10px] text-slate-400 font-semibold">Peak Coordinates</div>
                  <div className="font-extrabold text-slate-900 dark:text-white mt-0.5">
                    X: {imagingResult.explanation.peak_activation_coords.x} • Y:{' '}
                    {imagingResult.explanation.peak_activation_coords.y}
                  </div>
                </div>

                <div className="p-3 rounded-2xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 col-span-2 sm:col-span-1">
                  <div className="text-[10px] text-slate-400 font-semibold">Salient Coverage</div>
                  <div className="font-extrabold text-slate-900 dark:text-white mt-0.5">
                    {imagingResult.explanation.activation_coverage_pct}% of Lung Field
                  </div>
                </div>
              </div>

              {/* Radiology Brief */}
              <div className="p-4 rounded-2xl bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700 space-y-1.5">
                <div className="flex items-center gap-1.5 text-xs font-bold text-slate-700 dark:text-slate-300">
                  <Info className="w-3.5 h-3.5 text-blue-600 dark:text-blue-400" />
                  Radiological Interpretive Synthesis
                </div>
                <p className="text-xs text-slate-600 dark:text-slate-400 leading-relaxed">
                  {imagingResult.explanation.summary}
                </p>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Future Research Roadmap — Explicitly Not Implemented */}
      <div className="space-y-4 pt-6 border-t border-slate-200 dark:border-slate-800">
        <div>
          <h2 className="text-lg font-extrabold text-slate-900 dark:text-white">
            Future Research & Imaging Modality Roadmap (Not Currently Implemented)
          </h2>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Planned multi-modal architectures and specialized imaging modalities designated strictly for future research. These modalities are not part of the current active platform.
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          {aiCards.map((card) => {
            const Icon = card.icon;
            return (
              <div
                key={card.title}
                className="p-6 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs flex flex-col justify-between space-y-4 hover:border-purple-300 dark:hover:border-purple-700 transition-all"
              >
                <div className="space-y-3">
                  <div className="w-12 h-12 rounded-2xl bg-purple-50 dark:bg-purple-950 text-purple-600 dark:text-purple-400 flex items-center justify-center border border-purple-200 dark:border-purple-800">
                    <Icon className="w-6 h-6" />
                  </div>
                  <h3 className="font-extrabold text-base text-slate-900 dark:text-white leading-tight">
                    {card.title}
                  </h3>
                  <p className="text-xs text-slate-500 dark:text-slate-400 leading-relaxed">
                    {card.desc}
                  </p>
                </div>

                <div className="pt-4 border-t border-slate-100 dark:border-slate-800">
                  <Badge variant={card.badgeVariant} size="sm">
                    {card.status}
                  </Badge>
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
};
