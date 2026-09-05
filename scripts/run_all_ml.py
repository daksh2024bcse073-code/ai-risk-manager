#!/usr/bin/env python3
"""Run the complete ML pipeline in one command: generate the synthetic
dataset, build engineered features, score everything with the rule-based
risk engine, then train the Logistic Regression and XGBoost models.

Usage:
    python scripts/run_all_ml.py

Equivalent to running, in order:
    python scripts/generate_dataset.py
    python scripts/build_features.py
    python scripts/run_rule_engine.py
    python scripts/train_models.py

Each step is a real subprocess (not just an imported function call) so
their own CLI flags/output/exit codes behave exactly like running them
individually — this is purely a convenience wrapper, not different logic.
Stops immediately if any step fails.
"""

import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]

STEPS = [
    ("Generating synthetic dataset", REPO_ROOT / "scripts" / "generate_dataset.py"),
    ("Building engineered features", REPO_ROOT / "scripts" / "build_features.py"),
    ("Running the rule-based risk engine", REPO_ROOT / "scripts" / "run_rule_engine.py"),
    ("Training ML models (Logistic Regression + XGBoost)", REPO_ROOT / "scripts" / "train_models.py"),
]


def main() -> None:
    for i, (label, script_path) in enumerate(STEPS, start=1):
        print(f"\n{'=' * 70}\nStep {i}/{len(STEPS)}: {label}\n{'=' * 70}")
        result = subprocess.run([sys.executable, str(script_path)])
        if result.returncode != 0:
            print(f"\nStep {i} ({label}) failed with exit code {result.returncode}. Stopping.")
            sys.exit(result.returncode)

    print(f"\n{'=' * 70}\nDone. Outputs written to {REPO_ROOT / 'data'}/raw, /processed, "
          f"and trained models to {REPO_ROOT / 'ml' / 'models'}.\n{'=' * 70}")


if __name__ == "__main__":
    main()
