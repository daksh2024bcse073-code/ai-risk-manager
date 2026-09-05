"""Time-based features.

These are pure functions of a transaction's own `occurred_at` timestamp
(and, for account age, the customer's `signup_date`) — there's no
cross-row aggregation here, so no leakage risk, and they can be computed
in one vectorized pass over the whole DataFrame.
"""

import pandas as pd

from ml.features.config import FeatureConfig


def add_time_features(df: pd.DataFrame, config: FeatureConfig) -> pd.DataFrame:
    occurred_at = df["occurred_at"]

    df["hour_of_day"] = occurred_at.dt.hour
    df["day_of_week"] = occurred_at.dt.dayofweek  # 0=Monday
    df["is_weekend"] = df["day_of_week"].isin([5, 6])
    df["is_night"] = df["hour_of_day"].between(
        config.night_hour_start, config.night_hour_end
    )
    return df


def add_account_age_feature(df: pd.DataFrame) -> pd.DataFrame:
    age_days = (df["occurred_at"] - df["signup_date"]).dt.total_seconds() / 86400.0
    # Should never be negative by construction (see ml/data_generation),
    # but clip defensively — a real-world raw feed could have data-entry
    # errors, and a negative account age would otherwise silently distort
    # the feature.
    df["account_age_days"] = age_days.clip(lower=0)
    return df
