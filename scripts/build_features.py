#!/usr/bin/env python3
"""Build the engineered feature table from the raw synthetic dataset.

Usage:
    python scripts/build_features.py
    python scripts/build_features.py --raw-dir data/raw --out-dir data/processed

Reads:
    data/raw/transactions.csv, data/raw/customers.csv
    (generate them first: python scripts/generate_dataset.py)

Writes:
    data/processed/features.csv
    data/processed/feature_summary.json

See ml/features/pipeline.py for the leakage-avoidance strategy and
data/FEATURE_CATALOG.md for the full feature list.
"""

import argparse
import json
import sys
import time
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

import pandas as pd  # noqa: E402

from ml.features.config import FeatureConfig  # noqa: E402
from ml.features.pipeline import FeaturePipeline  # noqa: E402


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw-dir", type=Path, default=REPO_ROOT / "data" / "raw")
    parser.add_argument("--out-dir", type=Path, default=REPO_ROOT / "data" / "processed")
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    transactions_path = args.raw_dir / "transactions.csv"
    customers_path = args.raw_dir / "customers.csv"
    if not transactions_path.exists() or not customers_path.exists():
        print(
            f"Raw dataset not found in {args.raw_dir}. "
            "Run `python scripts/generate_dataset.py` first."
        )
        sys.exit(1)

    print(f"Loading raw data from {args.raw_dir}...")
    transactions = pd.read_csv(transactions_path)
    customers = pd.read_csv(customers_path)

    print(f"Building features for {len(transactions)} transactions...")
    start = time.time()
    pipeline = FeaturePipeline(FeatureConfig())
    features = pipeline.transform(transactions, customers)
    elapsed = time.time() - start

    out_dir = args.out_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    features.to_csv(out_dir / "features.csv", index=False)

    summary = {
        "generated_in_seconds": round(elapsed, 2),
        "num_rows": len(features),
        "num_columns": len(features.columns),
        "columns": list(features.columns),
        "null_counts": {
            col: int(n) for col, n in features.isnull().sum().items() if n > 0
        },
    }
    with open(out_dir / "feature_summary.json", "w") as f:
        json.dump(summary, f, indent=2, default=str)

    print(f"Done in {elapsed:.1f}s. Wrote {out_dir}/features.csv ({features.shape[0]} rows, {features.shape[1]} columns)")
    print(json.dumps(summary, indent=2, default=str))


if __name__ == "__main__":
    main()
