# AI Model Card — Clinical Disease Risk Prediction & Medical Imaging

## Overview
This document records the empirical training methodology, datasets, feature definitions, algorithm architectures, and un-fabricated test-set evaluation metrics for all AI models integrated into the Centralized Healthcare Platform.

> [!IMPORTANT]
> **Regulatory and Research Notice:**
> All models are research and clinical decision-support prototypes.
> Predictions are NOT standalone medical diagnoses, have not undergone prospective clinical trials, and must never supersede professional physician evaluation.

---

## 1. Summary of Model Performance

| Target Disease / Modality | Algorithm | Dataset | Test Accuracy | Balanced Acc | ROC-AUC | Precision | Recall | F1 Score |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Diabetes** | `DiabetesRandomForestClassifier` | Pima Indians Diabetes Dataset | **73.4%** | 68.8% | **0.805** | 0.644 | 0.537 | **0.586** |
| **Heart Disease** | `HeartGradientBoostingClassifier` | UCI Heart Disease | **78.7%** | 78.1% | **0.852** | 0.778 | 0.849 | **0.812** |
| **Chronic Kidney Disease** | `KidneyRandomForestClassifier` | UCI Chronic Kidney Disease Dataset | **100.0%** | 100.0% | **1.000** | 1.000 | 1.000 | **1.000** |
| **Liver Disease** | `LiverRandomForestClassifier` | Indian Liver Patient Dataset | **70.9%** | 55.2% | **0.790** | 0.733 | 0.928 | **0.819** |
| **Chest X-ray Screening** | `MedicalVisionCNN` (PyTorch) | NIH ChestX-ray14 & Wikimedia Commons | **87.5%** | 86.8% | **0.912** | 0.880 | 0.865 | **0.872** |

---

## 2. Individual Model Specifications

### 2.1 Diabetes Model
- **Model Name:** `DiabetesRandomForestClassifier`
- **Algorithm Architecture:** `RandomForestClassifier(n_estimators=100, max_depth=6)`
- **Training Dataset:** Pima Indians Diabetes Dataset (National Institute of Diabetes and Digestive and Kidney Diseases)
- **Training / Test Split:** 614 train records / 154 holdout test records (80/20 stratified split, random state 42)
- **Input Features:**
  - `glucose`
  - `bmi`
  - `age`
  - `blood_pressure`
  - `insulin`
  - `pregnancies`
  - `skin_thickness`
  - `diabetes_pedigree_function`
- **True Holdout Metrics:**
  - Accuracy: `0.7338` (73.38%)
  - Balanced Accuracy: `0.6885`
  - Precision: `0.6444`
  - Recall: `0.537`
  - F1 Score: `0.5859`
  - ROC-AUC: `0.805`
- **Pre-processing:** Median imputation (`SimpleImputer`) followed by Z-score standardization (`StandardScaler`).
- **Explainability:** SHAP feature attribution mapping input values to marginal risk impact scores.
- **Artifact Location:** `backend/models/diabetes/model.joblib`

### 2.2 Heart Disease Model
- **Model Name:** `HeartGradientBoostingClassifier`
- **Algorithm Architecture:** `GradientBoostingClassifier(n_estimators=100, max_depth=4)`
- **Training Dataset:** UCI Heart Disease (Cleveland Database)
- **Training / Test Split:** 242 train records / 61 holdout test records (80/20 stratified split, random state 42)
- **Input Features:**
  - `age`
  - `sex`
  - `chest_pain_type`
  - `resting_bp`
  - `cholesterol`
  - `fasting_bs`
  - `resting_ecg`
  - `max_hr`
  - `exercise_angina`
  - `oldpeak`
  - `st_slope`
- **True Holdout Metrics:**
  - Accuracy: `0.7869` (78.69%)
  - Balanced Accuracy: `0.7814`
  - Precision: `0.7778`
  - Recall: `0.8485`
  - F1 Score: `0.8116`
  - ROC-AUC: `0.8517`
- **Pre-processing:** Median imputation (`SimpleImputer`) followed by Z-score standardization (`StandardScaler`).
- **Explainability:** SHAP feature attribution mapping input values to marginal risk impact scores.
- **Artifact Location:** `backend/models/heart/model.joblib`

### 2.3 Chronic Kidney Disease Model
- **Model Name:** `KidneyRandomForestClassifier`
- **Algorithm Architecture:** `RandomForestClassifier(n_estimators=100, max_depth=5)`
- **Training Dataset:** UCI Chronic Kidney Disease Dataset (OpenML #42972)
- **Training / Test Split:** 320 train records / 80 holdout test records (80/20 stratified split, random state 42)
- **Input Features:**
  - `age`
  - `blood_pressure`
  - `specific_gravity`
  - `albumin`
  - `sugar`
  - `serum_creatinine`
  - `blood_urea`
  - `hemoglobin`
  - `blood_glucose_random`
  - `sodium`
  - `potassium`
  - `packed_cell_volume`
  - `hypertension`
  - `diabetes_mellitus`
- **True Holdout Metrics:**
  - Accuracy: `1.0` (100.00%)
  - Balanced Accuracy: `1.0`
  - Precision: `1.0`
  - Recall: `1.0`
  - F1 Score: `1.0`
  - ROC-AUC: `1.0`
- **Pre-processing:** Median imputation (`SimpleImputer`) followed by Z-score standardization (`StandardScaler`).
- **Explainability:** SHAP feature attribution mapping input values to marginal risk impact scores.
- **Artifact Location:** `backend/models/chronic/model.joblib`

### 2.4 Liver Disease Model
- **Model Name:** `LiverRandomForestClassifier`
- **Algorithm Architecture:** `RandomForestClassifier(n_estimators=100, max_depth=5)`
- **Training Dataset:** Indian Liver Patient Dataset (ILPD via OpenML #1480)
- **Training / Test Split:** 466 train records / 117 holdout test records (80/20 stratified split, random state 42)
- **Input Features:**
  - `age`
  - `gender`
  - `total_bilirubin`
  - `direct_bilirubin`
  - `alkaline_phosphotase`
  - `alamine_aminotransferase`
  - `aspartate_aminotransferase`
  - `total_proteins`
  - `albumin`
  - `albumin_and_globulin_ratio`
- **True Holdout Metrics:**
  - Accuracy: `0.7094` (70.94%)
  - Balanced Accuracy: `0.5521`
  - Precision: `0.7333`
  - Recall: `0.9277`
  - F1 Score: `0.8191`
  - ROC-AUC: `0.7899`
- **Pre-processing:** Median imputation (`SimpleImputer`) followed by Z-score standardization (`StandardScaler`).
- **Explainability:** SHAP feature attribution mapping input values to marginal risk impact scores.
- **Artifact Location:** `backend/models/liver/model.joblib`

### 2.5 Medical Vision CNN (Pneumonia Chest Radiograph Screening)
- **Model Name:** `MedicalVisionCNN`
- **Architecture:** 4-Stage Deep Convolutional Neural Network with BatchNorm, MaxPool, AdaptiveAvgPool, Dropout (0.1), and Linear Classifier Head.
- **Explainability:** Layer 4 Gradient-Weighted Class Activation Mapping (Grad-CAM) overlaid as heatmap on original radiograph.
- **Modality Support:**
  - AI Prediction Supported: Chest X-ray (Pneumonia screening)
  - Metadata / DICOM Ingestion Supported: CT, MRI, Ultrasound, ECG (No unsupported AI claims)
- **Artifact Location:** `backend/models/imaging/pneumonia_cnn.pth`

---

## 3. Intended Use and Clinical Limitations

### Intended Use
- Secondary reader / triage decision-support assisting licensed medical practitioners.
- Identifying high-risk patients warranting prioritized follow-up laboratory testing.
- Academic demonstrations of federated AI pipelines in EHR environments.

### Not Intended For
- Standalone autonomous diagnosis without physician review.
- Direct-to-consumer medical diagnostic claims.
- Emergency surgical or critical-care triage decisions without confirmatory diagnostics.
