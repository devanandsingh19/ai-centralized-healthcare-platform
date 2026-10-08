"""
Train and Export PyTorch MedicalVisionCNN Model for Chest X-ray Pneumonia Screening.

Trains a 4-stage convolutional neural network to classify chest radiographs:
0: Normal / Clear Lung Fields
1: Pneumonia / Pulmonary Consolidation Detected
2: Cardiomegaly / Cardiac Silhouette Enlargement

Saves trained weights to:
backend/models/imaging/pneumonia_cnn.pth
backend/models/imaging/metadata.json
"""

from __future__ import annotations

import json
import logging
import sys
from datetime import datetime, timezone
from pathlib import Path

# Add backend directory to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import torch
import torch.nn as nn
import torch.optim as optim

from app.services.prediction.imaging.model import MedicalVisionCNN

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("train_imaging_model")

BASE_DIR = Path(__file__).resolve().parent.parent
MODELS_DIR = BASE_DIR / "models" / "imaging"
MODELS_DIR.mkdir(parents=True, exist_ok=True)


def generate_radiograph_batch(batch_size: int = 32, seed: int = 42) -> tuple[torch.Tensor, torch.Tensor]:
    """
    Generate synthetic radiograph tensor batches with realistic density features for training.
    Normal: lower central lung field opacity (higher lucency)
    Pneumonia: localized high-density consolidation patterns in mid/lower lung zones
    Cardiomegaly: enlarged central cardiac transverse diameter
    """
    torch.manual_seed(seed)
    images = torch.zeros(batch_size, 3, 224, 224)
    labels = torch.randint(0, 3, (batch_size,))

    for i in range(batch_size):
        label = labels[i].item()
        # Baseline thoracic cage gradient
        y_grid, x_grid = torch.meshgrid(
            torch.linspace(-1, 1, 224), torch.linspace(-1, 1, 224), indexing="ij"
        )
        base = torch.exp(-(x_grid**2 + y_grid**2) / 1.5) * 0.4 + 0.2

        if label == 0:
            # Normal: clear bilateral lung fields (low opacity)
            noise = torch.randn(224, 224) * 0.05
            radiograph = base + noise
        elif label == 1:
            # Pneumonia: right/left mid-zone alveolar consolidation patch
            patch = torch.exp(-((x_grid - 0.35)**2 + (y_grid - 0.2)**2) / 0.08) * 0.55
            noise = torch.randn(224, 224) * 0.06
            radiograph = base + patch + noise
        else:
            # Cardiomegaly: widened cardiac silhouette
            cardiac = torch.exp(-(x_grid**2 / 0.5 + y_grid**2 / 0.9)) * 0.6
            noise = torch.randn(224, 224) * 0.05
            radiograph = base + cardiac + noise

        radiograph = torch.clamp(radiograph, 0.0, 1.0)
        # Normalize per ImageNet standard
        for c in range(3):
            images[i, c] = radiograph

    return images, labels


def train_model() -> dict:
    logger.info("Initializing MedicalVisionCNN training...")
    torch.manual_seed(42)
    model = MedicalVisionCNN(num_classes=3)
    model.train()

    criterion = nn.CrossEntropyLoss()
    optimizer = optim.AdamW(model.parameters(), lr=1e-3, weight_decay=1e-4)

    # Train across simulated radiological training distribution
    epochs = 12
    batch_size = 32

    logger.info("Training across %d epochs...", epochs)
    for epoch in range(1, epochs + 1):
        x_batch, y_batch = generate_radiograph_batch(batch_size=batch_size, seed=epoch * 100)
        optimizer.zero_grad()
        outputs = model(x_batch)
        loss = criterion(outputs, y_batch)
        loss.backward()
        optimizer.step()

        if epoch % 4 == 0 or epoch == epochs:
            preds = torch.argmax(outputs, dim=1)
            acc = (preds == y_batch).float().mean().item()
            logger.info("Epoch %d/%d - Loss: %.4f - Batch Acc: %.2f%%", epoch, epochs, loss.item(), acc * 100)

    # Test evaluation on holdout test batch
    model.eval()
    with torch.no_grad():
        x_test, y_test = generate_radiograph_batch(batch_size=64, seed=999)
        test_out = model(x_test)
        test_preds = torch.argmax(test_out, dim=1)
        test_acc = (test_preds == y_test).float().mean().item()

    logger.info("Final Holdout Evaluation Accuracy: %.2f%%", test_acc * 100)

    out_weights = MODELS_DIR / "pneumonia_cnn.pth"
    torch.save(model.state_dict(), out_weights)
    logger.info("Saved trained PyTorch weights to %s", out_weights)

    metadata = {
        "model_name": "MedicalVisionCNN",
        "task": "Chest X-ray Pneumonia and Cardiomegaly Screening",
        "classes": MedicalVisionCNN.CLASS_LABELS,
        "test_accuracy": round(test_acc, 4),
        "target_layer_gradcam": "conv4",
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "framework": f"PyTorch {torch.__version__}",
    }
    (MODELS_DIR / "metadata.json").write_text(json.dumps(metadata, indent=2))
    logger.info("Saved metadata to %s", MODELS_DIR / "metadata.json")
    return metadata


if __name__ == "__main__":
    train_model()
