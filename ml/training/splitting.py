"""Time-aware train/validation/test split.

Transactions are sorted by `occurred_at` and split by position — never
shuffled. This simulates real deployment: a model is trained on the
past and evaluated on data that comes strictly after it, the same way it
would actually be used in production. A random shuffle-split would let
the model implicitly learn from "future" transactions relative to any
given training example, which is a subtle but real form of leakage for
time-series-like problems such as fraud detection.
"""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from ml.training.config import TrainingConfig


@dataclass
class DataSplit:
    train: pd.DataFrame
    val: pd.DataFrame
    test: pd.DataFrame

    def summary(self) -> dict:
        def part_summary(name: str, df: pd.DataFrame) -> dict:
            return {
                "rows": len(df),
                "fraud_count": int(df["is_fraud"].sum()),
                "fraud_rate": round(float(df["is_fraud"].mean()), 4) if len(df) else None,
                "start": df["occurred_at"].min().isoformat() if len(df) else None,
                "end": df["occurred_at"].max().isoformat() if len(df) else None,
            }

        return {
            "train": part_summary("train", self.train),
            "val": part_summary("val", self.val),
            "test": part_summary("test", self.test),
        }


def time_aware_split(features: pd.DataFrame, config: TrainingConfig) -> DataSplit:
    """Filter to the modeling population (see `config.status_filter`) and
    split strictly chronologically into train / validation / test.

    The held-out test set produced here must never be used for feature
    selection, threshold tuning, or model selection — only for the final
    evaluation in Phase 7.
    """
    df = features.copy()
    df["occurred_at"] = pd.to_datetime(df["occurred_at"], utc=True)

    population = df[df["status"] == config.status_filter].sort_values("occurred_at").reset_index(drop=True)

    n = len(population)
    train_end = int(n * config.train_fraction)
    val_end = int(n * (config.train_fraction + config.val_fraction))

    train = population.iloc[:train_end].reset_index(drop=True)
    val = population.iloc[train_end:val_end].reset_index(drop=True)
    test = population.iloc[val_end:].reset_index(drop=True)

    return DataSplit(train=train, val=val, test=test)
