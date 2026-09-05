from pathlib import Path
import sys

import pandas as pd

# Make sure the project root is importable when this script
# is executed directly with: python scripts/generate_data.py
PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from ml.data_generation.generator import SyntheticDataGenerator


def main():
    print("=" * 60)
    print("PHASE 3 — SYNTHETIC DATA GENERATION")
    print("=" * 60)

    print("\nInitializing synthetic data generator...")
    generator = SyntheticDataGenerator()

    print("Generating customers, transactions, and fraud-ring ground truth...")
    datasets = generator.generate()

    raw_dir = PROJECT_ROOT / "data" / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)

    customers_path = raw_dir / "customers.csv"
    transactions_path = raw_dir / "transactions.csv"
    rings_path = raw_dir / "fraud_ring_ground_truth.csv"

    print("\nSaving datasets...")

    datasets["customers"].to_csv(
        customers_path,
        index=False
    )

    datasets["transactions"].to_csv(
        transactions_path,
        index=False
    )

    datasets["fraud_ring_ground_truth"].to_csv(
        rings_path,
        index=False
    )

    # Summary
    transactions = datasets["transactions"]

    print("\n" + "=" * 60)
    print("DATA GENERATION COMPLETE")
    print("=" * 60)

    print(f"\nCustomers: {len(datasets['customers']):,}")
    print(f"Transactions: {len(transactions):,}")
    print(f"Fraud transactions: {int(transactions['is_fraud'].sum()):,}")
    print(
        f"Fraud rate: "
        f"{transactions['is_fraud'].mean() * 100:.2f}%"
    )
    print(
        f"Fraud ring memberships: "
        f"{len(datasets['fraud_ring_ground_truth']):,}"
    )

    print("\nFiles created:")
    print(f"  ✓ {customers_path}")
    print(f"  ✓ {transactions_path}")
    print(f"  ✓ {rings_path}")

    print("\nFraud type distribution:")
    fraud_only = transactions[transactions["is_fraud"] == 1]

    if len(fraud_only) > 0:
        print(fraud_only["fraud_type"].value_counts().to_string())

    print("\n" + "=" * 60)
    print("READY FOR FEATURE ENGINEERING")
    print("=" * 60)


if __name__ == "__main__":
    main()