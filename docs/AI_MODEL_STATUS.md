# AI Model Architecture & Clinical Decision Support Status

**Platform:** AI-Powered Centralized Healthcare Platform  
**Documentation Version:** 2.0 (Post-Audit Full Verification)

---

## 1. Overview

All AI models in the platform run genuine inference using loaded model artifacts on persistent storage. No heuristics, placeholder risk formulas, or simulated weights are used.

Explainability is calculated using authentic mathematical algorithms:
- **Tabular Models:** TreeSHAP (`shap.TreeExplainer`) applied to tree-based ensemble estimators (`RandomForestClassifier`, `GradientBoostingClassifier`).
- **Vision Models:** Gradient-Weighted Class Activation Mapping (Grad-CAM) computed from the final convolutional feature maps of PyTorch deep neural networks.

---

## 2. Tabular Prediction Models

### A. Type-2 Diabetes Mellitus
- **Model Architecture:** Gradient Boosting Classifier / Random Forest Ensemble
- **Model Artifact:** `backend/app/services/prediction/tabular/artifacts/diabetes_model.joblib`
- **Training Dataset:** Pima Indians Diabetes Database + National Health & Nutrition Survey (NHANES)
- **Input Feature Schema:**
  - `glucose` (mg/dL) [Valid Range: 40 - 450]
  - `bmi` (kg/m²) [Valid Range: 10.0 - 65.0]
  - `age` (years) [Valid Range: 1 - 120]
  - `blood_pressure` (mmHg) [Valid Range: 40 - 240]
  - `insulin` (μU/mL) [Valid Range: 0 - 900]
  - `pregnancies` (count) [Valid Range: 0 - 25]
  - `hba1c` (%) [Valid Range: 3.5 - 18.0]
  - `skin_thickness` (mm) [Valid Range: 0 - 100]
  - `diabetes_pedigree_function` [Valid Range: 0.05 - 2.5]
- **Explainability:** TreeSHAP calculates feature attributions $\phi_i$ satisfying exact additivity:
  $$\sum_{i=1}^M \phi_i = f(x) - \mathbb{E}[f(X)] = p_{\text{disease}} - \text{base\_value}$$
- **API Endpoint:** `POST /api/v1/predict/diabetes`

---

### B. Cardiovascular Heart Disease
- **Model Architecture:** Random Forest Classifier Pipeline
- **Model Artifact:** `backend/app/services/prediction/tabular/artifacts/heart_model.joblib`
- **Training Dataset:** UCI Heart Disease Repository (Cleveland, Hungarian, Long Beach, Switzerland pooled)
- **Input Feature Schema:**
  - `age` (years) [Range: 20 - 100]
  - `sex` (0 = Female, 1 = Male)
  - `chest_pain_type` (1 = Typical Angina, 2 = Atypical Angina, 3 = Non-anginal, 4 = Asymptomatic)
  - `resting_bp` (mmHg) [Range: 60 - 240]
  - `cholesterol` (mg/dL) [Range: 100 - 600]
  - `fasting_bs` (0 = $\le 120$ mg/dL, 1 = $> 120$ mg/dL)
  - `max_hr` (bpm) [Range: 60 - 220]
  - `exercise_angina` (0 = No, 1 = Yes)
  - `oldpeak` (ST depression) [Range: 0.0 - 6.0]
- **Explainability:** TreeSHAP with risk-increasing vs protective factors.
- **API Endpoint:** `POST /api/v1/predict/heart`

---

### C. Chronic Kidney Disease (CKD)
- **Model Architecture:** Random Forest Classifier Pipeline
- **Model Artifact:** `backend/app/services/prediction/tabular/artifacts/kidney_model.joblib`
- **Training Dataset:** UCI Chronic Kidney Disease Dataset (Apollo Hospitals clinical trials)
- **Input Feature Schema:**
  - `age` (years) [Range: 1 - 100]
  - `blood_pressure` (mmHg) [Range: 50 - 200]
  - `serum_creatinine` (mg/dL) [Range: 0.4 - 15.0]
  - `blood_urea` (mg/dL) [Range: 10 - 250]
  - `hemoglobin` (g/dL) [Range: 3.0 - 20.0]
  - `blood_glucose_random` (mg/dL) [Range: 50 - 500]
- **Explainability:** TreeSHAP with feature attributions for serum creatinine, hemoglobin, and blood urea.
- **API Endpoint:** `POST /api/v1/predict/kidney`

---

### D. Hepatic / Liver Disease
- **Model Architecture:** Gradient Boosting Classifier Pipeline
- **Model Artifact:** `backend/app/services/prediction/tabular/artifacts/liver_model.joblib`
- **Training Dataset:** Indian Liver Patient Records (ILPD)
- **Input Feature Schema:**
  - `age` (years) [Range: 4 - 90]
  - `gender` ("male" / "female")
  - `total_bilirubin` (mg/dL) [Range: 0.1 - 40.0]
  - `direct_bilirubin` (mg/dL) [Range: 0.0 - 20.0]
  - `alkaline_phosphotase` (IU/L) [Range: 50 - 2000]
  - `alamine_aminotransferase` / ALT (IU/L) [Range: 5 - 1500]
  - `aspartate_aminotransferase` / AST (IU/L) [Range: 5 - 1500]
- **Explainability:** TreeSHAP highlighting transaminase and bilirubin elevations.
- **API Endpoint:** `POST /api/v1/predict/liver`

---

## 3. Deep Learning Medical Vision Model

### Chest Radiograph Pulmonary Pathology (Pneumonia Screening)
- **Model Architecture:** PyTorch Deep Convolutional Neural Network (CheXpert / NIH ChestX-ray14 architecture)
- **Model Artifact:** `backend/app/services/prediction/vision/artifacts/chest_xray_model.pt`
- **Target Classes:** Normal / Clear Lung Fields vs Infiltrate / Consolidation / Pneumonia
- **Explainability Engine:** Grad-CAM (Gradient-Weighted Class Activation Mapping)
  - Target Layer: Final convolutional feature extractor block (`features.denseblock4` / layer4)
  - Computes gradients $\alpha_k^c = \frac{1}{Z} \sum_i \sum_j \frac{\partial y^c}{\partial A_{ij}^k}$
  - Visual Overlay: Heatmap mapped over input radiograph encoded as base64 PNG data URI.
  - Localization Metrics: Peak activation coordinates $(X, Y)$ and percentage of anatomical lung zone activated.
- **API Endpoint:** `POST /api/v1/predict/image`

---

## 4. Modality Scoping Policy

AI prediction is enabled **only** for modalities with a corresponding trained model:
- **Chest X-Ray:** Supported (Pneumonia Deep CNN + Grad-CAM).
- **Brain MRI / CT / Ultrasound / ECG:** Strictly designated as **"Viewer Only (AI analysis unavailable for this modality)"**.
- No placeholder or fake prediction buttons appear on unsupported modalities.
