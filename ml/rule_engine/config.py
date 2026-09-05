"""Configuration for the rule-based risk engine (Phase 5, "Baseline 1").

Every threshold and point weight lives here — nothing is hardcoded inside
`rules.py` — so the engine can be re-tuned or audited without touching
rule logic, and so `RiskLevel` classification stays consistent with
`backend/app/services/risk_assessments.py` (same 30/60/80 default cutoffs
and the same four-level scheme). The backend and this ML package are
deliberately kept independent (no import dependency between them — the
backend doesn't require pandas/numpy, and this package doesn't require
FastAPI/SQLAlchemy), so the values are duplicated here rather than
shared, but documented explicitly as intentional parity.
"""

from dataclasses import dataclass


@dataclass
class RuleEngineConfig:
    # --- Risk level cutoffs (must match backend RISK_THRESHOLD_* defaults) ---
    risk_threshold_low: int = 30
    risk_threshold_medium: int = 60
    risk_threshold_high: int = 80

    # --- Rule: high amount relative to customer's own history ---
    amount_ratio_critical: float = 5.0   # >= this ratio -> max points
    amount_ratio_high: float = 3.0
    amount_ratio_moderate: float = 2.0
    amount_ratio_points_critical: float = 35.0
    amount_ratio_points_high: float = 20.0
    amount_ratio_points_moderate: float = 10.0

    # --- Rule: new account + high absolute value (no history to compare against) ---
    new_account_age_days: float = 3.0
    new_account_amount_threshold: float = 8000.0
    new_account_points: float = 30.0

    # --- Rule: velocity ---
    velocity_10min_critical: int = 3
    velocity_10min_points: float = 25.0
    velocity_1h_high: int = 5
    velocity_1h_points: float = 15.0

    # --- Rule: repeated failed payments ---
    failed_10min_critical: int = 3
    failed_10min_points: float = 25.0
    failed_10min_moderate: int = 1
    failed_10min_moderate_points: float = 10.0

    # --- Rule: identifier reuse across accounts (fraud-ring signal) ---
    reuse_critical_distinct_customers: int = 2  # card shared with >= N other customers
    reuse_points_card: float = 30.0
    reuse_points_device_or_ip: float = 20.0
    reuse_points_minor: float = 10.0  # exactly 1 other customer on any identifier

    # --- Rule: geographic mismatch ---
    geo_mismatch_points: float = 10.0

    # --- Rule: prior confirmed fraud history ---
    prior_fraud_points_per_incident: float = 15.0
    prior_fraud_points_cap: float = 30.0

    # --- Score combination ---
    score_cap: float = 100.0
