import React, { useState } from 'react';
import {
  Binary,
  Eye,
  ZoomIn,
  ZoomOut,
  Sun,
  RotateCcw,
  FileText,
  CheckCircle2,
  Sparkles,
  Upload,
  Loader2,
  Activity,
  Layers,
  AlertCircle,
  Building,
  User,
  Info
} from 'lucide-react';
import { useImagingStudies } from '../services/api';
import { aiService, GradCamExplanation } from '../services/aiService';
import { Badge } from '../components/common/Badge';
import { Modal } from '../components/common/Modal';
import { ImagingStudy } from '../types';

export const MedicalImaging: React.FC = () => {
  const { data: studies } = useImagingStudies();
  const [selectedStudy, setSelectedStudy] = useState<ImagingStudy | null>(null);

  // DICOM viewer controls state
  const [zoomLevel, setZoomLevel] = useState(100);
  const [contrastMode, setContrastMode] = useState<'Normal' | 'High Contrast' | 'Inverted' | 'Brightened'>('Normal');
  const [activeFrame, setActiveFrame] = useState(1);

  // Real PyTorch CNN + Grad-CAM analysis state
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [analysisResult, setAnalysisResult] = useState<{
    prediction: string;
    confidence: number;
    explanation: GradCamExplanation;
  } | null>(null);
  const [analysisError, setAnalysisError] = useState<string | null>(null);
  const [showGradCamOverlay, setShowGradCamOverlay] = useState(true);

  // Run real CNN inference on an image file or blob
  const runCnnInference = async (blob: Blob) => {
    setIsAnalyzing(true);
    setAnalysisError(null);
    setAnalysisResult(null);

    try {
      const result = await aiService.predictImage(blob);
      setAnalysisResult(result);
    } catch (err: any) {
      console.error('Image AI prediction error:', err);
      setAnalysisError(err.response?.data?.message || err.message || 'Failed to complete PyTorch CNN inference.');
    } finally {
      setIsAnalyzing(false);
    }
  };

  const handleImageUpload = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) {
      runCnnInference(file);
    }
  };

  const analyzeStudyWithAi = async (study: ImagingStudy) => {
    setAnalysisError(null);
    setAnalysisResult(null);

    if (!study.aiEligible) {
      setAnalysisError(
        `AI pathology classification is unavailable for modality '${study.modality}'. The deep learning model is calibrated strictly for Chest Radiographs (RSNA Pneumonia Detection Challenge architecture).`
      );
      return;
    }

    try {
      setIsAnalyzing(true);
      const resp = await fetch(study.dicomThumbnail);
      if (!resp.ok) {
        throw new Error(`Failed to load radiograph file: ${resp.statusText}`);
      }
      const blob = await resp.blob();
      const result = await aiService.predictChestXrayPneumonia(blob);
      setAnalysisResult(result);
    } catch (err: any) {
      console.error('Study AI analysis error:', err);
      setAnalysisError(err.response?.data?.message || err.message || 'Failed to complete PyTorch CNN inference on study.');
    } finally {
      setIsAnalyzing(false);
    }
  };

  return (
    <div className="space-y-8 animate-in fade-in duration-200">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold text-slate-900 dark:text-white tracking-tight">
            Medical Imaging — Chest X-Ray AI Analysis
          </h1>
          <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">
            Modality-specific DICOM web viewer and authentic PyTorch CNN pneumonia detection trained on the RSNA Pneumonia Detection Challenge dataset with Grad-CAM explainability heatmaps.
          </p>
        </div>

        <div className="flex items-center gap-2">
          <Badge variant="info">PACS Connected</Badge>
          <Badge variant="purple">RSNA Model Active</Badge>
        </div>
      </div>

      {/* AI Radiograph Inference Section */}
      <div className="p-6 rounded-3xl bg-gradient-to-r from-blue-900/10 via-purple-900/10 to-transparent border border-blue-200 dark:border-blue-900/60 space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            <div className="w-8 h-8 rounded-xl bg-purple-600 text-white flex items-center justify-center shadow-sm">
              <Layers className="w-4 h-4" />
            </div>
            <div>
              <h3 className="text-sm font-bold text-slate-900 dark:text-white">
                RSNA Chest Radiograph Pneumonia Detection (Grad-CAM)
              </h3>
              <p className="text-[11px] text-slate-500">
                Upload or select a chest radiograph to execute the trained PyTorch neural network and compute Grad-CAM activation gradients.
              </p>
            </div>
          </div>

          <label className="cursor-pointer px-4 py-2 rounded-xl bg-purple-600 hover:bg-purple-700 text-white font-bold text-xs shadow-md shadow-purple-600/20 transition-all flex items-center gap-2 self-start sm:self-auto">
            <Upload className="w-4 h-4" />
            <span>Upload Chest Radiograph for AI Analysis</span>
            <input
              type="file"
              accept=".png,.jpg,.jpeg,.webp"
              className="hidden"
              onChange={handleImageUpload}
            />
          </label>
        </div>

        {isAnalyzing && (
          <div className="p-6 rounded-2xl bg-white/80 dark:bg-slate-900/80 border border-purple-200 dark:border-purple-800 flex items-center justify-center gap-3 text-purple-700 dark:text-purple-300">
            <Loader2 className="w-5 h-5 animate-spin" />
            <span className="text-xs font-bold">
              Executing RSNA PyTorch convolutional neural network inference & computing Grad-CAM gradients...
            </span>
          </div>
        )}

        {analysisError && (
          <div className="p-4 rounded-2xl bg-rose-50 dark:bg-rose-950/40 border border-rose-200 dark:border-rose-900 text-rose-700 dark:text-rose-300 text-xs font-semibold flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{analysisError}</span>
          </div>
        )}

        {analysisResult && !isAnalyzing && (
          <div className="p-5 rounded-2xl bg-white dark:bg-slate-900 border border-purple-200 dark:border-purple-800 shadow-sm space-y-4 animate-in fade-in">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pb-3 border-b border-slate-100 dark:border-slate-800">
              <div>
                <div className="flex items-center gap-2">
                  <span className="px-2.5 py-0.5 rounded-full text-[10px] font-extrabold bg-purple-100 dark:bg-purple-950 text-purple-700 dark:text-purple-300">
                    Model: MedicalVisionCNN (RSNA Pneumonia Weights)
                  </span>
                  <span className="text-xs font-bold text-slate-800 dark:text-slate-200">
                    {analysisResult.prediction}
                  </span>
                </div>
                <p className="text-[11px] text-slate-500 mt-0.5">
                  Pathology Confidence: <strong>{Math.round(analysisResult.confidence * 100)}%</strong> • Localization: {analysisResult.explanation.anatomical_localization}
                </p>
              </div>

              <button
                onClick={() => setShowGradCamOverlay(!showGradCamOverlay)}
                className="px-3 py-1.5 rounded-xl bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300 font-bold text-xs flex items-center gap-1.5"
              >
                <Layers className="w-3.5 h-3.5" />
                <span>{showGradCamOverlay ? 'Hide Heatmap Overlay' : 'Show Grad-CAM Heatmap'}</span>
              </button>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-center">
              <div className="lg:col-span-5 flex justify-center">
                {analysisResult.explanation.visualization_data_uri ? (
                  <div className="relative rounded-2xl overflow-hidden border border-slate-800 shadow-md">
                    <img
                      src={analysisResult.explanation.visualization_data_uri}
                      alt="Grad-CAM Overlay"
                      className="w-56 h-56 object-cover"
                    />
                    <div className="absolute bottom-2 left-2 text-[10px] font-mono text-white bg-slate-950/80 px-2 py-0.5 rounded">
                      Grad-CAM: {analysisResult.explanation.target_layer}
                    </div>
                  </div>
                ) : (
                  <div className="w-56 h-56 rounded-2xl bg-slate-900 flex items-center justify-center text-slate-500 text-xs">
                    Visualization Ready
                  </div>
                )}
              </div>

              <div className="lg:col-span-7 space-y-2 text-xs">
                <h4 className="font-bold text-slate-900 dark:text-white">Explainability & Feature Attention</h4>
                <p className="text-slate-600 dark:text-slate-400 leading-relaxed">
                  {analysisResult.explanation.summary}
                </p>
                <div className="grid grid-cols-2 gap-2 pt-2">
                  <div className="p-2.5 rounded-xl bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700">
                    <span className="text-[10px] text-slate-400 block uppercase">Peak Activation</span>
                    <span className="font-mono font-bold text-purple-600 dark:text-purple-400">
                      X: {analysisResult.explanation.peak_activation_coords.x}, Y: {analysisResult.explanation.peak_activation_coords.y}
                    </span>
                  </div>
                  <div className="p-2.5 rounded-xl bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700">
                    <span className="text-[10px] text-slate-400 block uppercase">Salient Coverage</span>
                    <span className="font-mono font-bold text-emerald-600 dark:text-emerald-400">
                      {analysisResult.explanation.activation_coverage_pct}% of scan
                    </span>
                  </div>
                </div>
              </div>
            </div>
          </div>
        )}
      </div>

      {/* Studies Grid */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        {studies?.map(study => (
          <div
            key={study.id}
            className="p-5 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs space-y-4 hover:shadow-md transition-all flex flex-col justify-between"
          >
            <div>
              <div className="relative h-48 rounded-2xl overflow-hidden bg-slate-950 group">
                <img
                  src={study.dicomThumbnail}
                  alt={study.bodyPart}
                  className="w-full h-full object-cover opacity-85 group-hover:opacity-100 transition-opacity"
                />
                <div className="absolute inset-0 bg-gradient-to-t from-slate-950/85 via-transparent to-transparent p-3 flex flex-col justify-between">
                  <div className="flex items-center gap-1.5 self-start">
                    <span className="px-2 py-0.5 rounded bg-blue-600 text-white font-mono text-[10px] font-bold">
                      {study.modality}
                    </span>
                    {study.aiEligible && (
                      <span className="px-1.5 py-0.5 rounded bg-purple-600 text-white text-[9px] font-bold">
                        AI Eligible
                      </span>
                    )}
                  </div>
                  <span className="text-white text-xs font-bold">{study.bodyPart}</span>
                </div>
              </div>

              <div className="mt-3 space-y-1 text-xs">
                <h4 className="font-bold text-slate-900 dark:text-white">{study.patientName}</h4>
                <p className="text-slate-500 font-mono text-[11px]">Accession #: {study.accessionNumber}</p>
                <p className="text-slate-500">Ordering MD: {study.orderingPhysician}</p>
                <p className="text-slate-400 text-[10px]">Date: {study.studyDate.slice(0, 10)}</p>
              </div>
            </div>

            <div className="space-y-2 pt-2">
              {study.aiEligible ? (
                <button
                  onClick={() => analyzeStudyWithAi(study)}
                  className="w-full py-2 rounded-xl bg-purple-50 dark:bg-purple-950/40 hover:bg-purple-100 dark:hover:bg-purple-900/60 text-purple-700 dark:text-purple-300 font-bold text-xs flex items-center justify-center gap-1.5 transition-colors border border-purple-200 dark:border-purple-800"
                >
                  <Sparkles className="w-3.5 h-3.5 text-purple-600" />
                  <span>Run AI Radiograph Analysis</span>
                </button>
              ) : (
                <div className="w-full py-2 px-3 rounded-xl bg-slate-100 dark:bg-slate-800/60 text-slate-500 dark:text-slate-400 font-semibold text-[11px] flex items-center justify-center gap-2 border border-slate-200 dark:border-slate-700/60">
                  <span className="px-1.5 py-0.5 rounded text-[9px] uppercase font-bold bg-slate-200 dark:bg-slate-700 text-slate-600 dark:text-slate-300">
                    Viewer Only
                  </span>
                  <span>AI analysis unavailable for this modality</span>
                </div>
              )}

              <button
                onClick={() => {
                  setSelectedStudy(study);
                  setZoomLevel(100);
                  setActiveFrame(1);
                  setContrastMode('Normal');
                }}
                className="w-full py-2.5 rounded-xl bg-blue-600 hover:bg-blue-700 text-white font-bold text-xs shadow-sm flex items-center justify-center gap-2 transition-colors"
              >
                <Eye className="w-4 h-4" />
                <span>Launch DICOM Viewer</span>
              </button>
            </div>
          </div>
        ))}
      </div>

      {/* Interactive DICOM Viewer Modal */}
      {selectedStudy && (
        <Modal
          isOpen={!!selectedStudy}
          onClose={() => setSelectedStudy(null)}
          title={`PACS DICOM Viewer - ${selectedStudy.modality} (${selectedStudy.bodyPart})`}
          subtitle={`Accession #: ${selectedStudy.accessionNumber} • Patient: ${selectedStudy.patientName}`}
          maxWidth="6xl"
        >
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
            {/* Viewer Workspace (8 cols) */}
            <div className="lg:col-span-8 space-y-3">
              {/* Viewer Control Toolbar */}
              <div className="p-3 rounded-2xl bg-slate-900 text-white flex flex-wrap items-center justify-between gap-2 text-xs">
                {/* Zoom Controls */}
                <div className="flex items-center gap-1.5">
                  <button
                    onClick={() => setZoomLevel(z => Math.max(50, z - 20))}
                    className="p-1.5 rounded-lg bg-slate-800 hover:bg-slate-700"
                    title="Zoom Out"
                  >
                    <ZoomOut className="w-4 h-4" />
                  </button>
                  <button
                    onClick={() => setZoomLevel(z => Math.min(250, z + 20))}
                    className="p-1.5 rounded-lg bg-slate-800 hover:bg-slate-700"
                    title="Zoom In"
                  >
                    <ZoomIn className="w-4 h-4" />
                  </button>
                  <button
                    onClick={() => setZoomLevel(100)}
                    className="p-1.5 rounded-lg bg-slate-800 hover:bg-slate-700"
                    title="Reset Zoom"
                  >
                    <RotateCcw className="w-4 h-4" />
                  </button>
                  <span className="font-mono text-[11px] ml-1">{zoomLevel}%</span>
                </div>

                {/* Contrast Modes */}
                <div className="flex items-center gap-1">
                  <button
                    onClick={() =>
                      setContrastMode(c =>
                        c === 'Normal' ? 'High Contrast' : c === 'High Contrast' ? 'Inverted' : c === 'Inverted' ? 'Brightened' : 'Normal'
                      )
                    }
                    className="p-1.5 px-2 rounded-lg bg-slate-800 hover:bg-slate-700 flex items-center gap-1 text-[11px]"
                  >
                    <Sun className="w-3.5 h-3.5" />
                    <span>Mode: {contrastMode}</span>
                  </button>
                </div>

                {/* Frame info */}
                <span className="font-mono text-[11px] text-slate-400">
                  Frame {activeFrame} / {selectedStudy.totalImages}
                </span>
              </div>

              {/* Viewport Canvas */}
              <div className="relative h-[420px] rounded-2xl bg-slate-950 overflow-hidden flex items-center justify-center border border-slate-800">
                <img
                  src={selectedStudy.dicomThumbnail}
                  alt={`DICOM Slice - ${selectedStudy.bodyPart}`}
                  style={{
                    transform: `scale(${zoomLevel / 100})`,
                    filter:
                      contrastMode === 'Inverted'
                        ? 'invert(1)'
                        : contrastMode === 'High Contrast'
                        ? 'contrast(1.8)'
                        : contrastMode === 'Brightened'
                        ? 'brightness(1.4)'
                        : 'none'
                  }}
                  className="max-h-full max-w-full object-contain transition-all"
                />

                <div className="absolute top-3 left-3 text-[10px] font-mono text-emerald-400 bg-slate-900/80 px-2.5 py-1 rounded-md">
                  MODALITY: {selectedStudy.modality} • ANATOMY: {selectedStudy.bodyPart}
                </div>

                <div className="absolute bottom-3 left-3 text-[10px] font-mono text-slate-400 bg-slate-900/80 px-2.5 py-1 rounded-md">
                  SLICE: {activeFrame}/{selectedStudy.totalImages} • FOV: 240mm • MATRIX: 512x512
                </div>
              </div>
            </div>

            {/* Study Metadata & Diagnostic Impression (4 cols) */}
            <div className="lg:col-span-4 space-y-4 text-xs">
              {/* Study Details */}
              <div className="p-4 rounded-2xl bg-slate-50 dark:bg-slate-800/80 border border-slate-200 dark:border-slate-700 space-y-2.5">
                <h4 className="font-bold text-slate-900 dark:text-white uppercase text-[11px] tracking-wider flex items-center gap-1.5">
                  <Info className="w-4 h-4 text-blue-500" />
                  <span>DICOM Study Attributes</span>
                </h4>
                <div className="space-y-1.5 text-[11px]">
                  <p><span className="text-slate-400">Patient:</span> <strong>{selectedStudy.patientName}</strong></p>
                  <p><span className="text-slate-400">Accession:</span> <strong className="font-mono">{selectedStudy.accessionNumber}</strong></p>
                  <p><span className="text-slate-400">Modality:</span> <strong>{selectedStudy.modality}</strong></p>
                  <p><span className="text-slate-400">Target Anatomy:</span> <strong>{selectedStudy.bodyPart}</strong></p>
                  <p><span className="text-slate-400">Study Date:</span> {selectedStudy.studyDate.slice(0, 10)}</p>
                  <p><span className="text-slate-400">Ordering Physician:</span> {selectedStudy.orderingPhysician}</p>
                  <p><span className="text-slate-400">Hospital Facility:</span> All India Central Medical Institute</p>
                </div>
              </div>

              {/* Radiologist Report */}
              <div className="p-4 rounded-2xl bg-slate-50 dark:bg-slate-800/80 border border-slate-200 dark:border-slate-700 space-y-2">
                <h4 className="font-bold text-slate-900 dark:text-white uppercase text-[11px] tracking-wider flex items-center gap-1.5">
                  <FileText className="w-4 h-4 text-purple-500" />
                  <span>Radiologist Impression</span>
                </h4>
                <p className="text-slate-700 dark:text-slate-300 leading-relaxed font-medium">
                  {selectedStudy.radiologistReport}
                </p>
                <div className="pt-2 border-t border-slate-200 dark:border-slate-700 text-[10px] text-slate-500">
                  <span>Sign-off: <strong>Dr. Ananya Roy, MD (Central Health PACS)</strong></span>
                </div>
              </div>
            </div>
          </div>
        </Modal>
      )}
    </div>
  );
};
