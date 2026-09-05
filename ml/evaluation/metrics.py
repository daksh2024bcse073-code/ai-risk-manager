"""Formal evaluation metrics for fraud detection models.

This module computes all metrics required for Phase 7 using a consistent
interface across the rule engine, Logistic Regression, and XGBoost.

Metrics include:

- Precision
- Recall
- F1-score
- ROC-AUC
- PR-AUC
- False Positive Rate
- Confusion matrix counts

The functions operate on predicted probabilities/scores and binary labels.
Thresholding is deliberately separate from score-quality metrics such as
ROC-AUC and PR-AUC.
"""

from __future__ import annotations

import numpy as np
from sklearn.metrics import (
    average_precision_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)


def compute_metrics(
    y_true,
    scores,
    threshold: float,
) -> dict:
    """Compute formal binary classification metrics.

    Parameters
    ----------
    y_true:
        Actual binary fraud labels.
    scores:
        Continuous model scores or probabilities. Higher means more risky.
    threshold:
        Decision threshold used to convert scores into fraud predictions.

    Returns
    -------
    dict
        Complete metric dictionary suitable for JSON serialization.
    """

    y_true = np.asarray(y_true).astype(int)
    scores = np.asarray(scores, dtype=float)

    predictions = (scores >= threshold).astype(int)

    tn, fp, fn, tp = confusion_matrix(
        y_true,
        predictions,
        labels=[0, 1],
    ).ravel()

    precision = precision_score(
        y_true,
        predictions,
        zero_division=0,
    )

    recall = recall_score(
        y_true,
        predictions,
        zero_division=0,
    )

    f1 = f1_score(
        y_true,
        predictions,
        zero_division=0,
    )

    roc_auc = roc_auc_score(y_true, scores)

    pr_auc = average_precision_score(y_true, scores)

    false_positive_rate = (
        fp / (fp + tn)
        if (fp + tn) > 0
        else 0.0
    )

    accuracy = (tp + tn) / len(y_true)

    return {
        "threshold": float(threshold),

        "precision": round(float(precision), 6),
        "recall": round(float(recall), 6),
        "f1": round(float(f1), 6),

        "roc_auc": round(float(roc_auc), 6),
        "pr_auc": round(float(pr_auc), 6),

        "accuracy": round(float(accuracy), 6),
        "false_positive_rate": round(float(false_positive_rate), 6),

        "true_positives": int(tp),
        "false_positives": int(fp),
        "false_negatives": int(fn),
        "true_negatives": int(tn),
    }