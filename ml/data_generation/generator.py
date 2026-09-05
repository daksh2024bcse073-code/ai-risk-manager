"""Main synthetic transaction dataset generator.

`SyntheticDataGenerator.generate()` produces three DataFrames:

- `customers`   — the observable customer table (no ground-truth fields)
- `transactions` — the raw transaction log: this is what a real risk
  engine would actually see (amount, timestamp, identifiers, status,
  the `is_fraud` label, and a `fraud_type` category for documentation)
- `fraud_ring_ground_truth` — which customers belong to which planted
  fraud ring, and the shared identifiers. Held out of `transactions`/
  `customers` deliberately (see entities.py); used only to (a) document
  the dataset and (b) evaluate Phase 9's fraud-ring detector later.

See `data/DATASET_CARD.md` for the full methodology writeup.
"""

from __future__ import annotations

from datetime import timedelta

import numpy as np
import pandas as pd

from ml.data_generation.config import GenerationConfig
from ml.data_generation.entities import CustomerProfile, build_customers
from ml.data_generation.labeling import RiskSignals, dominant_fraud_type, fraud_probability


class SyntheticDataGenerator:
    def __init__(self, config: GenerationConfig | None = None):
        self.config = config or GenerationConfig()
        self.rng = np.random.default_rng(self.config.seed)

    def generate(self) -> dict[str, pd.DataFrame]:
        profiles, rings = build_customers(self.config, self.rng)

        transaction_rows: list[dict] = []
        txn_counter = 100_000  # -> TXN_100000, TXN_100001, ...

        for profile in profiles:
            rows, txn_counter = self._generate_customer_transactions(profile, txn_counter)
            transaction_rows.extend(rows)

        transactions_df = pd.DataFrame(transaction_rows).sort_values("occurred_at").reset_index(drop=True)

        customers_df = pd.DataFrame(
            [
                {
                    "customer_ref": p.customer_ref,
                    "signup_date": p.signup_date.date().isoformat(),
                    "country": p.country,
                }
                for p in profiles
            ]
        )

        ring_rows = [
            {
                "ring_id": ring.ring_id,
                "customer_ref": customer_ref,
                "shared_card_ref": ring.shared_card_ref,
                "shared_device_ref": ring.shared_device_ref,
                "shared_ip_ref": ring.shared_ip_ref,
            }
            for ring in rings
            for customer_ref in ring.member_customer_refs
        ]
        ring_ground_truth_df = pd.DataFrame(ring_rows)

        return {
            "customers": customers_df,
            "transactions": transactions_df,
            "fraud_ring_ground_truth": ring_ground_truth_df,
        }

    # -- per-customer sequence -------------------------------------------------

    def _generate_customer_transactions(
        self, profile: CustomerProfile, txn_counter: int
    ) -> tuple[list[dict], int]:
        rng = self.rng
        config = self.config

        lo = max(profile.signup_date, config.start_date)
        hi = config.end_date
        if lo >= hi:
            return [], txn_counter

        n_primary = max(1, int(rng.poisson(config.avg_transactions_per_customer)))

        occurrence_times = []
        t = lo
        for _ in range(n_primary):
            gap_hours = float(rng.exponential(profile.typical_interval_hours))
            t = t + timedelta(hours=gap_hours)
            if t > hi:
                break
            occurrence_times.append(t)

        rows: list[dict] = []
        running_fraud_count = 0

        for idx, occurred_at in enumerate(occurrence_times):
            progress = idx / max(len(occurrence_times) - 1, 1)
            is_takeover_phase = (
                profile.archetype == "compromised_late" and progress > profile.takeover_point
            )

            # Ring members mostly transact on their own identifiers, but
            # regularly route through the ring's shared card/device/IP —
            # more so once an account-takeover phase starts.
            ring_use_prob = 0.55 if not is_takeover_phase else 0.85
            use_ring_identifiers = profile.is_ring_member and rng.random() < ring_use_prob

            card_ref = self._pick_identifier(profile.home_card_refs, profile.ring_card_ref, use_ring_identifiers, rng)
            device_ref = self._pick_identifier(profile.home_device_refs, profile.ring_device_ref, use_ring_identifiers, rng)
            ip_ref = self._pick_identifier(profile.home_ip_refs, profile.ring_ip_ref, use_ring_identifiers, rng)

            geo_mismatch_prob = 0.35 if (profile.is_ring_member or is_takeover_phase) else 0.02
            geo_mismatch = rng.random() < geo_mismatch_prob
            country = self._pick_country(profile.country, geo_mismatch, rng)

            is_first_txn_new_account = idx == 0 and (occurred_at - profile.signup_date) < timedelta(days=14)
            is_new_high_value = profile.archetype == "new_high_value" and is_first_txn_new_account

            is_spike = (
                (profile.is_ring_member and use_ring_identifiers)
                or is_takeover_phase
                or is_new_high_value
            )
            amount_multiplier = float(rng.uniform(2.5, 8.0)) if is_spike else float(rng.uniform(0.3, 1.8))
            base_amount = float(rng.lognormal(mean=np.log(profile.typical_amount), sigma=0.35))
            amount = round(base_amount * amount_multiplier, 2)
            amount_ratio = amount / profile.typical_amount

            is_burst = use_ring_identifiers and rng.random() < 0.35

            if is_spike or use_ring_identifiers:
                n_failed = int(rng.integers(0, 6)) if rng.random() < 0.5 else 0
            elif rng.random() < 0.03:
                n_failed = int(rng.integers(1, 3))
            else:
                n_failed = 0

            signals = RiskSignals(
                amount_ratio=amount_ratio,
                ring_identifier=use_ring_identifiers,
                new_high_value=is_new_high_value,
                burst=is_burst,
                failed_attempts=n_failed,
                geo_mismatch=geo_mismatch,
                takeover_phase=is_takeover_phase,
                prior_fraud_count=running_fraud_count,
            )
            probability = fraud_probability(signals, config)
            probability = float(np.clip(probability + rng.normal(0, config.label_noise_std) * 0.02, 0, 1))
            is_fraud = bool(rng.random() < probability)
            if is_fraud:
                running_fraud_count += 1

            fraud_type = dominant_fraud_type(signals) if is_fraud else ""

            # Failed attempts immediately preceding the primary transaction —
            # same underlying intent, so they carry the same ground-truth
            # label (see data/DATASET_CARD.md for why this is not leakage
            # for the Phase 6 modeling task).
            for f in range(n_failed):
                fail_time = occurred_at - timedelta(seconds=int(rng.integers(15, 600)) * (n_failed - f))
                rows.append(
                    self._make_row(
                        txn_counter, profile, fail_time, round(amount * float(rng.uniform(0.8, 1.0)), 2),
                        card_ref, device_ref, ip_ref, country, "failed", is_fraud, fraud_type,
                    )
                )
                txn_counter += 1

            # Rapid-fire sibling transactions (velocity burst).
            if is_burst:
                for s in range(int(rng.integers(1, 4))):
                    sibling_time = occurred_at + timedelta(seconds=int(rng.integers(5, 180)) * (s + 1))
                    rows.append(
                        self._make_row(
                            txn_counter, profile, sibling_time, round(amount * float(rng.uniform(0.5, 1.0)), 2),
                            card_ref, device_ref, ip_ref, country, "success", is_fraud, fraud_type,
                        )
                    )
                    txn_counter += 1

            status = "success" if rng.random() > 0.05 else rng.choice(["failed", "pending"])
            rows.append(
                self._make_row(
                    txn_counter, profile, occurred_at, amount,
                    card_ref, device_ref, ip_ref, country, status, is_fraud, fraud_type,
                )
            )
            txn_counter += 1

        return rows, txn_counter

    # -- helpers -----------------------------------------------------------

    def _pick_identifier(
        self, home_pool: list[str], ring_identifier: str | None, use_ring: bool, rng: np.random.Generator
    ) -> str:
        if use_ring and ring_identifier:
            return ring_identifier
        return rng.choice(home_pool)

    def _pick_country(self, home_country: str, mismatch: bool, rng: np.random.Generator) -> str:
        if not mismatch:
            return home_country
        others = [c for c in self.config.countries if c != home_country]
        return rng.choice(others)

    def _make_row(
        self,
        txn_counter: int,
        profile: CustomerProfile,
        occurred_at,
        amount: float,
        card_ref: str,
        device_ref: str,
        ip_ref: str,
        country: str,
        status: str,
        is_fraud: bool,
        fraud_type: str,
    ) -> dict:
        return {
            "transaction_ref": f"TXN_{txn_counter}",
            "customer_ref": profile.customer_ref,
            "occurred_at": occurred_at.isoformat(),
            "amount": amount,
            "currency": self.config.currency,
            "payment_method": self.rng.choice(self.config.payment_methods),
            "status": status,
            "card_ref": card_ref,
            "device_ref": device_ref,
            "ip_ref": ip_ref,
            "country": country,
            "is_fraud": int(is_fraud),
            "fraud_type": fraud_type,
        }
