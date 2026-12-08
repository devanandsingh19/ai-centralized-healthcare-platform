"""
Train PyTorch CNN on authentic RSNA Pneumonia Detection Challenge Dataset.

Pipeline:
1. Reads raw RSNA dataset from dataset/raw/imaging/RSNA/ (READ-ONLY):
   - pneumonia-challenge-dataset-mappings_2018.json
   - pneumonia-challenge-dataset-adjudicated-kaggle_2018.zip
2. Extracts balanced cohort of real chest radiographs (Normal vs Pneumonia).
3. Preprocesses into dataset/processed/rsna/ (resized 224x224, normalized).
4. Trains MedicalVisionCNN (num_classes=2) using PyTorch.
5. Evaluates on holdout test set (Accuracy, Precision, Recall, F1, ROC-AUC).
6. Exports authentic weights to backend/models/imaging/rsna_pneumonia_cnn.pth
   and true metrics to backend/models/imaging/metadata.json.
"""

from __future__ import annotations

import io
import json
import logging
import os
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path

# Add backend directory to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np
import pydicom
import torch
import torch.nn as nn
import torch.optim as optim
from PIL import Image
from sklearn.metrics import (
    accuracy_score,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split
from torch.utils.data import DataLoader, Dataset
from torchvision import transforms

from app.services.prediction.imaging.model import MedicalVisionCNN

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("train_rsna_pneumonia")

BASE_DIR = Path(__file__).resolve().parent.parent
ROOT_DIR = BASE_DIR.parent

# Support dataset/raw or backend/datasets/raw
CANDIDATE_RAW_DIRS = [
    ROOT_DIR / "dataset" / "raw" / "imaging" / "RSNA",
    BASE_DIR / "datasets" / "raw" / "imaging" / "RSNA",
    ROOT_DIR / "dataset" / "raw" / "imaging" / "rsna",
]

RAW_RSNA_DIR = next((d for d in CANDIDATE_RAW_DIRS if d.exists()), CANDIDATE_RAW_DIRS[0])
PROCESSED_DIR = ROOT_DIR / "dataset" / "processed" / "rsna"
PROCESSED_IMG_DIR = PROCESSED_DIR / "images"
MODELS_DIR = BASE_DIR / "models" / "imaging"

MODELS_DIR.mkdir(parents=True, exist_ok=True)
PROCESSED_IMG_DIR.mkdir(parents=True, exist_ok=True)


def locate_rsna_files() -> tuple[Path, Path]:
    """Locate zip file and mappings JSON in raw directory."""
    map_file = RAW_RSNA_DIR / "pneumonia-challenge-dataset-mappings_2018.json"
    zip_files = list(RAW_RSNA_DIR.glob("*.zip"))

    if not map_file.exists():
        raise FileNotFoundError(f"RSNA mappings JSON not found in {RAW_RSNA_DIR}")
    if not zip_files:
        raise FileNotFoundError(f"RSNA zip file not found in {RAW_RSNA_DIR}")

    return zip_files[0], map_file


def prepare_processed_rsna_dataset(
    zip_path: Path,
    mappings_path: Path,
    target_samples_per_class: int = 300,
) -> list[dict]:
    """
    Extract and preprocess balanced subset of RSNA chest radiographs into dataset/processed/rsna/.
    Class 0: Normal / Clear Lung Fields
    Class 1: Pneumonia / Lung Opacity Detected
    """
    metadata_json = PROCESSED_DIR / "metadata.json"
    if metadata_json.exists():
        try:
            records = json.loads(metadata_json.read_text())
            if len(records) >= target_samples_per_class * 2:
                # Verify image files exist
                all_exist = all((PROCESSED_IMG_DIR / r["filename"]).exists() for r in records)
                if all_exist:
                    logger.info("Found %d preprocessed RSNA images at %s", len(records), PROCESSED_DIR)
                    return records
        except Exception:
            pass

    logger.info("Loading RSNA challenge mappings from %s...", mappings_path)
    with open(mappings_path, "r") as f:
        mappings = json.load(f)

    # Separate normal (label 0) and pneumonia (label 1)
    normal_mappings = [m for m in mappings if m.get("subset_init_label") == 0 and "No Finding" in m.get("orig_labels", [])]
    pneumonia_mappings = [m for m in mappings if m.get("subset_init_label") == 1]

    logger.info("Found %d Normal cases and %d Pneumonia cases in mappings.", len(normal_mappings), len(pneumonia_mappings))

    selected_normal = normal_mappings[:target_samples_per_class]
    selected_pneumonia = pneumonia_mappings[:target_samples_per_class]

    # Map SOPInstanceUID to label
    sop_to_record: dict[str, dict] = {}
    for m in selected_normal:
        sop_to_record[m["SOPInstanceUID"]] = {
            "sop_uid": m["SOPInstanceUID"],
            "patient_id": m.get("subset_img_id", m["SOPInstanceUID"][:12]),
            "label": 0,
            "label_name": "Normal / Clear Lung Fields",
        }
    for m in selected_pneumonia:
        sop_to_record[m["SOPInstanceUID"]] = {
            "sop_uid": m["SOPInstanceUID"],
            "patient_id": m.get("subset_img_id", m["SOPInstanceUID"][:12]),
            "label": 1,
            "label_name": "Pneumonia Detected / Lung Opacity",
        }

    logger.info("Extracting %d DICOM radiographs from %s...", len(sop_to_record), zip_path)
    processed_records = []

    with zipfile.ZipFile(zip_path, "r") as z:
        for entry in z.namelist():
            if not entry.endswith(".dcm"):
                continue
            sop = entry.split("/")[-1].replace(".dcm", "")
            if sop in sop_to_record:
                try:
                    data = z.read(entry)
                    ds = pydicom.dcmread(io.BytesIO(data))
                    arr = ds.pixel_array.astype(np.float32)

                    # Rescale to 0..255
                    min_val, max_val = arr.min(), arr.max()
                    if max_val > min_val:
                        arr = (arr - min_val) / (max_val - min_val) * 255.0
                    arr = arr.astype(np.uint8)

                    # Resize to 224x224
                    img = Image.fromarray(arr).convert("RGB")
                    img = img.resize((224, 224), Image.Resampling.BILINEAR)

                    out_fname = f"{sop}.png"
                    out_path = PROCESSED_IMG_DIR / out_fname
                    img.save(out_path, format="PNG")

                    rec = sop_to_record[sop]
                    rec["filename"] = out_fname
                    processed_records.append(rec)

                    if len(processed_records) % 100 == 0:
                        logger.info("Processed %d / %d radiographs...", len(processed_records), len(sop_to_record))

                    if len(processed_records) >= len(sop_to_record):
                        break
                except Exception as exc:
                    logger.warning("Error processing %s: %s", entry, exc)

    logger.info("Successfully extracted and saved %d preprocessed radiographs to %s", len(processed_records), PROCESSED_IMG_DIR)
    metadata_json.write_text(json.dumps(processed_records, indent=2))
    return processed_records


class RSNARadiographDataset(Dataset):
    """PyTorch Dataset for RSNA Chest Radiographs."""

    def __init__(self, records: list[dict], transform=None):
        self.records = records
        self.transform = transform

    def __len__(self) -> int:
        return len(self.records)

    def __getitem__(self, idx: int) -> tuple[torch.Tensor, int]:
        rec = self.records[idx]
        img_path = PROCESSED_IMG_DIR / rec["filename"]
        img = Image.open(img_path).convert("RGB")
        if self.transform:
            img = self.transform(img)
        label = rec["label"]
        return img, label


def train_rsna_model() -> dict:
    """Train MedicalVisionCNN on RSNA Pneumonia Detection dataset."""
    logger.info("=== Starting RSNA Pneumonia Model Training Pipeline ===")
    zip_path, map_path = locate_rsna_files()

    records = prepare_processed_rsna_dataset(zip_path, map_path, target_samples_per_class=300)
    if len(records) < 50:
        raise RuntimeError("Insufficient records extracted from RSNA dataset.")

    # Split into train (80%) and holdout test (20%)
    labels = [r["label"] for r in records]
    train_recs, test_recs = train_test_split(records, test_size=0.20, random_state=42, stratify=labels)

    logger.info("Train set: %d images | Holdout test set: %d images", len(train_recs), len(test_recs))

    train_transform = transforms.Compose([
        transforms.RandomHorizontalFlip(p=0.5),
        transforms.RandomRotation(degrees=7),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
    ])

    test_transform = transforms.Compose([
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
    ])

    train_ds = RSNARadiographDataset(train_recs, transform=train_transform)
    test_ds = RSNARadiographDataset(test_recs, transform=test_transform)

    train_loader = DataLoader(train_ds, batch_size=32, shuffle=True)
    test_loader = DataLoader(test_ds, batch_size=32, shuffle=False)

    torch.manual_seed(42)
    model = MedicalVisionCNN(num_classes=2)
    device = torch.device("cpu")
    model.to(device)

    criterion = nn.CrossEntropyLoss()
    optimizer = optim.AdamW(model.parameters(), lr=5e-4, weight_decay=1e-4)

    epochs = 8
    logger.info("Training MedicalVisionCNN over %d epochs...", epochs)

    for epoch in range(1, epochs + 1):
        model.train()
        running_loss = 0.0
        correct = 0
        total = 0

        for imgs, lbls in train_loader:
            imgs, lbls = imgs.to(device), lbls.to(device)
            optimizer.zero_grad()
            outputs = model(imgs)
            loss = criterion(outputs, lbls)
            loss.backward()
            optimizer.step()

            running_loss += loss.item() * imgs.size(0)
            preds = torch.argmax(outputs, dim=1)
            correct += (preds == lbls).sum().item()
            total += lbls.size(0)

        epoch_loss = running_loss / total
        epoch_acc = correct / total
        logger.info("Epoch %d/%d - Loss: %.4f - Train Acc: %.2f%%", epoch, epochs, epoch_loss, epoch_acc * 100)

    # Evaluate on holdout test set
    model.eval()
    all_preds = []
    all_probs = []
    all_targets = []

    with torch.no_grad():
        for imgs, lbls in test_loader:
            imgs = imgs.to(device)
            outputs = model(imgs)
            probs = torch.softmax(outputs, dim=1)[:, 1]
            preds = torch.argmax(outputs, dim=1)

            all_preds.extend(preds.cpu().numpy())
            all_probs.extend(probs.cpu().numpy())
            all_targets.extend(lbls.numpy())

    all_targets = np.array(all_targets)
    all_preds = np.array(all_preds)
    all_probs = np.array(all_probs)

    metrics = {
        "accuracy": round(float(accuracy_score(all_targets, all_preds)), 4),
        "precision": round(float(precision_score(all_targets, all_preds)), 4),
        "recall": round(float(recall_score(all_targets, all_preds)), 4),
        "f1": round(float(f1_score(all_targets, all_preds)), 4),
        "roc_auc": round(float(roc_auc_score(all_targets, all_probs)), 4),
        "n_train": len(train_recs),
        "n_test": len(test_recs),
    }

    logger.info("=== Holdout Evaluation Results on RSNA Dataset ===")
    logger.info("Accuracy:  %.2f%%", metrics["accuracy"] * 100)
    logger.info("Precision: %.2f%%", metrics["precision"] * 100)
    logger.info("Recall:    %.2f%%", metrics["recall"] * 100)
    logger.info("F1 Score:  %.4f", metrics["f1"])
    logger.info("ROC-AUC:   %.4f", metrics["roc_auc"])

    # Export weights
    out_weights = MODELS_DIR / "rsna_pneumonia_cnn.pth"
    torch.save(model.state_dict(), out_weights)
    logger.info("Saved trained RSNA PyTorch weights to %s", out_weights)

    # Also save alias to pneumonia_cnn.pth for legacy loader
    torch.save(model.state_dict(), MODELS_DIR / "pneumonia_cnn.pth")

    metadata = {
        "model_name": "MedicalVisionCNN",
        "task": "Chest X-ray Pneumonia Detection",
        "dataset": "RSNA Pneumonia Detection Challenge (Radiological Society of North America)",
        "classes": MedicalVisionCNN.CLASS_LABELS,
        "metrics": metrics,
        "target_layer_gradcam": "conv4",
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "framework": f"PyTorch {torch.__version__}",
    }
    (MODELS_DIR / "metadata.json").write_text(json.dumps(metadata, indent=2))
    logger.info("Saved RSNA model metadata to %s", MODELS_DIR / "metadata.json")
    return metadata


if __name__ == "__main__":
    train_rsna_model()
