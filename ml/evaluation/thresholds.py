"""Decision-threshold selection using validation data only.

A fraud model outputs a continuous risk probability, but production needs
a binary action:

    score >= threshold -> flag transaction
    score < threshold  -> do not flag

The threshold must be selected on the validation set, never on the final
held-out test set. Otherwise test performance would influence the model
configuration and the test set would no longer be an unbiased evaluation.
"""

from __future__ import annotations

import numpy as np
from sklearn.metrics import f1_score


def select_best_f1_threshold(
    y_true,
    scores,
    min_threshold: float = 0.05,
    max_threshold: float = 0.95,
    step: float = 0.01,
) -> dict:
    """Find the threshold with the highest F1 score.

    The search is performed on VALIDATION data only.

    Returns
    -------
    dict
        Selected threshold and corresponding validation metrics.
    """

    y_true = np.asarray(y_true).astype(int)
    scores = np.asarray(scores, dtype=float)

    thresholds = np.arange(
        min_threshold,
        max_threshold + step,
        step,
    )

    best_threshold = None
    best_f1 = -1.0

    for threshold in thresholds:

        predictions = (scores >= threshold).astype(int)

        f1 = f1_score(
            y_true,
            predictions,
            zero_division=0,
        )

        if f1 > best_f1:
            best_f1 = f1
            best_threshold = float(threshold)

    return {
        "threshold": round(best_threshold, 4),
        "validation_f1": round(float(best_f1), 6),
        "selection_metric": "f1",
        "selection_dataset": "validation",
    }


def normalize_rule_scores(scores):
    """Convert rule-engine scores from 0-100 into 0-1.

    This allows the rule engine to use the same threshold-selection
    interface as probabilistic ML models.

    Important: this is a monotonic transformation, so ROC-AUC and PR-AUC
    ranking are unchanged.
    """

    scores = np.asarray(scores, dtype=float)

    return np.clip(scores / 100.0, 0.0, 1.0)