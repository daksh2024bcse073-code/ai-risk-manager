"""Configuration for the feature engineering pipeline.

All window sizes and the chargeback-resolution-delay assumption live here
so they can be tuned or referenced from tests/docs without hunting
through pipeline logic.
"""

from dataclasses import dataclass


@dataclass
class FeatureConfig:
    # --- Velocity windows (trailing, strictly-before-current-row) ---
    velocity_window_minutes_short: int = 10
    velocity_window_minutes_long: int = 60

    # --- Failed-payment windows ---
    failed_window_minutes: int = 10
    failed_ratio_window_days: int = 30

    # --- Chargeback / fraud resolution delay ---
    # In real payment systems, a chargeback isn't confirmed the instant a
    # transaction happens — banks and card networks typically take
    # anywhere from ~15 to 90 days to report one. A "prior fraud count"
    # feature that used a customer's most recent transactions as if they
    # were already confirmed fraudulent would be leaking information from
    # the future relative to when a real system could actually know it.
    # We use a conservative fixed delay: only transactions more than this
    # many days before the current one can contribute to
    # `prior_confirmed_fraud_count`.
    fraud_resolution_delay_days: int = 21

    # --- "Night" hours for the is_night time feature ---
    night_hour_start: int = 0
    night_hour_end: int = 5  # inclusive
