"""Builds customer profiles and fraud-ring structures.

Two things happen here, deliberately kept separate from the row-by-row
transaction generation in `generator.py`:

1. **Archetypes** — each customer is assigned a behavioral archetype
   (normal / new_high_value / compromised_late / promo_abuser) that
   shapes their transaction *pattern* over time (amount distribution,
   frequency, whether they have an account-takeover phase, etc).

2. **Fraud rings** — a subset of customers are grouped into rings that
   share a card, device, and IP identifier. This is the concrete
   mechanism behind "multiple accounts sharing identifiers" / "one card
   used across many accounts" / "device reuse" from the product spec,
   and it becomes the ground truth `data/raw/fraud_ring_ground_truth.csv`
   that Phase 9's fraud-ring detector will be evaluated against.

Ring/archetype membership is intentionally NOT written into
`customers.csv` — a real risk engine wouldn't have that ground truth
available either. It only lives in the separate ground-truth file.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta

import numpy as np

from ml.data_generation.config import GenerationConfig


@dataclass
class CustomerProfile:
    customer_ref: str
    signup_date: datetime
    country: str
    archetype: str

    typical_amount: float
    typical_interval_hours: float

    home_card_refs: list[str]
    home_device_refs: list[str]
    home_ip_refs: list[str]

    is_ring_member: bool = False
    ring_id: str | None = None
    ring_card_ref: str | None = None
    ring_device_ref: str | None = None
    ring_ip_ref: str | None = None

    # Fraction of the way through the customer's transaction history at
    # which an account-takeover phase begins (only used for the
    # `compromised_late` archetype).
    takeover_point: float = 1.1  # >1 means "never" by default


@dataclass
class FraudRing:
    ring_id: str
    shared_card_ref: str
    shared_device_ref: str
    shared_ip_ref: str
    member_customer_refs: list[str] = field(default_factory=list)


def _random_signup_date(
    rng: np.random.Generator, config: GenerationConfig, recent_only: bool = False
) -> datetime:
    if recent_only:
        # "new_high_value" customers must actually BE new accounts within
        # the observation window, otherwise their first *observed*
        # transaction wouldn't really represent a new-account signal.
        span_days = max((config.end_date - config.start_date).days, 1)
        offset_days = int(rng.integers(0, span_days))
        return config.start_date + timedelta(days=offset_days)

    # Signups happen anywhere from 2 years before the window starts (long-
    # tenured customers) up to the very end of the window (brand-new
    # accounts, needed for the "new customer + high value" pattern).
    earliest = config.start_date - timedelta(days=730)
    span_days = (config.end_date - earliest).days
    offset_days = int(rng.integers(0, max(span_days, 1)))
    return earliest + timedelta(days=offset_days)


def _pick_archetype(rng: np.random.Generator, config: GenerationConfig) -> str:
    names = list(config.archetype_shares.keys())
    weights = np.array(list(config.archetype_shares.values()), dtype=float)
    weights = weights / weights.sum()
    return rng.choice(names, p=weights)


def build_customers(
    config: GenerationConfig, rng: np.random.Generator
) -> tuple[list[CustomerProfile], list[FraudRing]]:
    """Build customer profiles, then layer fraud rings on top of a subset."""

    profiles: list[CustomerProfile] = []
    for i in range(1, config.num_customers + 1):
        customer_ref = f"CUST_{i:05d}"
        country = rng.choice(config.countries)
        archetype = _pick_archetype(rng, config)
        signup_date = _random_signup_date(rng, config, recent_only=(archetype == "new_high_value"))

        # Typical spend varies a lot person to person (log-normal spread);
        # promo abusers skew toward small, frequent transactions.
        if archetype == "promo_abuser":
            typical_amount = float(rng.lognormal(mean=np.log(300), sigma=0.4))
            typical_interval_hours = float(rng.uniform(4, 24))
        else:
            typical_amount = float(rng.lognormal(mean=np.log(2500), sigma=0.7))
            typical_interval_hours = float(rng.uniform(24, 24 * 14))

        num_home_cards = 1 if rng.random() < 0.85 else 2
        num_home_devices = 1 if rng.random() < 0.9 else 2
        home_card_refs = [f"CARD_{int(rng.integers(1, 200_000)):06d}" for _ in range(num_home_cards)]
        home_device_refs = [f"DEV_{int(rng.integers(1, 200_000)):06d}" for _ in range(num_home_devices)]
        home_ip_refs = [f"IP_{int(rng.integers(1, 200_000)):06d}"]

        profile = CustomerProfile(
            customer_ref=customer_ref,
            signup_date=signup_date,
            country=country,
            archetype=archetype,
            typical_amount=typical_amount,
            typical_interval_hours=typical_interval_hours,
            home_card_refs=home_card_refs,
            home_device_refs=home_device_refs,
            home_ip_refs=home_ip_refs,
        )

        if archetype == "compromised_late":
            # Takeover happens somewhere in the back half of the account's
            # observed history — it looked normal for a while first.
            profile.takeover_point = float(rng.uniform(0.55, 0.9))

        profiles.append(profile)

    rings = _assign_fraud_rings(profiles, config, rng)
    return profiles, rings


def _assign_fraud_rings(
    profiles: list[CustomerProfile], config: GenerationConfig, rng: np.random.Generator
) -> list[FraudRing]:
    available_indices = list(range(len(profiles)))
    rng.shuffle(available_indices)

    rings: list[FraudRing] = []
    cursor = 0
    for ring_num in range(1, config.num_fraud_rings + 1):
        size = int(rng.integers(config.ring_size_min, config.ring_size_max + 1))
        if cursor + size > len(available_indices):
            break

        member_indices = available_indices[cursor : cursor + size]
        cursor += size

        ring_id = f"RING_{ring_num:04d}"
        ring = FraudRing(
            ring_id=ring_id,
            shared_card_ref=f"CARD_{int(rng.integers(1, 200_000)):06d}_RING",
            shared_device_ref=f"DEV_{int(rng.integers(1, 200_000)):06d}_RING",
            shared_ip_ref=f"IP_{int(rng.integers(1, 200_000)):06d}_RING",
        )

        for idx in member_indices:
            profile = profiles[idx]
            profile.is_ring_member = True
            profile.ring_id = ring_id
            profile.ring_card_ref = ring.shared_card_ref
            profile.ring_device_ref = ring.shared_device_ref
            profile.ring_ip_ref = ring.shared_ip_ref
            ring.member_customer_refs.append(profile.customer_ref)

        rings.append(ring)

    return rings
