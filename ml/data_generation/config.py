"""Configuration for the synthetic transaction dataset generator.

Every tunable knob lives here rather than scattered through the
generation logic, so the dataset can be regenerated at a different scale
or with different fraud prevalence without touching generator code.
"""

from dataclasses import dataclass, field
from datetime import datetime, timezone


@dataclass
class GenerationConfig:
    seed: int = 42

    # --- Scale ---
    num_customers: int = 4000
    avg_transactions_per_customer: float = 30.0

    # --- Time window ---
    # ~9 months of history, ending "today" relative to project build time.
    # A time-aware train/validation/test split (Phase 6) will carve this
    # single window into three ranges rather than shuffling rows randomly.
    start_date: datetime = field(
        default_factory=lambda: datetime(2025, 12, 1, tzinfo=timezone.utc)
    )
    end_date: datetime = field(
        default_factory=lambda: datetime(2026, 8, 28, tzinfo=timezone.utc)
    )

    # --- Fraud ring structure ---
    # A "ring" is a cluster of customer accounts that share a card, a
    # device, and an IP identifier — the ground truth for Phase 9's
    # fraud-ring detector. See data/DATASET_CARD.md.
    num_fraud_rings: int = 45
    ring_size_min: int = 3
    ring_size_max: int = 9

    # --- Customer behavioral archetypes (see entities.py) ---
    # Approximate population shares; the actual counts are rounded and
    # ring membership is layered on top of these (a ring member can also
    # be a "new_high_value" or "compromised_late" archetype).
    archetype_shares: dict = field(
        default_factory=lambda: {
            "normal": 0.86,
            "new_high_value": 0.05,
            "compromised_late": 0.05,
            "promo_abuser": 0.04,
        }
    )

    countries: tuple = ("IN", "US", "GB", "AE", "SG", "AU")
    payment_methods: tuple = ("card", "upi", "netbanking", "wallet")
    currency: str = "INR"

    # --- Label generation (see labeling.py) ---
    # Logistic-regression-style weights turning generated risk signals
    # into a fraud probability. Tuned empirically so the resulting
    # dataset lands in a realistic ~1.5%-4% fraud rate — a genuinely
    # imbalanced classification problem, not a 50/50 toy set.
    label_intercept: float = -6.6
    label_weights: dict = field(
        default_factory=lambda: {
            "amount_ratio": 0.45,       # log(amount / customer's typical amount)
            "ring_identifier": 2.0,     # uses a shared fraud-ring card/device/ip
            "new_high_value": 1.6,      # first transaction, new account, high value
            "burst": 0.9,               # part of a rapid-fire transaction cluster
            "failed_attempts": 0.35,    # preceding failed attempts (capped at 5)
            "geo_mismatch": 0.7,        # country differs from the customer's home country
            "takeover_phase": 1.8,      # account-takeover phase of a compromised account
            "prior_fraud_count": 0.5,   # repeated chargeback/fraud history (capped at 5)
        }
    )
    label_noise_std: float = 0.6
