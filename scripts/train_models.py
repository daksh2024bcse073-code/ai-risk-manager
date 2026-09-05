#!/usr/bin/env python3
"""Train the Logistic Regression and XGBoost models (Phase 6).

Usage:
    python scripts/train_models.py

Reads:
    data/processed/features.csv
    (build it first: python scripts/generate_dataset.py && python scripts/build_features.py)

Writes (git-ignored, versioned — re-running never overwrites a previous model):
    ml/models/logistic_regression_v{N}.joblib + .json
    ml/models/xgboost_v{N}.joblib + .json

Does NOT touch the held-out test set and does NOT compute formal
evaluation metrics — see Phase 7 (scripts/evaluate_models.py) for that.
The validation ROC-AUC printed here is a quick sanity check only.
"""

import argparse
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

import pandas as pd  # noqa: E402

from ml.training.config import TrainingConfig  # noqa: E402
from ml.training.train import train_all  # noqa: E402


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--features-path", type=Path, default=REPO_ROOT / "data" / "processed" / "features.csv"
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    if not args.features_path.exists():
        print(
            f"Features file not found at {args.features_path}. "
            "Run `python scripts/build_features.py` first."
        )
        sys.exit(1)

    print(f"Loading features from {args.features_path}...")
    features = pd.read_csv(args.features_path)

    config = TrainingConfig()
    print("Splitting chronologically into train/validation/test and training models...")
    results = train_all(features, repo_root=REPO_ROOT, config=config)

    print("\nSplit summary:")
    print(json.dumps(results["split_summary"], indent=2, default=str))

    print("\nTrained models:")
    for name, metadata in results["models"].items():
        print(f"\n{name} (v{metadata['version']}):")
        print(f"  quick val ROC-AUC (sanity check only): "
              f"{metadata['quick_val_roc_auc_NOT_formal_evaluation']}")
        print(f"  saved to: ml/models/{name}_v{metadata['version']}.joblib")

    print(
        "\nNOTE: the test set was NOT touched during training or the quick "
        "sanity check above. Formal evaluation (precision/recall/F1/ROC-AUC/"
        "PR-AUC/confusion matrix), threshold selection, and the full "
        "rule-engine vs. logistic-regression vs. xgboost comparison happen "
        "in Phase 7 (scripts/evaluate_models.py)."
    )


if __name__ == "__main__":
    main()
