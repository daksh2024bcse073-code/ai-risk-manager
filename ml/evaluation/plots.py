"""Visualization utilities for formal model evaluation."""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from sklearn.metrics import (
    ConfusionMatrixDisplay,
    PrecisionRecallDisplay,
    RocCurveDisplay,
    confusion_matrix,
)


def save_confusion_matrix(
    y_true,
    scores,
    threshold: float,
    model_name: str,
    output_path: Path,
) -> None:
    """Save a confusion matrix image."""

    predictions = (np.asarray(scores) >= threshold).astype(int)

    cm = confusion_matrix(
        y_true,
        predictions,
        labels=[0, 1],
    )

    display = ConfusionMatrixDisplay(
        confusion_matrix=cm,
        display_labels=["Legitimate", "Fraud"],
    )

    fig, ax = plt.subplots(figsize=(6, 5))

    display.plot(
        ax=ax,
        values_format="d",
    )

    ax.set_title(f"{model_name} — Confusion Matrix")

    fig.tight_layout()
    fig.savefig(
        output_path,
        dpi=150,
        bbox_inches="tight",
    )

    plt.close(fig)


def save_roc_curve(
    model_scores: dict,
    y_true,
    output_path: Path,
) -> None:
    """Save ROC curves comparing multiple models.

    model_scores format:
        {
            "Rule Engine": scores,
            "Logistic Regression": scores,
            "XGBoost": scores,
        }
    """

    fig, ax = plt.subplots(figsize=(8, 6))

    for model_name, scores in model_scores.items():
        RocCurveDisplay.from_predictions(
            y_true,
            scores,
            name=model_name,
            ax=ax,
        )

    ax.set_title("ROC Curve — Model Comparison")

    fig.tight_layout()
    fig.savefig(
        output_path,
        dpi=150,
        bbox_inches="tight",
    )

    plt.close(fig)


def save_precision_recall_curve(
    model_scores: dict,
    y_true,
    output_path: Path,
) -> None:
    """Save Precision-Recall curves comparing multiple models."""

    fig, ax = plt.subplots(figsize=(8, 6))

    for model_name, scores in model_scores.items():
        PrecisionRecallDisplay.from_predictions(
            y_true,
            scores,
            name=model_name,
            ax=ax,
        )

    ax.set_title("Precision-Recall Curve — Model Comparison")

    fig.tight_layout()
    fig.savefig(
        output_path,
        dpi=150,
        bbox_inches="tight",
    )

    plt.close(fig)