"""
Grad-CAM (Gradient-weighted Class Activation Mapping) for Medical Imaging.

Extracts spatial heatmaps indicating salient anatomical regions driving model predictions,
and generates visual overlays encoded as Base64 images.
"""

from __future__ import annotations

import base64
import io
from typing import Any

import numpy as np
import torch
import torch.nn.functional as fnn
from PIL import Image

from app.services.prediction.imaging.model import MedicalVisionCNN


class GradCAM:
    """Computes Grad-CAM explanations on MedicalVisionCNN."""

    def __init__(self, model: MedicalVisionCNN):
        self.model = model
        self.model.eval()
        self.gradients: torch.Tensor | None = None
        self.activations: torch.Tensor | None = None

    def _save_gradient(self, grad: torch.Tensor) -> None:
        self.gradients = grad

    def _forward_hook(self, module: torch.nn.Module, input: Any, output: torch.Tensor) -> None:
        self.activations = output
        if output.requires_grad:
            output.register_hook(self._save_gradient)

    def _get_anatomical_region(self, x: float, y: float) -> str:
        """Map normalized image coordinates (0.0 to 1.0) to radiologic lung zones."""
        # Radiology standard: Image left is Patient's Right
        if x < 0.42:
            lateral = "Right Hemithorax"
        elif x > 0.58:
            lateral = "Left Hemithorax"
        else:
            lateral = "Central / Mediastinal / Cardiac"

        if y < 0.35:
            vertical = "Upper Zone / Apical Field"
        elif y > 0.65:
            vertical = "Lower Basilar Field / Costophrenic Sulcus"
        else:
            vertical = "Mid Lung Zone / Perihilar Field"

        return f"{lateral} — {vertical}"

    def generate(
        self,
        input_tensor: torch.Tensor,
        original_pil_image: Image.Image,
        target_class: int | None = None,
    ) -> dict[str, Any]:
        """
        Compute Grad-CAM heatmap and visualization overlay.

        Args:
            input_tensor: Tensor of shape [1, 3, 224, 224]
            original_pil_image: Original PIL image before tensor conversion
            target_class: Target class index to explain (None = predicted top class)

        Returns:
            Structured Grad-CAM explanation dictionary with heatmap metrics and base64 overlay.
        """
        # Hook target layer (conv4)
        target_layer = self.model.conv4
        hook = target_layer.register_forward_hook(self._forward_hook)

        try:
            # Enable gradients for backward pass
            input_tensor = input_tensor.clone().requires_grad_(True)
            self.model.zero_grad()

            logits = self.model(input_tensor)
            probs = fnn.softmax(logits, dim=1).squeeze(0)

            if target_class is None:
                target_class = int(torch.argmax(probs).item())

            confidence = float(probs[target_class].item())
            class_label = (
                self.model.CLASS_LABELS[target_class]
                if target_class < len(self.model.CLASS_LABELS)
                else f"Class {target_class}"
            )

            # Backward pass on target class score
            score = logits[0, target_class]
            score.backward()

            if self.activations is None or self.gradients is None:
                raise RuntimeError("Failed to capture activations or gradients during Grad-CAM pass.")

            # Global average pooling of gradients over spatial dimensions (H, W)
            weights = torch.mean(self.gradients, dim=(2, 3), keepdim=True)  # [1, 128, 1, 1]
            cam = torch.sum(weights * self.activations, dim=1, keepdim=True)  # [1, 1, 14, 14]
            cam = fnn.relu(cam)  # Only positive influence

            # Upsample to full image size (224, 224)
            cam = fnn.interpolate(cam, size=(224, 224), mode="bilinear", align_corners=False)
            cam = cam.squeeze().detach().cpu().numpy()

            # Normalize to [0.0, 1.0]
            max_val = float(np.max(cam))
            min_val = float(np.min(cam))
            if max_val > min_val:
                cam_norm = (cam - min_val) / (max_val - min_val)
            else:
                cam_norm = np.zeros_like(cam)

            # Analyze spatial focus coordinates
            peak_idx = np.unravel_index(np.argmax(cam_norm), cam_norm.shape)
            peak_y = float(peak_idx[0]) / float(cam_norm.shape[0])
            peak_x = float(peak_idx[1]) / float(cam_norm.shape[1])
            coverage_pct = float(np.mean(cam_norm > 0.45) * 100.0)
            anatomical_region = self._get_anatomical_region(peak_x, peak_y)

            # Generate color overlay
            overlay_base64 = self._create_overlay_image(
                cam_norm=cam_norm,
                original_pil=original_pil_image,
            )

            summary = (
                f"Grad-CAM identified primary visual activation in the {anatomical_region} "
                f"(peak coordinates: X={peak_x:.2f}, Y={peak_y:.2f}). "
                f"Salient high-intensity region spans {coverage_pct:.1f}% of image area, "
                f"supporting prediction of '{class_label}'."
            )

            return {
                "method": "Grad-CAM (Gradient-weighted Class Activation Mapping)",
                "target_layer": "conv4",
                "predicted_class_index": target_class,
                "predicted_label": class_label,
                "class_probability": round(confidence, 4),
                "anatomical_localization": anatomical_region,
                "peak_activation_coords": {
                    "x": round(peak_x, 3),
                    "y": round(peak_y, 3),
                },
                "activation_coverage_pct": round(coverage_pct, 2),
                "summary": summary,
                "visualization_data_uri": overlay_base64,
            }
        finally:
            hook.remove()

    def _create_overlay_image(self, cam_norm: np.ndarray, original_pil: Image.Image) -> str:
        """Blend pseudo-color heatmap with original image and return Base64 data URI."""
        orig_resized = original_pil.convert("RGB").resize((224, 224))
        orig_np = np.array(orig_resized, dtype=np.float32)

        # Generate smooth pseudo-color colormap (Jet / Turbo approximation)
        h = cam_norm
        r = np.clip(1.5 - np.abs(4.0 * h - 3.0), 0.0, 1.0)
        g = np.clip(1.5 - np.abs(4.0 * h - 2.0), 0.0, 1.0)
        b = np.clip(1.5 - np.abs(4.0 * h - 1.0), 0.0, 1.0)
        heatmap_rgb = np.stack([r, g, b], axis=-1) * 255.0

        # Alpha blend: 0.45 heatmap + 0.55 original image
        blended = np.clip(0.45 * heatmap_rgb + 0.55 * orig_np, 0.0, 255.0).astype(np.uint8)
        blended_pil = Image.fromarray(blended)

        buffer = io.BytesIO()
        blended_pil.save(buffer, format="PNG")
        encoded = base64.b64encode(buffer.getvalue()).decode("utf-8")
        return f"data:image/png;base64,{encoded}"
