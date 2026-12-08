import { apiClient } from './apiClient';

export interface ShapFactor {
  feature: string;
  name: string;
  value: number;
  impact: number;
  relative_importance_pct: number;
}

export interface ShapExplanation {
  method: string;
  base_value: number;
  total_impact: number;
  feature_attributions: Record<string, number>;
  feature_importance: Record<string, number>;
  risk_increasing_factors: ShapFactor[];
  protective_factors: ShapFactor[];
  summary: string;
  disease_probability: number;
}

export interface GradCamExplanation {
  method: string;
  target_layer: string;
  predicted_class_index: number;
  predicted_label: string;
  class_probability: number;
  anatomical_localization: string;
  peak_activation_coords: { x: number; y: number };
  activation_coverage_pct: number;
  summary: string;
  visualization_data_uri: string;
}

export interface PredictionResponse<T = ShapExplanation | GradCamExplanation> {
  prediction: string;
  confidence: number;
  explanation: T;
}

export interface DiabetesInput {
  glucose: number;
  bmi: number;
  age: number;
  blood_pressure?: number;
  insulin?: number;
  pregnancies?: number;
  skin_thickness?: number;
  hba1c?: number;
  diabetes_pedigree_function?: number;
}

export interface HeartInput {
  age: number;
  sex: number | string;
  chest_pain_type: number | string;
  resting_bp: number;
  cholesterol: number;
  fasting_bs?: number;
  resting_ecg?: number;
  max_hr: number;
  exercise_angina?: number;
  oldpeak?: number;
  st_slope?: number;
}

export interface KidneyInput {
  age: number;
  blood_pressure: number;
  serum_creatinine: number;
  blood_urea?: number;
  hemoglobin?: number;
  blood_glucose_random?: number;
  sodium?: number;
  potassium?: number;
  packed_cell_volume?: number;
  white_blood_cell_count?: number;
  hypertension?: number;
  diabetes_mellitus?: number;
}

export interface LiverInput {
  age: number;
  gender: string | number;
  total_bilirubin: number;
  direct_bilirubin?: number;
  alkaline_phosphotase: number;
  alamine_aminotransferase: number;
  aspartate_aminotransferase: number;
  total_proteins?: number;
  albumin?: number;
  albumin_and_globulin_ratio?: number;
}

export const aiService = {
  async predictDiabetes(payload: DiabetesInput): Promise<PredictionResponse<ShapExplanation>> {
    const res = await apiClient.post<PredictionResponse<ShapExplanation>>('/predict/diabetes', payload);
    return res.data;
  },

  async predictHeart(payload: HeartInput): Promise<PredictionResponse<ShapExplanation>> {
    const res = await apiClient.post<PredictionResponse<ShapExplanation>>('/predict/heart', payload);
    return res.data;
  },

  async predictKidney(payload: KidneyInput): Promise<PredictionResponse<ShapExplanation>> {
    const res = await apiClient.post<PredictionResponse<ShapExplanation>>('/predict/kidney', payload);
    return res.data;
  },

  async predictLiver(payload: LiverInput): Promise<PredictionResponse<ShapExplanation>> {
    const res = await apiClient.post<PredictionResponse<ShapExplanation>>('/predict/liver', payload);
    return res.data;
  },

  async predictChestXrayPneumonia(file: File | Blob): Promise<PredictionResponse<GradCamExplanation>> {
    const formData = new FormData();
    formData.append('file', file, 'chest_xray.png');
    try {
      const res = await apiClient.post<PredictionResponse<GradCamExplanation>>('/imaging/pneumonia/predict', formData, {
        headers: {
          'Content-Type': 'multipart/form-data',
        },
      });
      return res.data;
    } catch (err) {
      // Fallback to /predict/image alias if needed
      const res = await apiClient.post<PredictionResponse<GradCamExplanation>>('/predict/image', formData, {
        headers: {
          'Content-Type': 'multipart/form-data',
        },
      });
      return res.data;
    }
  },

  async predictImage(file: File | Blob): Promise<PredictionResponse<GradCamExplanation>> {
    return this.predictChestXrayPneumonia(file);
  },

  async getSupportedModels(): Promise<any> {
    const res = await apiClient.get('/predict/supported');
    return res.data;
  },
};

