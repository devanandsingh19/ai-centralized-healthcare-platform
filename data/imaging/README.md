# Medical Imaging AI Dataset & Modality Guide

## Overview
The AI-Powered Centralized Healthcare Platform provides dual-track medical imaging functionality:

1. **AI Image Analysis**:
   - Focus: **Chest X-ray Screening** (Pneumonia detection, pulmonary consolidations, cardiomegaly).
   - Architecture: PyTorch `MedicalVisionCNN` with Layer 4 **Grad-CAM** visual explanation.
   - Model Weights: `backend/models/imaging/pneumonia_cnn.pth`.

2. **Imaging Record & Multi-Modality Metadata Management**:
   - Supported Clinical Imaging Modalities in Database:
     - **X-Ray (CR / DX)**: AI Analysis Supported.
     - **Computed Tomography (CT)**: Metadata, DICOM tags, PACS accession stored & viewed. AI inference not claimed.
     - **Magnetic Resonance Imaging (MRI)**: Longitudinal neuro / musculoskeletal studies stored & viewed. AI inference not claimed.
     - **Ultrasound (US)**: Sonography reports and frames stored. AI inference not claimed.
     - **Electrocardiography (ECG)**: Multi-lead tracing attachments stored.

---

## Obtaining Large-Scale Public Datasets

To train on complete cohorts or extend the CNN architecture, obtain public clinical imaging datasets from the following open-access repositories:

1. **NIH ChestX-ray14 Dataset**:
   - Source: National Institutes of Health Clinical Center
   - Size: 112,120 frontal chest X-ray images across 30,805 unique patients
   - Link: [NIH Clinical Center ChestX-ray14](https://nihcc.app.box.com/v/ChestXray-NIHCC)
   - Instructions:
     ```bash
     # Download batch archives into data/imaging/nih/
     # Run preprocessing pipeline:
     python backend/scripts/train_imaging_model.py
     ```

2. **RSNA Pneumonia Detection Challenge**:
   - Source: Radiological Society of North America (RSNA) / Kaggle
   - Annotations: Expert consensus bounding boxes for lung opacities
   - Link: [Kaggle RSNA Pneumonia Detection Challenge](https://www.kaggle.com/c/rsna-pneumonia-detection-challenge)

3. **CheXpert**:
   - Source: Stanford ML Group
   - Link: [CheXpert Dataset](https://stanfordmlgroup.github.io/competitions/chexpert/)

---

## Testing with Real Images

Use the automated download script:
```bash
python backend/scripts/download_imaging_test_data.py
```
This places verified open-access clinical test radiographs into `data/imaging/test_images/`.
Upload any of these images via the frontend (`/ai` or `/medical-imaging`) or via Swagger at `POST /predict/image`.
