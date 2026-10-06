"""
Explainability engine for tabular clinical disease prediction models.

Provides SHAP-style additive feature attribution, feature importance rankings,
and clinician-friendly natural language explanations.
"""

from __future__ import annotations

import math
from typing import Any


def sigmoid(z: float) -> float:
    """Compute numerically stable logistic sigmoid."""
    if z >= 0:
        return 1.0 / (1.0 + math.exp(-z))
    else:
        exp_z = math.exp(z)
        return exp_z / (1.0 + exp_z)


def compute_shap_explanations(
    features: dict[str, float],
    weights: dict[str, float],
    baselines: dict[str, float],
    scales: dict[str, float],
    base_score: float,
    feature_labels: dict[str, str],
    disease_name: str,
) -> dict[str, Any]:
    """
    Compute SHAP-style additive feature attributions for linear/logistic clinical scoring.

    Satisfies Shapley efficiency axiom:
        sum(phi_i) = model_logit - base_score

    Args:
        features: Normalized input feature dictionary
        weights: Model feature coefficients
        baselines: Population mean/reference values
        scales: Feature standard deviations / scaling factors
        base_score: Model intercept / expected baseline score
        feature_labels: Human-readable display names for features
        disease_name: Name of disease target (e.g. "Diabetes", "Heart Disease")

    Returns:
        Structured explanation dictionary containing attributions, rankings, and narrative.
    """
    attributions: dict[str, float] = {}
    normalized_contributions: dict[str, float] = {}
    risk_increasing_factors: list[dict[str, Any]] = []
    protective_factors: list[dict[str, Any]] = []

    total_abs_phi = 0.0

    for feat_name, weight in weights.items():
        val = features.get(feat_name, baselines.get(feat_name, 0.0))
        mean_val = baselines.get(feat_name, 0.0)
        scale_val = scales.get(feat_name, 1.0) or 1.0

        # Exact linear SHAP value: phi_i = w_i * (x_i - mu_i) / sigma_i
        phi_i = weight * ((val - mean_val) / scale_val)
        attributions[feat_name] = round(phi_i, 4)
        total_abs_phi += abs(phi_i)

    # Relative importance percentage
    for feat_name, phi_i in attributions.items():
        pct = (abs(phi_i) / total_abs_phi * 100.0) if total_abs_phi > 0 else 0.0
        normalized_contributions[feat_name] = round(pct, 2)

        entry = {
            "feature": feat_name,
            "display_name": feature_labels.get(feat_name, feat_name),
            "value": features.get(feat_name),
            "baseline": baselines.get(feat_name),
            "attribution": phi_i,
            "importance_pct": normalized_contributions[feat_name],
        }
        if phi_i > 0.01:
            risk_increasing_factors.append(entry)
        elif phi_i < -0.01:
            protective_factors.append(entry)

    # Sort by absolute attribution magnitude
    risk_increasing_factors.sort(key=lambda x: x["attribution"], reverse=True)
    protective_factors.sort(key=lambda x: abs(x["attribution"]), reverse=True)

    sorted_importance = dict(
        sorted(normalized_contributions.items(), key=lambda kv: kv[1], reverse=True)
    )

    # Build human-readable clinical summary
    summary_parts: list[str] = []
    if risk_increasing_factors:
        top_risks = risk_increasing_factors[:3]
        risk_strs = [
            f"{f['display_name']} ({f['value']}) [+{f['importance_pct']}% impact]"
            for f in top_risks
        ]
        summary_parts.append(
            f"Primary factors driving elevated {disease_name} risk: " + ", ".join(risk_strs) + "."
        )
    if protective_factors:
        top_prot = protective_factors[:2]
        prot_strs = [
            f"{f['display_name']} ({f['value']}) [-{f['importance_pct']}% impact]"
            for f in top_prot
        ]
        summary_parts.append(
            "Protective / favorable factors: " + ", ".join(prot_strs) + "."
        )
    if not summary_parts:
        summary_parts.append(f"All clinical indicators are within expected reference ranges for {disease_name}.")

    narrative = " ".join(summary_parts)

    return {
        "method": "SHAP (Additive Feature Attribution)",
        "base_value": round(base_score, 4),
        "total_impact": round(sum(attributions.values()), 4),
        "feature_attributions": attributions,
        "feature_importance": sorted_importance,
        "risk_increasing_factors": [
            {
                "feature": f["feature"],
                "name": f["display_name"],
                "value": f["value"],
                "impact": f["attribution"],
                "relative_importance_pct": f["importance_pct"],
            }
            for f in risk_increasing_factors
        ],
        "protective_factors": [
            {
                "feature": f["feature"],
                "name": f["display_name"],
                "value": f["value"],
                "impact": f["attribution"],
                "relative_importance_pct": f["importance_pct"],
            }
            for f in protective_factors
        ],
        "summary": narrative,
    }
