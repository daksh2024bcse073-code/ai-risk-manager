"""Main training orchestration.

`train_all()` does exactly what Phase 6 requires and nothing more:
- time-aware split
- fit Logistic Regression and XGBoost on the TRAINING split only
- fit sigmoid calibration to held-out validation scores for each model
- report a quick sanity signal (validation ROC-AUC) — validation data is
  fair game during development, only the test set is off-limits
- persist both models with versioned filenames + metadata

It deliberately does NOT compute precision/recall/F1/confusion matrices
or touch the test set at all — that full evaluation, including the rule
engine for a fair three-way comparison, is Phase 7.
"""

from __future__ import annotations

from pathlib import Path

from sklearn.metrics import roc_auc_score

from ml.training.config import TrainingConfig
from ml.training.models import (
    build_logistic_regression_pipeline,
    build_xgboost_pipeline,
    compute_scale_pos_weight,
)
from ml.inference.calibration import fit_calibration
from ml.training.persistence import save_model
from ml.training.splitting import time_aware_split


def _xy(df, config: TrainingConfig):
    feature_cols = list(config.numeric_features) + list(config.categorical_features)
    X = df[feature_cols]
    y = df[config.target_column]
    return X, y


def train_all(features_df, repo_root: Path, config: TrainingConfig | None = None) -> dict:
    config = config or TrainingConfig()

    split = time_aware_split(features_df, config)
    split_summary = split.summary()

    X_train, y_train = _xy(split.train, config)
    X_val, y_val = _xy(split.val, config)

    results = {"split_summary": split_summary, "models": {}}

    # --- Logistic Regression ("Baseline 2") ---
    lr_pipeline = build_logistic_regression_pipeline(config)
    lr_pipeline.fit(X_train, y_train)
    lr_val_auc = roc_auc_score(y_val, lr_pipeline.predict_proba(X_val)[:, 1])

    lr_metadata = save_model(
        lr_pipeline,
        "logistic_regression",
        config,
        metadata={
            "feature_columns": list(X_train.columns),
            "train_rows": len(X_train),
            "val_rows": len(X_val),
            "calibration": fit_calibration(lr_pipeline.predict_proba(X_val)[:, 1], y_val),
            "quick_val_roc_auc_NOT_formal_evaluation": round(float(lr_val_auc), 4),
        },
        repo_root=repo_root,
    )
    results["models"]["logistic_regression"] = lr_metadata

    # --- XGBoost (final model) ---
    scale_pos_weight = compute_scale_pos_weight(y_train)
    xgb_pipeline = build_xgboost_pipeline(config, scale_pos_weight=scale_pos_weight)
    xgb_pipeline.fit(X_train, y_train)
    xgb_val_auc = roc_auc_score(y_val, xgb_pipeline.predict_proba(X_val)[:, 1])

    xgb_metadata = save_model(
        xgb_pipeline,
        "xgboost",
        config,
        metadata={
            "feature_columns": list(X_train.columns),
            "train_rows": len(X_train),
            "val_rows": len(X_val),
            "scale_pos_weight": round(scale_pos_weight, 2),
            "calibration": fit_calibration(xgb_pipeline.predict_proba(X_val)[:, 1], y_val),
            "quick_val_roc_auc_NOT_formal_evaluation": round(float(xgb_val_auc), 4),
        },
        repo_root=repo_root,
    )
    results["models"]["xgboost"] = xgb_metadata

    return results
