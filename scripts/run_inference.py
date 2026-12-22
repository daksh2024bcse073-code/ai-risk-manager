#!/usr/bin/env python3
"""Run the production inference pipeline on engineered transactions.

Usage:
    python scripts/run_inference.py

Reads:
    data/processed/features.csv

Writes:
    data/processed/inference_results.csv

Pipeline:
    Features -> Model Scoring -> Decision Engine -> Final Actions
"""

import argparse
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

import pandas as pd

from ml.inference.config import InferenceConfig
from ml.inference.service import InferenceService


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run production fraud inference pipeline."
    )

    parser.add_argument(
        "--features-path",
        type=Path,
        default=REPO_ROOT / "data" / "processed" / "features.csv",
        help="Path to engineered features CSV.",
    )

    parser.add_argument(
        "--output-path",
        type=Path,
        default=REPO_ROOT / "data" / "processed" / "inference_results.csv",
        help="Path where inference results will be saved.",
    )

    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Optional number of transactions to process.",
    )

    return parser.parse_args()


def main() -> None:
    args = parse_args()

    print("=" * 60)
    print("PHASE 8 — PRODUCTION INFERENCE PIPELINE")
    print("=" * 60)

    # ---------------------------------------------------------
    # 1. Validate input
    # ---------------------------------------------------------
    if not args.features_path.exists():
        print(f"\nERROR: Features file not found:")
        print(args.features_path)
        sys.exit(1)

    # ---------------------------------------------------------
    # 2. Load features
    # ---------------------------------------------------------
    print("\n[1/5] Loading engineered features...")

    features = pd.read_csv(args.features_path)

    if "status" in features:
        features = features[features.status == "success"]
    if args.limit is not None:
        features = features.head(args.limit)

    print(f"Loaded {len(features):,} transactions")

    # ---------------------------------------------------------
    # 3. Initialize inference components
    # ---------------------------------------------------------
    print("\n[2/5] Loading production model...")

    config = InferenceConfig()

    service = InferenceService(config)
    print(f"Primary model: {config.primary_model}")
    print("Scoring successful transactions and applying policy...")
    results = service.score_batch(features)

    # 6. Save results
    # ---------------------------------------------------------
    print("\n[5/5] Saving inference results...")

    args.output_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    results.to_csv(
        args.output_path,
        index=False,
    )

    # ---------------------------------------------------------
    # Summary
    # ---------------------------------------------------------
    print("\n" + "=" * 60)
    print("INFERENCE COMPLETE")
    print("=" * 60)

    print(f"\nTransactions processed: {len(results):,}")
    print(f"Model used:             {config.primary_model}")
    print(f"Results saved to:       {args.output_path}")

    print("\nDecision breakdown:")
    print(results["action"].value_counts().to_string())

    print("\nRisk level breakdown:")
    print(results["risk_level"].value_counts().to_string())

    print("\nSample results:")
    print(
        results.head(10).to_string(
            index=False
        )
    )


if __name__ == "__main__":
    main()