#!/usr/bin/env python3
"""Run the Phase 5 rule-based risk engine over the engineered features.

Usage:
    python scripts/run_rule_engine.py

Reads:
    data/processed/features.csv
    (build it first: python scripts/generate_dataset.py && python scripts/build_features.py)

Writes:
    data/processed/rule_engine_scores.csv
    data/processed/rule_engine_summary.json

IMPORTANT: the summary this script prints is a quick, illustrative sanity
check computed over the FULL dataset — it is NOT the formal, held-out
train/validation/test evaluation the product spec requires (that's
Phase 7, and it will also cover the ML models for a fair three-way
comparison: Rule Engine vs. Logistic Regression vs. the final model).
Treat these numbers as "does the baseline look directionally sane",
not as a reported metric.
"""

import argparse
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

import pandas as pd  # noqa: E402

from ml.rule_engine.config import RuleEngineConfig  # noqa: E402
from ml.rule_engine.engine import RuleBasedRiskEngine  # noqa: E402


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--features-path", type=Path, default=REPO_ROOT / "data" / "processed" / "features.csv"
    )
    parser.add_argument("--out-dir", type=Path, default=REPO_ROOT / "data" / "processed")
    parser.add_argument(
        "--threshold",
        type=float,
        default=60.0,
        help="Score threshold (0-100) used only for the quick precision/recall sanity check.",
    )
    return parser.parse_args()


def quick_sanity_metrics(merged: pd.DataFrame, threshold: float) -> dict:
    predicted_positive = merged["risk_score"] >= threshold
    actual_positive = merged["is_fraud"] == 1

    tp = int((predicted_positive & actual_positive).sum())
    fp = int((predicted_positive & ~actual_positive).sum())
    fn = int((~predicted_positive & actual_positive).sum())
    tn = int((~predicted_positive & ~actual_positive).sum())

    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0.0
    fpr = fp / (fp + tn) if (fp + tn) > 0 else 0.0

    return {
        "threshold": threshold,
        "true_positives": tp,
        "false_positives": fp,
        "false_negatives": fn,
        "true_negatives": tn,
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
        "false_positive_rate": round(fpr, 4),
    }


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

    print(f"Scoring {len(features)} transactions with the rule-based risk engine...")
    engine = RuleBasedRiskEngine(RuleEngineConfig())
    scored = engine.assess_batch(features)

    merged = scored.merge(features[["transaction_ref", "is_fraud"]], on="transaction_ref")

    args.out_dir.mkdir(parents=True, exist_ok=True)
    scored.to_csv(args.out_dir / "rule_engine_scores.csv", index=False)

    summary = {
        "num_transactions": len(scored),
        "risk_level_breakdown": merged["risk_level"].value_counts().to_dict(),
        "mean_score_by_is_fraud": merged.groupby("is_fraud")["risk_score"].mean().to_dict(),
        "fraud_rate_by_risk_level": merged.groupby("risk_level")["is_fraud"].mean().to_dict(),
        "quick_sanity_check_NOT_formal_evaluation": quick_sanity_metrics(merged, args.threshold),
    }
    with open(args.out_dir / "rule_engine_summary.json", "w") as f:
        json.dump(summary, f, indent=2, default=str)

    print(f"Wrote {args.out_dir}/rule_engine_scores.csv")
    print(json.dumps(summary, indent=2, default=str))


if __name__ == "__main__":
    main()
