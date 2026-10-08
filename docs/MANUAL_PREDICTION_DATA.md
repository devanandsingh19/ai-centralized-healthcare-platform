# Manual AI Disease Prediction Test Dataset & Demonstration Guide

This guide documents the standardized synthetic clinical test cases designed for manual demonstration, quality assurance, and verification of the AI Disease Prediction pipelines.

All inputs match the exact Pydantic schemas enforced by the backend API and frontend interactive forms.

---

## Quick Reference: Prediction Endpoints

| Disease Target | REST Endpoint | Model Architecture | Machine-Readable Dataset |
| :--- | :--- | :--- | :--- |
| **Diabetes** | `POST /predict/diabetes` | `RandomForestClassifier` (Pima Indians) | [`data/manual_prediction/diabetes.json`](../data/manual_prediction/diabetes.json) |
| **Heart Disease** | `POST /predict/heart` | `GradientBoostingClassifier` (UCI Cleveland) | [`data/manual_prediction/heart.json`](../data/manual_prediction/heart.json) |
| **Kidney Disease** | `POST /predict/kidney` | `RandomForestClassifier` (UCI CKD) | [`data/manual_prediction/kidney.json`](../data/manual_prediction/kidney.json) |
| **Liver Disease** | `POST /predict/liver` | `RandomForestClassifier` (ILPD OpenML) | [`data/manual_prediction/liver.json`](../data/manual_prediction/liver.json) |
| **Chest X-ray** | `POST /predict/image` | `MedicalVisionCNN` (PyTorch + Grad-CAM) | [`data/imaging/test_images/`](../data/imaging/test_images/) |

---

## How to Test

### 1. Via Swagger UI
1. Navigate to: `http://localhost:8000/docs`
2. Scroll to the **AI Disease & Imaging Prediction** section.
3. Click on the target endpoint (`/predict/diabetes`, `/predict/heart`, `/predict/kidney`, or `/predict/liver`).
4. Click **Try it out**.
5. Copy and paste any of the JSON payloads below into the request body.
6. Click **Execute** and review the HTTP 200 response containing `prediction`, `confidence`, and full `explanation.feature_attributions`.

### 2. Via Frontend Web App
1. Log in to the application at `http://localhost:3000`.
2. Navigate to the **AI Diagnostic Engine** page (`/ai`).
3. Select the target tab (**Type 2 Diabetes**, **Cardiovascular**, **Kidney Disease**, or **Liver Disease**).
4. Enter the feature values corresponding to any test case below.
5. Click **Run Diagnostic Assessment** to visualize the live model inference and SHAP explainability chart.

---

## 1. Type 2 Diabetes Mellitus Test Cases (`diabetes.json`)

### Case `DM-001`: Young adult healthy baseline control, asymptomatic
- **Empirical Model Output:** `Low Risk of Diabetes (Negative)` (Confidence: 96.2%, Probability: 0.038)
- **Top Attributed Factor:** `None`
```json
{
  "glucose": 88.0,
  "bmi": 21.4,
  "age": 24.0,
  "blood_pressure": 72.0,
  "insulin": 45.0,
  "pregnancies": 0,
  "skin_thickness": 16.0,
  "hba1c": 5.1,
  "diabetes_pedigree_function": 0.22
}
```

### Case `DM-002`: Middle-aged patient with mild impaired fasting glucose and overweight BMI
- **Empirical Model Output:** `Low Risk of Diabetes (Negative)` (Confidence: 73.3%, Probability: 0.267)
- **Top Attributed Factor:** `None`
```json
{
  "glucose": 112.0,
  "bmi": 27.8,
  "age": 42.0,
  "blood_pressure": 82.0,
  "insulin": 92.0,
  "pregnancies": 1,
  "skin_thickness": 22.0,
  "hba1c": 5.8,
  "diabetes_pedigree_function": 0.38
}
```

### Case `DM-003`: Adult with prediabetes, borderline hypertension, and maternal family history
- **Empirical Model Output:** `Low Risk of Diabetes (Negative)` (Confidence: 58.0%, Probability: 0.420)
- **Top Attributed Factor:** `None`
```json
{
  "glucose": 126.0,
  "bmi": 29.5,
  "age": 49.0,
  "blood_pressure": 86.0,
  "insulin": 120.0,
  "pregnancies": 2,
  "skin_thickness": 26.0,
  "hba1c": 6.2,
  "diabetes_pedigree_function": 0.54
}
```

### Case `DM-004`: Overt Type 2 Diabetes Mellitus with significant hyperglycemia and obesity
- **Empirical Model Output:** `High Risk of Diabetes (Positive)` (Confidence: 83.1%, Probability: 0.831)
- **Top Attributed Factor:** `None`
```json
{
  "glucose": 178.0,
  "bmi": 34.2,
  "age": 52.0,
  "blood_pressure": 88.0,
  "insulin": 165.0,
  "pregnancies": 3,
  "skin_thickness": 32.0,
  "hba1c": 7.9,
  "diabetes_pedigree_function": 0.72
}
```

### Case `DM-005`: Senior patient with severe uncontrolled hyperglycemia and hyperinsulinemia
- **Empirical Model Output:** `High Risk of Diabetes (Positive)` (Confidence: 67.4%, Probability: 0.674)
- **Top Attributed Factor:** `None`
```json
{
  "glucose": 215.0,
  "bmi": 38.6,
  "age": 64.0,
  "blood_pressure": 94.0,
  "insulin": 240.0,
  "pregnancies": 4,
  "skin_thickness": 38.0,
  "hba1c": 9.4,
  "diabetes_pedigree_function": 1.15
}
```

### Case `DM-006`: Athletic female adult, normal glucose tolerance and low BMI
- **Empirical Model Output:** `Low Risk of Diabetes (Negative)` (Confidence: 94.0%, Probability: 0.060)
- **Top Attributed Factor:** `None`
```json
{
  "glucose": 82.0,
  "bmi": 20.1,
  "age": 31.0,
  "blood_pressure": 68.0,
  "insulin": 38.0,
  "pregnancies": 0,
  "skin_thickness": 14.0,
  "hba1c": 4.9,
  "diabetes_pedigree_function": 0.18
}
```

### Case `DM-007`: Elderly patient with moderate metabolic syndrome
- **Empirical Model Output:** `Low Risk of Diabetes (Negative)` (Confidence: 54.9%, Probability: 0.451)
- **Top Attributed Factor:** `None`
```json
{
  "glucose": 142.0,
  "bmi": 31.0,
  "age": 68.0,
  "blood_pressure": 84.0,
  "insulin": 110.0,
  "pregnancies": 2,
  "skin_thickness": 24.0,
  "hba1c": 6.6,
  "diabetes_pedigree_function": 0.45
}
```

### Case `DM-008`: Young adult with elevated genetic pedigree but active lifestyle
- **Empirical Model Output:** `Low Risk of Diabetes (Negative)` (Confidence: 94.1%, Probability: 0.059)
- **Top Attributed Factor:** `None`
```json
{
  "glucose": 96.0,
  "bmi": 23.8,
  "age": 28.0,
  "blood_pressure": 74.0,
  "insulin": 60.0,
  "pregnancies": 0,
  "skin_thickness": 18.0,
  "hba1c": 5.2,
  "diabetes_pedigree_function": 0.95
}
```

### Case `DM-009`: Post-gestational female with persistent impaired glucose tolerance
- **Empirical Model Output:** `High Risk of Diabetes (Positive)` (Confidence: 51.9%, Probability: 0.519)
- **Top Attributed Factor:** `None`
```json
{
  "glucose": 138.0,
  "bmi": 32.4,
  "age": 36.0,
  "blood_pressure": 80.0,
  "insulin": 135.0,
  "pregnancies": 3,
  "skin_thickness": 28.0,
  "hba1c": 6.4,
  "diabetes_pedigree_function": 0.62
}
```

### Case `DM-010`: Acute presentation of marked hyperosmolar hyperglycemia in elderly male
- **Empirical Model Output:** `High Risk of Diabetes (Positive)` (Confidence: 66.5%, Probability: 0.665)
- **Top Attributed Factor:** `None`
```json
{
  "glucose": 260.0,
  "bmi": 36.0,
  "age": 71.0,
  "blood_pressure": 96.0,
  "insulin": 310.0,
  "pregnancies": 0,
  "skin_thickness": 30.0,
  "hba1c": 11.2,
  "diabetes_pedigree_function": 0.88
}
```

---

## 2. Cardiovascular / Heart Disease Test Cases (`heart.json`)

### Case `CVD-001`: Young asymptomatic female athlete with normal exercise tolerance
- **Empirical Model Output:** `High Risk of Coronary Heart Disease (Positive)` (Confidence: 93.2%, Probability: 0.932)
- **Top Attributed Factor:** `None`
```json
{
  "age": 28.0,
  "sex": 0,
  "chest_pain_type": 0,
  "resting_bp": 110.0,
  "cholesterol": 165.0,
  "fasting_bs": 0,
  "resting_ecg": 0,
  "max_hr": 182.0,
  "exercise_angina": 0,
  "oldpeak": 0.0,
  "st_slope": 0
}
```

### Case `CVD-002`: Middle-aged male with normal hemodynamics and mild borderline cholesterol
- **Empirical Model Output:** `High Risk of Coronary Heart Disease (Positive)` (Confidence: 99.4%, Probability: 0.994)
- **Top Attributed Factor:** `None`
```json
{
  "age": 44.0,
  "sex": 1,
  "chest_pain_type": 1,
  "resting_bp": 120.0,
  "cholesterol": 205.0,
  "fasting_bs": 0,
  "resting_ecg": 0,
  "max_hr": 165.0,
  "exercise_angina": 0,
  "oldpeak": 0.2,
  "st_slope": 0
}
```

### Case `CVD-003`: Adult female with atypical chest discomfort and non-ischemic stress test
- **Empirical Model Output:** `High Risk of Coronary Heart Disease (Positive)` (Confidence: 99.6%, Probability: 0.996)
- **Top Attributed Factor:** `None`
```json
{
  "age": 51.0,
  "sex": 0,
  "chest_pain_type": 1,
  "resting_bp": 128.0,
  "cholesterol": 220.0,
  "fasting_bs": 0,
  "resting_ecg": 1,
  "max_hr": 152.0,
  "exercise_angina": 0,
  "oldpeak": 0.4,
  "st_slope": 1
}
```

### Case `CVD-004`: Hypertensive male with exertional angina and positive ST depression
- **Empirical Model Output:** `Low Risk of Coronary Heart Disease (Negative)` (Confidence: 98.5%, Probability: 0.015)
- **Top Attributed Factor:** `None`
```json
{
  "age": 58.0,
  "sex": 1,
  "chest_pain_type": 3,
  "resting_bp": 148.0,
  "cholesterol": 265.0,
  "fasting_bs": 1,
  "resting_ecg": 1,
  "max_hr": 128.0,
  "exercise_angina": 1,
  "oldpeak": 2.2,
  "st_slope": 1
}
```

### Case `CVD-005`: High-risk senior male with multi-vessel coronary presentation and severe ischemia
- **Empirical Model Output:** `Low Risk of Coronary Heart Disease (Negative)` (Confidence: 96.5%, Probability: 0.035)
- **Top Attributed Factor:** `None`
```json
{
  "age": 67.0,
  "sex": 1,
  "chest_pain_type": 3,
  "resting_bp": 165.0,
  "cholesterol": 298.0,
  "fasting_bs": 1,
  "resting_ecg": 2,
  "max_hr": 112.0,
  "exercise_angina": 1,
  "oldpeak": 3.4,
  "st_slope": 2
}
```

### Case `CVD-006`: Normotensive adult male presenting with non-anginal musculoskeletal pain
- **Empirical Model Output:** `High Risk of Coronary Heart Disease (Positive)` (Confidence: 99.6%, Probability: 0.996)
- **Top Attributed Factor:** `None`
```json
{
  "age": 39.0,
  "sex": 1,
  "chest_pain_type": 2,
  "resting_bp": 118.0,
  "cholesterol": 182.0,
  "fasting_bs": 0,
  "resting_ecg": 0,
  "max_hr": 172.0,
  "exercise_angina": 0,
  "oldpeak": 0.0,
  "st_slope": 0
}
```

### Case `CVD-007`: Elderly female with left ventricular hypertrophy on ECG and exertional fatigue
- **Empirical Model Output:** `High Risk of Coronary Heart Disease (Positive)` (Confidence: 72.0%, Probability: 0.720)
- **Top Attributed Factor:** `None`
```json
{
  "age": 72.0,
  "sex": 0,
  "chest_pain_type": 2,
  "resting_bp": 155.0,
  "cholesterol": 245.0,
  "fasting_bs": 0,
  "resting_ecg": 2,
  "max_hr": 130.0,
  "exercise_angina": 1,
  "oldpeak": 1.6,
  "st_slope": 1
}
```

### Case `CVD-008`: Young adult with isolated hypercholesterolemia without ischemic symptoms
- **Empirical Model Output:** `Low Risk of Coronary Heart Disease (Negative)` (Confidence: 96.0%, Probability: 0.040)
- **Top Attributed Factor:** `None`
```json
{
  "age": 34.0,
  "sex": 1,
  "chest_pain_type": 0,
  "resting_bp": 122.0,
  "cholesterol": 280.0,
  "fasting_bs": 0,
  "resting_ecg": 0,
  "max_hr": 168.0,
  "exercise_angina": 0,
  "oldpeak": 0.1,
  "st_slope": 0
}
```

### Case `CVD-009`: Middle-aged diabetic male with silent myocardial ischemia indicators
- **Empirical Model Output:** `Low Risk of Coronary Heart Disease (Negative)` (Confidence: 92.8%, Probability: 0.071)
- **Top Attributed Factor:** `None`
```json
{
  "age": 56.0,
  "sex": 1,
  "chest_pain_type": 3,
  "resting_bp": 140.0,
  "cholesterol": 250.0,
  "fasting_bs": 1,
  "resting_ecg": 1,
  "max_hr": 122.0,
  "exercise_angina": 1,
  "oldpeak": 2.6,
  "st_slope": 2
}
```

### Case `CVD-010`: Post-menopausal female with atypical angina and moderate chronotropic incompetence
- **Empirical Model Output:** `Low Risk of Coronary Heart Disease (Negative)` (Confidence: 51.7%, Probability: 0.483)
- **Top Attributed Factor:** `None`
```json
{
  "age": 63.0,
  "sex": 0,
  "chest_pain_type": 3,
  "resting_bp": 138.0,
  "cholesterol": 235.0,
  "fasting_bs": 0,
  "resting_ecg": 1,
  "max_hr": 125.0,
  "exercise_angina": 1,
  "oldpeak": 1.8,
  "st_slope": 1
}
```

---

## 3. Chronic Kidney Disease (CKD) Test Cases (`kidney.json`)

### Case `CKD-001`: Healthy young adult with normal renal clearance and negative proteinuria
- **Empirical Model Output:** `Low Risk of Chronic Kidney Disease (CKD Negative)` (Confidence: 99.2%, Probability: 0.008)
- **Top Attributed Factor:** `None`
```json
{
  "age": 26.0,
  "blood_pressure": 70.0,
  "specific_gravity": 1.025,
  "albumin": 0.0,
  "sugar": 0.0,
  "serum_creatinine": 0.8,
  "blood_urea": 22.0,
  "hemoglobin": 15.2,
  "blood_glucose_random": 92.0,
  "sodium": 142.0,
  "potassium": 4.1,
  "packed_cell_volume": 46.0,
  "white_blood_cell_count": 6800.0,
  "hypertension": 0,
  "diabetes_mellitus": 0
}
```

### Case `CKD-002`: Middle-aged healthy adult, baseline serum creatinine 0.9 mg/dL
- **Empirical Model Output:** `Low Risk of Chronic Kidney Disease (CKD Negative)` (Confidence: 98.4%, Probability: 0.016)
- **Top Attributed Factor:** `None`
```json
{
  "age": 41.0,
  "blood_pressure": 76.0,
  "specific_gravity": 1.02,
  "albumin": 0.0,
  "sugar": 0.0,
  "serum_creatinine": 0.9,
  "blood_urea": 28.0,
  "hemoglobin": 14.5,
  "blood_glucose_random": 105.0,
  "sodium": 140.0,
  "potassium": 4.3,
  "packed_cell_volume": 43.0,
  "white_blood_cell_count": 7400.0,
  "hypertension": 0,
  "diabetes_mellitus": 0
}
```

### Case `CKD-003`: Hypertensive adult with trace microalbuminuria and early renal hyperfiltration
- **Empirical Model Output:** `High Risk of Chronic Kidney Disease (CKD Positive)` (Confidence: 79.1%, Probability: 0.791)
- **Top Attributed Factor:** `None`
```json
{
  "age": 48.0,
  "blood_pressure": 84.0,
  "specific_gravity": 1.018,
  "albumin": 1.0,
  "sugar": 0.0,
  "serum_creatinine": 1.2,
  "blood_urea": 38.0,
  "hemoglobin": 13.6,
  "blood_glucose_random": 118.0,
  "sodium": 138.0,
  "potassium": 4.4,
  "packed_cell_volume": 40.0,
  "white_blood_cell_count": 8100.0,
  "hypertension": 1,
  "diabetes_mellitus": 0
}
```

### Case `CKD-004`: Stage 3 Chronic Kidney Disease with elevated creatinine and moderate anemia
- **Empirical Model Output:** `High Risk of Chronic Kidney Disease (CKD Positive)` (Confidence: 100.0%, Probability: 1.000)
- **Top Attributed Factor:** `None`
```json
{
  "age": 62.0,
  "blood_pressure": 90.0,
  "specific_gravity": 1.012,
  "albumin": 2.0,
  "sugar": 1.0,
  "serum_creatinine": 2.4,
  "blood_urea": 62.0,
  "hemoglobin": 10.8,
  "blood_glucose_random": 145.0,
  "sodium": 134.0,
  "potassium": 5.1,
  "packed_cell_volume": 33.0,
  "white_blood_cell_count": 9200.0,
  "hypertension": 1,
  "diabetes_mellitus": 1
}
```

### Case `CKD-005`: Stage 4-5 Advanced Diabetic Nephropathy with azotemia and hyperkalemia
- **Empirical Model Output:** `High Risk of Chronic Kidney Disease (CKD Positive)` (Confidence: 100.0%, Probability: 1.000)
- **Top Attributed Factor:** `None`
```json
{
  "age": 70.0,
  "blood_pressure": 100.0,
  "specific_gravity": 1.008,
  "albumin": 4.0,
  "sugar": 2.0,
  "serum_creatinine": 4.6,
  "blood_urea": 118.0,
  "hemoglobin": 8.4,
  "blood_glucose_random": 190.0,
  "sodium": 130.0,
  "potassium": 5.8,
  "packed_cell_volume": 26.0,
  "white_blood_cell_count": 11400.0,
  "hypertension": 1,
  "diabetes_mellitus": 1
}
```

### Case `CKD-006`: Elderly patient with benign age-related mild GFR attenuation
- **Empirical Model Output:** `Low Risk of Chronic Kidney Disease (CKD Negative)` (Confidence: 51.3%, Probability: 0.487)
- **Top Attributed Factor:** `None`
```json
{
  "age": 75.0,
  "blood_pressure": 78.0,
  "specific_gravity": 1.019,
  "albumin": 0.0,
  "sugar": 0.0,
  "serum_creatinine": 1.1,
  "blood_urea": 36.0,
  "hemoglobin": 13.1,
  "blood_glucose_random": 102.0,
  "sodium": 139.0,
  "potassium": 4.2,
  "packed_cell_volume": 39.0,
  "white_blood_cell_count": 6900.0,
  "hypertension": 0,
  "diabetes_mellitus": 0
}
```

### Case `CKD-007`: Glomerulonephritis suspect with isolated nephrotic-range proteinuria
- **Empirical Model Output:** `High Risk of Chronic Kidney Disease (CKD Positive)` (Confidence: 99.9%, Probability: 0.999)
- **Top Attributed Factor:** `None`
```json
{
  "age": 35.0,
  "blood_pressure": 86.0,
  "specific_gravity": 1.015,
  "albumin": 3.0,
  "sugar": 0.0,
  "serum_creatinine": 1.6,
  "blood_urea": 48.0,
  "hemoglobin": 12.0,
  "blood_glucose_random": 95.0,
  "sodium": 136.0,
  "potassium": 4.6,
  "packed_cell_volume": 36.0,
  "white_blood_cell_count": 8600.0,
  "hypertension": 1,
  "diabetes_mellitus": 0
}
```

### Case `CKD-008`: Young adult with transient dehydration, normal electrolytes
- **Empirical Model Output:** `Low Risk of Chronic Kidney Disease (CKD Negative)` (Confidence: 99.3%, Probability: 0.007)
- **Top Attributed Factor:** `None`
```json
{
  "age": 22.0,
  "blood_pressure": 74.0,
  "specific_gravity": 1.028,
  "albumin": 0.0,
  "sugar": 0.0,
  "serum_creatinine": 1.0,
  "blood_urea": 34.0,
  "hemoglobin": 15.8,
  "blood_glucose_random": 88.0,
  "sodium": 143.0,
  "potassium": 4.0,
  "packed_cell_volume": 47.0,
  "white_blood_cell_count": 7200.0,
  "hypertension": 0,
  "diabetes_mellitus": 0
}
```

### Case `CKD-009`: Longstanding hypertensive nephrosclerosis with fixed low specific gravity
- **Empirical Model Output:** `High Risk of Chronic Kidney Disease (CKD Positive)` (Confidence: 100.0%, Probability: 1.000)
- **Top Attributed Factor:** `None`
```json
{
  "age": 64.0,
  "blood_pressure": 96.0,
  "specific_gravity": 1.01,
  "albumin": 2.0,
  "sugar": 0.0,
  "serum_creatinine": 2.1,
  "blood_urea": 58.0,
  "hemoglobin": 11.2,
  "blood_glucose_random": 110.0,
  "sodium": 135.0,
  "potassium": 4.9,
  "packed_cell_volume": 34.0,
  "white_blood_cell_count": 8900.0,
  "hypertension": 1,
  "diabetes_mellitus": 0
}
```

### Case `CKD-010`: Diabetic patient with progressive albuminuria and normocytic anemia
- **Empirical Model Output:** `High Risk of Chronic Kidney Disease (CKD Positive)` (Confidence: 100.0%, Probability: 1.000)
- **Top Attributed Factor:** `None`
```json
{
  "age": 57.0,
  "blood_pressure": 88.0,
  "specific_gravity": 1.014,
  "albumin": 3.0,
  "sugar": 2.0,
  "serum_creatinine": 2.8,
  "blood_urea": 74.0,
  "hemoglobin": 10.1,
  "blood_glucose_random": 165.0,
  "sodium": 133.0,
  "potassium": 5.2,
  "packed_cell_volume": 31.0,
  "white_blood_cell_count": 9800.0,
  "hypertension": 1,
  "diabetes_mellitus": 1
}
```

---

## 4. Hepatic / Liver Disease Test Cases (`liver.json`)

### Case `HEP-001`: Healthy young female, normal transaminases and bilirubin
- **Empirical Model Output:** `Low Risk of Hepatic / Liver Disease (Negative)` (Confidence: 60.4%, Probability: 0.396)
- **Top Attributed Factor:** `None`
```json
{
  "age": 25.0,
  "gender": "Female",
  "total_bilirubin": 0.7,
  "direct_bilirubin": 0.2,
  "alkaline_phosphotase": 140.0,
  "alamine_aminotransferase": 20.0,
  "aspartate_aminotransferase": 22.0,
  "total_proteins": 7.2,
  "albumin": 4.3,
  "albumin_and_globulin_ratio": 1.4
}
```

### Case `HEP-002`: Healthy middle-aged male, baseline liver panel
- **Empirical Model Output:** `High Risk of Hepatic / Liver Disease (Positive)` (Confidence: 53.4%, Probability: 0.534)
- **Top Attributed Factor:** `None`
```json
{
  "age": 38.0,
  "gender": "Male",
  "total_bilirubin": 0.9,
  "direct_bilirubin": 0.3,
  "alkaline_phosphotase": 165.0,
  "alamine_aminotransferase": 28.0,
  "aspartate_aminotransferase": 26.0,
  "total_proteins": 6.9,
  "albumin": 4.0,
  "albumin_and_globulin_ratio": 1.3
}
```

### Case `HEP-003`: Mild benign non-alcoholic fatty liver changes with borderline transaminitis
- **Empirical Model Output:** `High Risk of Hepatic / Liver Disease (Positive)` (Confidence: 74.7%, Probability: 0.747)
- **Top Attributed Factor:** `None`
```json
{
  "age": 45.0,
  "gender": "Male",
  "total_bilirubin": 1.2,
  "direct_bilirubin": 0.4,
  "alkaline_phosphotase": 210.0,
  "alamine_aminotransferase": 55.0,
  "aspartate_aminotransferase": 48.0,
  "total_proteins": 6.8,
  "albumin": 3.8,
  "albumin_and_globulin_ratio": 1.1
}
```

### Case `HEP-004`: Acute viral hepatitis presentation with prominent ALT and AST spike
- **Empirical Model Output:** `High Risk of Hepatic / Liver Disease (Positive)` (Confidence: 98.5%, Probability: 0.985)
- **Top Attributed Factor:** `None`
```json
{
  "age": 34.0,
  "gender": "Male",
  "total_bilirubin": 4.5,
  "direct_bilirubin": 2.1,
  "alkaline_phosphotase": 285.0,
  "alamine_aminotransferase": 420.0,
  "aspartate_aminotransferase": 360.0,
  "total_proteins": 6.5,
  "albumin": 3.6,
  "albumin_and_globulin_ratio": 1.0
}
```

### Case `HEP-005`: Chronic hepatic cirrhosis with hypoalbuminemia, reversed A/G ratio, and jaundice
- **Empirical Model Output:** `High Risk of Hepatic / Liver Disease (Positive)` (Confidence: 95.8%, Probability: 0.958)
- **Top Attributed Factor:** `None`
```json
{
  "age": 58.0,
  "gender": "Male",
  "total_bilirubin": 6.8,
  "direct_bilirubin": 3.4,
  "alkaline_phosphotase": 380.0,
  "alamine_aminotransferase": 115.0,
  "aspartate_aminotransferase": 140.0,
  "total_proteins": 5.4,
  "albumin": 2.4,
  "albumin_and_globulin_ratio": 0.7
}
```

### Case `HEP-006`: Obstructive cholestatic injury with marked alkaline phosphatase elevation
- **Empirical Model Output:** `High Risk of Hepatic / Liver Disease (Positive)` (Confidence: 97.8%, Probability: 0.978)
- **Top Attributed Factor:** `None`
```json
{
  "age": 52.0,
  "gender": "Female",
  "total_bilirubin": 5.2,
  "direct_bilirubin": 3.8,
  "alkaline_phosphotase": 620.0,
  "alamine_aminotransferase": 75.0,
  "aspartate_aminotransferase": 82.0,
  "total_proteins": 6.4,
  "albumin": 3.5,
  "albumin_and_globulin_ratio": 0.9
}
```

### Case `HEP-007`: Elderly male with isolated mild elevation of alkaline phosphatase
- **Empirical Model Output:** `High Risk of Hepatic / Liver Disease (Positive)` (Confidence: 71.8%, Probability: 0.718)
- **Top Attributed Factor:** `None`
```json
{
  "age": 72.0,
  "gender": "Male",
  "total_bilirubin": 0.8,
  "direct_bilirubin": 0.2,
  "alkaline_phosphotase": 230.0,
  "alamine_aminotransferase": 32.0,
  "aspartate_aminotransferase": 30.0,
  "total_proteins": 6.6,
  "albumin": 3.7,
  "albumin_and_globulin_ratio": 1.1
}
```

### Case `HEP-008`: Asymptomatic Gilbert syndrome profile (isolated mild unconjugated bilirubin)
- **Empirical Model Output:** `High Risk of Hepatic / Liver Disease (Positive)` (Confidence: 53.5%, Probability: 0.535)
- **Top Attributed Factor:** `None`
```json
{
  "age": 29.0,
  "gender": "Male",
  "total_bilirubin": 2.4,
  "direct_bilirubin": 0.3,
  "alkaline_phosphotase": 150.0,
  "alamine_aminotransferase": 24.0,
  "aspartate_aminotransferase": 22.0,
  "total_proteins": 7.0,
  "albumin": 4.2,
  "albumin_and_globulin_ratio": 1.4
}
```

### Case `HEP-009`: Alcoholic liver disease suspect with AST > ALT transaminase ratio
- **Empirical Model Output:** `High Risk of Hepatic / Liver Disease (Positive)` (Confidence: 96.9%, Probability: 0.969)
- **Top Attributed Factor:** `None`
```json
{
  "age": 49.0,
  "gender": "Male",
  "total_bilirubin": 3.2,
  "direct_bilirubin": 1.6,
  "alkaline_phosphotase": 310.0,
  "alamine_aminotransferase": 68.0,
  "aspartate_aminotransferase": 155.0,
  "total_proteins": 6.1,
  "albumin": 3.1,
  "albumin_and_globulin_ratio": 0.8
}
```

### Case `HEP-010`: End-stage decompensated liver failure with severe synthetic compromise
- **Empirical Model Output:** `High Risk of Hepatic / Liver Disease (Positive)` (Confidence: 97.2%, Probability: 0.972)
- **Top Attributed Factor:** `None`
```json
{
  "age": 65.0,
  "gender": "Male",
  "total_bilirubin": 12.5,
  "direct_bilirubin": 6.4,
  "alkaline_phosphotase": 440.0,
  "alamine_aminotransferase": 85.0,
  "aspartate_aminotransferase": 110.0,
  "total_proteins": 4.8,
  "albumin": 1.9,
  "albumin_and_globulin_ratio": 0.5
}
```

