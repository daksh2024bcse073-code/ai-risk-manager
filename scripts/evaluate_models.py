#!/usr/bin/env python3
"""Phase 7 — Formal Evaluation.

Fairly compares:
1. Rule-Based Risk Engine
2. Logistic Regression
3. XGBoost

Evaluation protocol:
- Recreate the same chronological train/validation/test split used in Phase 6.
- Use VALIDATION data only for threshold selection.
- Use the untouched TEST set exactly once for formal reporting.
- Generate metrics, confusion matrices, ROC curves, and PR curves.

Reads:
    data/processed/features.csv
    ml/models/logistic_regression_v*.joblib
    ml/models/xgboost_v*.joblib

Writes:
    data/evaluation/evaluation_results.json
    data/evaluation/model_comparison.csv
    data/evaluation/thresholds.json
    data/evaluation/*_confusion_matrix.png
    data/evaluation/roc_curve_comparison.png
    data/evaluation/precision_recall_comparison.png
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

import joblib
import pandas as pd

from ml.evaluation.metrics import compute_metrics
from ml.evaluation.plots import (
    save_confusion_matrix,
    save_precision_recall_curve,
    save_roc_curve,
)
from ml.evaluation.thresholds import (
    normalize_rule_scores,
    select_best_f1_threshold,
)
from ml.rule_engine.config import RuleEngineConfig
from ml.rule_engine.engine import RuleBasedRiskEngine
from ml.training.config import TrainingConfig
from ml.training.splitting import time_aware_split


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Phase 7 formal evaluation of fraud detection models."
    )

    parser.add_argument(
        "--features-path",
        type=Path,
        default=REPO_ROOT / "data" / "processed" / "features.csv",
    )

    parser.add_argument(
        "--models-dir",
        type=Path,
        default=REPO_ROOT / "ml" / "models",
    )

    parser.add_argument(
        "--out-dir",
        type=Path,
        default=REPO_ROOT / "data" / "evaluation",
    )

    return parser.parse_args()


def get_latest_model(models_dir: Path, model_name: str) -> Path:
    """Find the latest version of a saved model."""

    pattern = f"{model_name}_v*.joblib"
    model_files = list(models_dir.glob(pattern))

    if not model_files:
        raise FileNotFoundError(
            f"No saved model found for '{model_name}' in {models_dir}"
        )

    def version_number(path: Path) -> int:
        stem = path.stem
        version_text = stem.split("_v")[-1]
        return int(version_text)

    return max(model_files, key=version_number)


def get_xy(df: pd.DataFrame, config: TrainingConfig):
    """Extract model features and target."""

    feature_columns = (
        list(config.numeric_features)
        + list(config.categorical_features)
    )

    X = df[feature_columns]
    y = df[config.target_column]

    return X, y


def main() -> None:
    args = parse_args()

    print("=" * 60)
    print("PHASE 7 — FORMAL MODEL EVALUATION")
    print("=" * 60)

    # ---------------------------------------------------------
    # 1. Load features
    # ---------------------------------------------------------

    if not args.features_path.exists():
        print(f"ERROR: Features file not found: {args.features_path}")
        sys.exit(1)

    print("\n[1/8] Loading engineered features...")
    features = pd.read_csv(args.features_path)

    print(f"Loaded {len(features):,} rows")

    # ---------------------------------------------------------
    # 2. Recreate chronological split
    # ---------------------------------------------------------

    print("\n[2/8] Recreating chronological train/validation/test split...")

    config = TrainingConfig()
    split = time_aware_split(features, config)

    train_df = split.train
    val_df = split.val
    test_df = split.test

    print(f"Train rows:      {len(train_df):,}")
    print(f"Validation rows: {len(val_df):,}")
    print(f"Test rows:       {len(test_df):,}")

    # ---------------------------------------------------------
    # 3. Prepare validation and test data
    # ---------------------------------------------------------

    X_val, y_val = get_xy(val_df, config)
    X_test, y_test = get_xy(test_df, config)

    # ---------------------------------------------------------
    # 4. Load trained ML models
    # ---------------------------------------------------------

    print("\n[3/8] Loading trained models...")

    lr_path = get_latest_model(
        args.models_dir,
        "logistic_regression",
    )

    xgb_path = get_latest_model(
        args.models_dir,
        "xgboost",
    )

    logistic_model = joblib.load(lr_path)
    xgboost_model = joblib.load(xgb_path)

    print(f"Logistic Regression: {lr_path.name}")
    print(f"XGBoost:             {xgb_path.name}")

    # ---------------------------------------------------------
    # 5. Generate validation scores
    # ---------------------------------------------------------

    print("\n[4/8] Generating validation predictions...")

    # Rule engine
    rule_engine = RuleBasedRiskEngine(RuleEngineConfig())

    rule_val_results = rule_engine.assess_batch(val_df)
    rule_val_scores = normalize_rule_scores(
        rule_val_results["risk_score"]
    )

    # Logistic Regression
    lr_val_scores = logistic_model.predict_proba(X_val)[:, 1]

    # XGBoost
    xgb_val_scores = xgboost_model.predict_proba(X_val)[:, 1]

    # ---------------------------------------------------------
    # 6. Select thresholds on validation data ONLY
    # ---------------------------------------------------------

    print("\n[5/8] Selecting optimal thresholds using validation data...")

    threshold_results = {}

    threshold_results["rule_engine"] = select_best_f1_threshold(
        y_val,
        rule_val_scores,
    )

    threshold_results["logistic_regression"] = (
        select_best_f1_threshold(
            y_val,
            lr_val_scores,
        )
    )

    threshold_results["xgboost"] = select_best_f1_threshold(
        y_val,
        xgb_val_scores,
    )

    for name, result in threshold_results.items():
        print(
            f"{name}: "
            f"threshold={result['threshold']}, "
            f"validation F1={result['validation_f1']}"
        )

    # ---------------------------------------------------------
    # 7. Generate TEST predictions
    # ---------------------------------------------------------

    print("\n[6/8] Generating predictions on untouched test set...")

    rule_test_results = rule_engine.assess_batch(test_df)
    rule_test_scores = normalize_rule_scores(
        rule_test_results["risk_score"]
    )

    lr_test_scores = logistic_model.predict_proba(X_test)[:, 1]

    xgb_test_scores = xgboost_model.predict_proba(X_test)[:, 1]

    # ---------------------------------------------------------
    # 8. Formal test metrics
    # ---------------------------------------------------------

    print("\n[7/8] Computing formal test metrics...")

    evaluation_results = {}

    evaluation_results["rule_engine"] = compute_metrics(
        y_test,
        rule_test_scores,
        threshold_results["rule_engine"]["threshold"],
    )

    evaluation_results["logistic_regression"] = compute_metrics(
        y_test,
        lr_test_scores,
        threshold_results["logistic_regression"]["threshold"],
    )

    evaluation_results["xgboost"] = compute_metrics(
        y_test,
        xgb_test_scores,
        threshold_results["xgboost"]["threshold"],
    )

    print("\nFORMAL TEST RESULTS")
    print("-" * 60)

    for name, metrics in evaluation_results.items():
        print(f"\n{name.upper()}")
        print(f"Precision: {metrics['precision']}")
        print(f"Recall:    {metrics['recall']}")
        print(f"F1 Score:  {metrics['f1']}")
        print(f"ROC-AUC:   {metrics['roc_auc']}")
        print(f"PR-AUC:    {metrics['pr_auc']}")

    # ---------------------------------------------------------
    # Save results
    # ---------------------------------------------------------

    args.out_dir.mkdir(parents=True, exist_ok=True)

    print("\n[8/8] Saving evaluation results and plots...")

    # JSON results
    full_results = {
        "evaluation_protocol": {
            "split_strategy": "chronological time-aware split",
            "threshold_selection_dataset": "validation",
            "formal_evaluation_dataset": "held-out test",
            "models": [
                "rule_engine",
                "logistic_regression",
                "xgboost",
            ],
        },
        "threshold_selection": threshold_results,
        "test_metrics": evaluation_results,
    }

    with open(
        args.out_dir / "evaluation_results.json",
        "w",
    ) as file:
        json.dump(
            full_results,
            file,
            indent=2,
        )

    # Thresholds only
    with open(
        args.out_dir / "thresholds.json",
        "w",
    ) as file:
        json.dump(
            threshold_results,
            file,
            indent=2,
        )

    # Comparison CSV
    comparison_rows = []

    display_names = {
        "rule_engine": "Rule Engine",
        "logistic_regression": "Logistic Regression",
        "xgboost": "XGBoost",
    }

    for name, metrics in evaluation_results.items():
        row = {
            "model": display_names[name],
            **metrics,
        }

        comparison_rows.append(row)

    comparison_df = pd.DataFrame(comparison_rows)

    comparison_df.to_csv(
        args.out_dir / "model_comparison.csv",
        index=False,
    )

    # ---------------------------------------------------------
    # Generate plots
    # ---------------------------------------------------------

    save_confusion_matrix(
        y_test,
        rule_test_scores,
        threshold_results["rule_engine"]["threshold"],
        "Rule Engine",
        args.out_dir / "rule_engine_confusion_matrix.png",
    )

    save_confusion_matrix(
        y_test,
        lr_test_scores,
        threshold_results["logistic_regression"]["threshold"],
        "Logistic Regression",
        args.out_dir / "logistic_regression_confusion_matrix.png",
    )

    save_confusion_matrix(
        y_test,
        xgb_test_scores,
        threshold_results["xgboost"]["threshold"],
        "XGBoost",
        args.out_dir / "xgboost_confusion_matrix.png",
    )

    model_scores = {
        "Rule Engine": rule_test_scores,
        "Logistic Regression": lr_test_scores,
        "XGBoost": xgb_test_scores,
    }

    save_roc_curve(
        model_scores,
        y_test,
        args.out_dir / "roc_curve_comparison.png",
    )

    save_precision_recall_curve(
        model_scores,
        y_test,
        args.out_dir / "precision_recall_comparison.png",
    )

    print("\n" + "=" * 60)
    print("FORMAL EVALUATION COMPLETE")
    print("=" * 60)

    print(f"\nResults saved to: {args.out_dir}")

    print("\nFiles created:")
    print("  evaluation_results.json")
    print("  thresholds.json")
    print("  model_comparison.csv")
    print("  rule_engine_confusion_matrix.png")
    print("  logistic_regression_confusion_matrix.png")
    print("  xgboost_confusion_matrix.png")
    print("  roc_curve_comparison.png")
    print("  precision_recall_comparison.png")


if __name__ == "__main__":
    main()