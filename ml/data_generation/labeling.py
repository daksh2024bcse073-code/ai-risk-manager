"""Turns a transaction's generated risk signals into a fraud label.

This is the crux of "not just random labels" — `fraud_probability()`
computes a logistic-regression-style score from signals that are actually
present in the row (amount deviation, ring-shared identifiers, velocity,
failed attempts, geography, account-takeover phase, prior fraud history),
then the label is sampled from that probability. Labels correlate with
features by construction, with enough noise that the problem isn't
trivially separable — same as a real fraud dataset.

The literal probability/score is NOT written into the released dataset
(see generator.py) — only used internally to sample `is_fraud`, and
optionally logged to a debug file for our own validation.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from ml.data_generation.config import GenerationConfig


@dataclass
class RiskSignals:
    """Risk signals for a single generated transaction row.

    Each field corresponds 1:1 to a weight in
    `GenerationConfig.label_weights`.
    """

    amount_ratio: float  # amount / customer's typical amount
    ring_identifier: bool
    new_high_value: bool
    burst: bool
    failed_attempts: int
    geo_mismatch: bool
    takeover_phase: bool
    prior_fraud_count: int


def _sigmoid(x: float) -> float:
    return 1.0 / (1.0 + np.exp(-x))


def fraud_probability(signals: RiskSignals, config: GenerationConfig) -> float:
    w = config.label_weights
    score = config.label_intercept
    score += w["amount_ratio"] * np.log(max(signals.amount_ratio, 1e-3) + 1e-6)
    score += w["ring_identifier"] * float(signals.ring_identifier)
    score += w["new_high_value"] * float(signals.new_high_value)
    score += w["burst"] * float(signals.burst)
    score += w["failed_attempts"] * min(signals.failed_attempts, 5)
    score += w["geo_mismatch"] * float(signals.geo_mismatch)
    score += w["takeover_phase"] * float(signals.takeover_phase)
    score += w["prior_fraud_count"] * min(signals.prior_fraud_count, 5)
    return float(_sigmoid(score))


def dominant_fraud_type(signals: RiskSignals) -> str:
    """Best-effort human-readable category for a fraud-labeled row.

    Picks the single strongest contributing signal so `fraud_type` in the
    released dataset reads naturally (e.g. "stolen_card_ring") instead of
    listing every contributing factor. This is documentation metadata,
    not a feature engineering pipeline is expected to reconstruct.
    """
    candidates = []
    if signals.ring_identifier:
        candidates.append(("stolen_card_ring", 3))
    if signals.takeover_phase:
        candidates.append(("account_takeover", 3))
    if signals.new_high_value:
        candidates.append(("new_account_abuse", 2))
    if signals.failed_attempts >= 2:
        candidates.append(("card_testing", 2))
    if signals.burst:
        candidates.append(("rapid_fire_velocity", 1))
    if signals.geo_mismatch:
        candidates.append(("geo_anomaly", 1))
    if signals.amount_ratio >= 3:
        candidates.append(("unusual_amount", 1))

    if not candidates:
        return "unclassified"
    candidates.sort(key=lambda pair: pair[1], reverse=True)
    return candidates[0][0]


def reasons_for(signals: RiskSignals) -> list[str]:
    """Human-readable reasons, matching the style used in Phase 8's
    explainability output — reused here so the ground-truth debug file
    reads the same way the production risk engine eventually will.
    """
    reasons = []
    if signals.amount_ratio >= 2:
        reasons.append(
            f"Transaction amount is {signals.amount_ratio:.1f}x the customer's typical amount"
        )
    if signals.ring_identifier:
        reasons.append("Card/device/IP is shared across multiple customer accounts")
    if signals.new_high_value:
        reasons.append("New account making a high-value transaction")
    if signals.burst:
        reasons.append("Transaction is part of a rapid-fire velocity burst")
    if signals.failed_attempts:
        reasons.append(f"{signals.failed_attempts} failed attempts immediately preceding")
    if signals.geo_mismatch:
        reasons.append("Transaction country differs from customer's home country")
    if signals.takeover_phase:
        reasons.append("Account shows a sudden behavioral shift consistent with takeover")
    if signals.prior_fraud_count:
        reasons.append(f"Customer has {signals.prior_fraud_count} prior fraud-flagged transactions")
    return reasons
