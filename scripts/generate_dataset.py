#!/usr/bin/env python3
"""Generate the synthetic transaction dataset and write it to data/raw/.

Usage:
    python scripts/generate_dataset.py
    python scripts/generate_dataset.py --num-customers 8000 --seed 7
    python scripts/generate_dataset.py --out-dir data/raw

Writes:
    data/raw/customers.csv
    data/raw/transactions.csv
    data/raw/fraud_ring_ground_truth.csv
    data/raw/generation_summary.json   (stats for the dataset card / sanity checks)

See data/DATASET_CARD.md for the full methodology.
"""

import argparse
import json
import sys
import time
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from ml.data_generation.config import GenerationConfig  # noqa: E402
from ml.data_generation.generator import SyntheticDataGenerator  # noqa: E402


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--num-customers", type=int, default=GenerationConfig.num_customers)
    parser.add_argument(
        "--avg-transactions-per-customer",
        type=float,
        default=GenerationConfig.avg_transactions_per_customer,
    )
    parser.add_argument("--seed", type=int, default=GenerationConfig.seed)
    parser.add_argument(
        "--out-dir", type=Path, default=REPO_ROOT / "data" / "raw", help="Output directory"
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    config = GenerationConfig(
        seed=args.seed,
        num_customers=args.num_customers,
        avg_transactions_per_customer=args.avg_transactions_per_customer,
    )

    print(f"Generating synthetic dataset (seed={config.seed}, customers={config.num_customers})...")
    start = time.time()
    generator = SyntheticDataGenerator(config)
    data = generator.generate()
    elapsed = time.time() - start

    out_dir = args.out_dir
    out_dir.mkdir(parents=True, exist_ok=True)

    data["customers"].to_csv(out_dir / "customers.csv", index=False)
    data["transactions"].to_csv(out_dir / "transactions.csv", index=False)
    data["fraud_ring_ground_truth"].to_csv(out_dir / "fraud_ring_ground_truth.csv", index=False)

    txns = data["transactions"]
    summary = {
        "generated_in_seconds": round(elapsed, 2),
        "seed": config.seed,
        "num_customers": len(data["customers"]),
        "num_customers_with_transactions": int(txns["customer_ref"].nunique()),
        "num_transactions": len(txns),
        "fraud_rate": round(float(txns["is_fraud"].mean()), 4),
        "status_breakdown": txns["status"].value_counts().to_dict(),
        "fraud_type_breakdown": {
            k: int(v) for k, v in txns.loc[txns["is_fraud"] == 1, "fraud_type"].value_counts().items()
        },
        "date_range": {
            "min": txns["occurred_at"].min(),
            "max": txns["occurred_at"].max(),
        },
        "num_fraud_rings": int(data["fraud_ring_ground_truth"]["ring_id"].nunique()),
        "num_ring_member_customers": int(data["fraud_ring_ground_truth"]["customer_ref"].nunique()),
    }
    with open(out_dir / "generation_summary.json", "w") as f:
        json.dump(summary, f, indent=2, default=str)

    print(f"Done in {elapsed:.1f}s. Wrote to {out_dir}/")
    print(json.dumps(summary, indent=2, default=str))


if __name__ == "__main__":
    main()
