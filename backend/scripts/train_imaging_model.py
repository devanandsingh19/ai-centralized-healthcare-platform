"""
Train and Export PyTorch MedicalVisionCNN Model for RSNA Chest X-ray Pneumonia Screening.

Delegates to authentic RSNA training pipeline using:
- dataset/raw/imaging/RSNA/pneumonia-challenge-dataset-mappings_2018.json
- dataset/raw/imaging/RSNA/pneumonia-challenge-dataset-adjudicated-kaggle_2018.zip

Saves trained weights to:
- backend/models/imaging/rsna_pneumonia_cnn.pth
- backend/models/imaging/pneumonia_cnn.pth
- backend/models/imaging/metadata.json
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path

# Add backend directory to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts.train_rsna_pneumonia import train_rsna_model

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("train_imaging_model")


if __name__ == "__main__":
    logger.info("Executing RSNA Pneumonia Model Training Pipeline...")
    train_rsna_model()
