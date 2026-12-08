"""
Medical Image Prediction Service.

Coordinates image preprocessing, PyTorch CNN inference, and Grad-CAM explainability.
"""

from __future__ import annotations

import io
import logging
from pathlib import Path

import torch
from PIL import Image
from torchvision import transforms

from app.schemas.ai.prediction import PredictionResponse
from app.services.prediction.imaging.gradcam import GradCAM
from app.services.prediction.imaging.model import MedicalVisionCNN

logger = logging.getLogger(__name__)

RSNA_MODEL_PATH = Path(__file__).resolve().parents[4] / "models" / "imaging" / "rsna_pneumonia_cnn.pth"
FALLBACK_MODEL_PATH = Path(__file__).resolve().parents[4] / "models" / "imaging" / "pneumonia_cnn.pth"


class ImagePredictionService:
    """Service for RSNA chest radiograph pneumonia diagnosis with Grad-CAM explainability."""

    ALLOWED_EXTENSIONS: set[str] = {".jpg", ".jpeg", ".png", ".bmp", ".webp", ".tif", ".tiff"}
    MAX_FILE_SIZE_BYTES: int = 15 * 1024 * 1024  # 15 MB

    def __init__(self) -> None:
        self.model = MedicalVisionCNN(num_classes=2)
        self.is_trained = False
        weights_path = RSNA_MODEL_PATH if RSNA_MODEL_PATH.exists() else FALLBACK_MODEL_PATH

        if weights_path.exists():
            try:
                state_dict = torch.load(weights_path, map_location="cpu", weights_only=True)
                self.model.load_state_dict(state_dict)
                self.model.eval()
                self.is_trained = True
                logger.info("Loaded trained PyTorch RSNA imaging weights from %s", weights_path)
            except Exception as exc:
                logger.warning("Could not load imaging weights from %s: %s", weights_path, exc)
                self.is_trained = False
        else:
            logger.warning("RSNA pneumonia model weights not found at %s. Service will report untrained status.", weights_path)

        self.gradcam = GradCAM(self.model)

        # Standard radiograph input pipeline
        self.transform = transforms.Compose([
            transforms.Resize((224, 224)),
            transforms.ToTensor(),
            transforms.Normalize(
                mean=[0.485, 0.456, 0.406],
                std=[0.229, 0.224, 0.225],
            ),
        ])

    def predict_image(
        self,
        image_bytes: bytes,
        filename: str = "upload.png",
    ) -> PredictionResponse:
        """
        Run inference on uploaded medical image and generate Grad-CAM explainability.

        Args:
            image_bytes: Raw binary bytes of uploaded image
            filename: File name for format validation and logging

        Returns:
            Standardized PredictionResponse containing label, confidence, and Grad-CAM explanation.
        """
        if not self.is_trained:
            raise RuntimeError("RSNA pneumonia model has not been trained.")

        if not image_bytes:
            raise ValueError("Uploaded image file is empty.")

        if len(image_bytes) > self.MAX_FILE_SIZE_BYTES:
            raise ValueError(f"Image exceeds maximum allowable size of {self.MAX_FILE_SIZE_BYTES // (1024*1024)} MB.")

        try:
            image = Image.open(io.BytesIO(image_bytes))
            image.verify()  # Verify integrity
            # Reopen after verify() closes/invalidates the stream
            image = Image.open(io.BytesIO(image_bytes))
        except Exception as exc:
            raise ValueError(f"Invalid or corrupted image format: {exc}") from exc

        # Convert to 3-channel RGB
        rgb_image = image.convert("RGB")

        # Transform to normalized tensor
        tensor = self.transform(rgb_image).unsqueeze(0)  # Shape [1, 3, 224, 224]

        # Generate Grad-CAM explanation and prediction
        explanation = self.gradcam.generate(
            input_tensor=tensor,
            original_pil_image=rgb_image,
        )

        prediction_label = explanation["predicted_label"]
        confidence = float(explanation["class_probability"])

        return PredictionResponse(
            prediction=prediction_label,
            confidence=confidence,
            explanation=explanation,
        )


_image_service_instance: ImagePredictionService | None = None


def get_image_prediction_service() -> ImagePredictionService:
    """Retrieve singleton instance of ImagePredictionService."""
    global _image_service_instance
    if _image_service_instance is None:
        _image_service_instance = ImagePredictionService()
    return _image_service_instance
