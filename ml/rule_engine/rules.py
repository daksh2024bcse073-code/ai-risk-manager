"""Individual rules for the baseline rule-based risk engine.

Each rule is a small, independent, and transparent function: given a
transaction's engineered feature row (from `ml/features/pipeline.py`), it
either doesn't fire (returns `None`) or fires with a point contribution
and a plain-English reason. `engine.py` sums the points from every rule
that fires and collects the reasons — nothing here is a black box, which
is the entire point of a rule-based baseline: a merchant reviewing a
flagged transaction should be able to see exactly why.

Every rule takes the same signature: `(row, config) -> RuleResult | None`,
so `engine.py` can just iterate over a list of them.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Callable, Mapping, Optional

from ml.rule_engine.config import RuleEngineConfig


@dataclass
class RuleResult:
    rule_name: str
    points: float
    reason: str


RuleFn = Callable[[Mapping, RuleEngineConfig], Optional[RuleResult]]


def _get(row: Mapping, key: str):
    """Safe lookup that treats pandas NaN the same as a missing/None value."""
    value = row.get(key)
    if value is None:
        return None
    try:
        if isinstance(value, float) and math.isnan(value):
            return None
    except TypeError:
        pass
    return value


def rule_high_amount_ratio(row: Mapping, config: RuleEngineConfig) -> Optional[RuleResult]:
    """Transaction amount is significantly above the customer's own
    historical average — the single most direct "high transaction
    amount" signal from the product spec.
    """
    ratio = _get(row, "amount_to_avg_ratio")
    if ratio is None:
        return None  # no history yet -> handled by rule_new_account_high_value

    if ratio >= config.amount_ratio_critical:
        points = config.amount_ratio_points_critical
    elif ratio >= config.amount_ratio_high:
        points = config.amount_ratio_points_high
    elif ratio >= config.amount_ratio_moderate:
        points = config.amount_ratio_points_moderate
    else:
        return None

    return RuleResult(
        "high_amount_ratio",
        points,
        f"Transaction amount is {ratio:.1f}x the customer's historical average",
    )


def rule_new_account_high_value(row: Mapping, config: RuleEngineConfig) -> Optional[RuleResult]:
    """New customer + high-value transaction — there's no personal
    history to compare against yet, so this is a separate absolute-amount
    check rather than a ratio.
    """
    account_age = _get(row, "account_age_days")
    amount = _get(row, "amount")
    is_first = _get(row, "is_first_transaction")

    if amount is None or account_age is None:
        return None
    if not (is_first or account_age <= config.new_account_age_days):
        return None
    if amount < config.new_account_amount_threshold:
        return None

    return RuleResult(
        "new_account_high_value",
        config.new_account_points,
        f"New account (age {account_age:.0f} days) making a high-value transaction",
    )


def rule_velocity(row: Mapping, config: RuleEngineConfig) -> Optional[RuleResult]:
    """Unusually high transaction velocity — many transactions from the
    same customer in a short window.
    """
    v10 = _get(row, "velocity_count_10min")
    v1h = _get(row, "velocity_count_1h")

    if v10 is not None and v10 >= config.velocity_10min_critical:
        return RuleResult(
            "high_velocity",
            config.velocity_10min_points,
            f"{int(v10)} transactions from this customer in the previous 10 minutes",
        )
    if v1h is not None and v1h >= config.velocity_1h_high:
        return RuleResult(
            "high_velocity",
            config.velocity_1h_points,
            f"{int(v1h)} transactions from this customer in the previous hour",
        )
    return None


def rule_repeated_failed_payments(row: Mapping, config: RuleEngineConfig) -> Optional[RuleResult]:
    """Repeated failed payment attempts immediately before this
    transaction — a classic card-testing / brute-force signal.
    """
    failed = _get(row, "failed_attempts_10min")
    if failed is None:
        return None

    if failed >= config.failed_10min_critical:
        points = config.failed_10min_points
    elif failed >= config.failed_10min_moderate:
        points = config.failed_10min_moderate_points
    else:
        return None

    return RuleResult(
        "repeated_failed_payments",
        points,
        f"{int(failed)} failed payment attempts occurred in the previous 10 minutes",
    )


def rule_identifier_reuse(row: Mapping, config: RuleEngineConfig) -> Optional[RuleResult]:
    """Card, device, or IP already associated with other customer
    accounts — the core "multiple accounts sharing identifiers" /
    "one card used across many accounts" signal, and the same signal
    Phase 9's fraud-ring detector formalizes into explicit clusters.
    """
    card_reuse = _get(row, "card_prior_distinct_customers") or 0
    device_reuse = _get(row, "device_prior_distinct_customers") or 0
    ip_reuse = _get(row, "ip_prior_distinct_customers") or 0

    if card_reuse >= config.reuse_critical_distinct_customers:
        return RuleResult(
            "identifier_reuse",
            config.reuse_points_card,
            f"Card was previously associated with {int(card_reuse)} other account(s)",
        )
    if max(device_reuse, ip_reuse) >= config.reuse_critical_distinct_customers:
        which = "Device" if device_reuse >= ip_reuse else "IP address"
        count = max(device_reuse, ip_reuse)
        return RuleResult(
            "identifier_reuse",
            config.reuse_points_device_or_ip,
            f"{which} was previously associated with {int(count)} other account(s)",
        )
    if max(card_reuse, device_reuse, ip_reuse) >= 1:
        return RuleResult(
            "identifier_reuse",
            config.reuse_points_minor,
            "Card, device, or IP has minor prior association with another account",
        )
    return None


def rule_geo_mismatch(row: Mapping, config: RuleEngineConfig) -> Optional[RuleResult]:
    """Transaction country differs from the customer's usual country."""
    mismatch = _get(row, "country_mismatch_prior")
    if not mismatch:
        return None
    return RuleResult(
        "geo_mismatch",
        config.geo_mismatch_points,
        "Transaction originated from a country different from the customer's usual location",
    )


def rule_prior_fraud_history(row: Mapping, config: RuleEngineConfig) -> Optional[RuleResult]:
    """Customer has confirmed fraud history (subject to the same
    chargeback-resolution delay used when the feature was computed —
    see ml/features/pipeline.py).
    """
    count = _get(row, "prior_confirmed_fraud_count") or 0
    if count < 1:
        return None
    points = min(count * config.prior_fraud_points_per_incident, config.prior_fraud_points_cap)
    return RuleResult(
        "prior_fraud_history",
        points,
        f"Customer has {int(count)} prior confirmed fraud incident(s)",
    )


ALL_RULES: list[RuleFn] = [
    rule_high_amount_ratio,
    rule_new_account_high_value,
    rule_velocity,
    rule_repeated_failed_payments,
    rule_identifier_reuse,
    rule_geo_mismatch,
    rule_prior_fraud_history,
]
