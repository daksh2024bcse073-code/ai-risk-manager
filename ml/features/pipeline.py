"""Main feature engineering pipeline.

`FeaturePipeline.transform()` takes the raw transaction log + customers
table (Phase 3's output) and returns a feature table ready for the risk
engine / ML model.

## Leakage-avoidance strategy

Every stateful feature here (running averages, velocity counts, reuse
counts, prior-fraud counts, ...) is computed with a **single pass over
transactions in strict time order**, where the feature for row *i* only
ever reads state accumulated from rows that occurred strictly before row
*i*'s timestamp — never from row *i* itself or anything later. State is
updated with row *i* only *after* its features have been computed. This
mirrors how a real risk engine works: at decision time, it only has
access to what happened before "now".

This is more expensive than a fully vectorized pandas computation, but it
is the most straightforward way to make the no-leakage property obvious
and easy to test (see `tests/ml/test_feature_engineering.py`), which
matters more here than raw speed at this dataset size (~100k rows runs in
a few seconds).

Time-only features (hour of day, account age, ...) don't have this risk
and are computed separately in `time_features.py` via vectorized pandas
operations.
"""

from __future__ import annotations

import bisect
from collections import defaultdict, deque

import numpy as np
import pandas as pd

from ml.features.config import FeatureConfig
from ml.features.time_features import add_account_age_feature, add_time_features


class FeaturePipeline:
    def __init__(self, config: FeatureConfig | None = None):
        self.config = config or FeatureConfig()

    def transform(self, transactions: pd.DataFrame, customers: pd.DataFrame) -> pd.DataFrame:
        df = transactions.copy()
        df["occurred_at"] = pd.to_datetime(df["occurred_at"], utc=True)
        if "fraud_type" in df.columns:
            df["fraud_type"] = df["fraud_type"].fillna("")

        customers = customers.copy()
        customers["signup_date"] = pd.to_datetime(customers["signup_date"], utc=True)
        df = df.merge(
            customers[["customer_ref", "signup_date"]], on="customer_ref", how="left"
        )

        # Sort into strict processing order. Ties (identical timestamps,
        # which can happen with synthetic data) are broken by
        # transaction_ref so the pipeline is fully deterministic
        # regardless of the input row order.
        df = df.sort_values(["occurred_at", "transaction_ref"]).reset_index(drop=True)

        df = add_time_features(df, self.config)
        df = add_account_age_feature(df)
        df = self._add_stateful_features(df)

        return df

    # -- the single leakage-free pass ---------------------------------------

    def _add_stateful_features(self, df: pd.DataFrame) -> pd.DataFrame:
        config = self.config

        # Per-customer running amount statistics.
        cust_count: dict[str, int] = defaultdict(int)
        cust_sum: dict[str, float] = defaultdict(float)

        # Per-customer trailing-window event deques: (timestamp, status).
        cust_recent_events: dict[str, deque] = defaultdict(deque)

        # Per-customer sorted list of fraud-labeled transaction times
        # (append-only, always increasing — safe to bisect).
        cust_fraud_times: dict[str, list] = defaultdict(list)

        # Per-customer country history (for "differs from usual country").
        cust_country_counts: dict[str, dict] = defaultdict(lambda: defaultdict(int))

        # Global identifier -> set of customer_refs seen using it so far.
        device_users: dict[str, set] = defaultdict(set)
        card_users: dict[str, set] = defaultdict(set)
        ip_users: dict[str, set] = defaultdict(set)

        # Per-customer sets of identifiers they've personally used before.
        cust_devices_seen: dict[str, set] = defaultdict(set)
        cust_cards_seen: dict[str, set] = defaultdict(set)
        cust_ips_seen: dict[str, set] = defaultdict(set)

        n = len(df)
        out = {
            "customer_txn_count_prior": np.zeros(n, dtype=np.int64),
            "customer_avg_amount_prior": np.full(n, np.nan, dtype=np.float64),
            "amount_to_avg_ratio": np.full(n, np.nan, dtype=np.float64),
            "is_first_transaction": np.zeros(n, dtype=bool),
            "velocity_count_10min": np.zeros(n, dtype=np.int64),
            "velocity_count_1h": np.zeros(n, dtype=np.int64),
            "failed_attempts_10min": np.zeros(n, dtype=np.int64),
            "failed_ratio_30d": np.full(n, np.nan, dtype=np.float64),
            "device_prior_distinct_customers": np.zeros(n, dtype=np.int64),
            "card_prior_distinct_customers": np.zeros(n, dtype=np.int64),
            "ip_prior_distinct_customers": np.zeros(n, dtype=np.int64),
            "is_new_device_for_customer": np.zeros(n, dtype=bool),
            "is_new_card_for_customer": np.zeros(n, dtype=bool),
            "is_new_ip_for_customer": np.zeros(n, dtype=bool),
            "country_mismatch_prior": np.zeros(n, dtype=bool),
            "prior_confirmed_fraud_count": np.zeros(n, dtype=np.int64),
        }

        short_window = pd.Timedelta(minutes=config.velocity_window_minutes_short)
        long_window = pd.Timedelta(minutes=config.velocity_window_minutes_long)
        failed_window = pd.Timedelta(minutes=config.failed_window_minutes)
        ratio_window = pd.Timedelta(days=config.failed_ratio_window_days)
        resolution_delay = pd.Timedelta(days=config.fraud_resolution_delay_days)

        # Widest trailing window we need to retain in the per-customer
        # event deque, so we only ever trim/scan a bounded amount of data.
        max_window = max(short_window, long_window, failed_window, ratio_window)

        occurred = df["occurred_at"].to_numpy()
        customer_refs = df["customer_ref"].to_numpy()
        amounts = df["amount"].to_numpy()
        statuses = df["status"].to_numpy()
        countries = df["country"].to_numpy()
        device_refs = df["device_ref"].to_numpy()
        card_refs = df["card_ref"].to_numpy()
        ip_refs = df["ip_ref"].to_numpy()
        is_fraud = df["is_fraud"].to_numpy()

        for i in range(n):
            cust = customer_refs[i]
            now = occurred[i]
            amount = amounts[i]

            # --- running amount stats (prior only) ---
            prior_count = cust_count[cust]
            out["customer_txn_count_prior"][i] = prior_count
            out["is_first_transaction"][i] = prior_count == 0
            if prior_count > 0:
                prior_avg = cust_sum[cust] / prior_count
                out["customer_avg_amount_prior"][i] = prior_avg
                out["amount_to_avg_ratio"][i] = amount / prior_avg if prior_avg > 0 else np.nan

            # --- trim + scan the trailing event deque (prior only) ---
            events = cust_recent_events[cust]
            cutoff = now - max_window
            while events and events[0][0] < cutoff:
                events.popleft()

            velocity_10min = 0
            velocity_1h = 0
            failed_10min = 0
            failed_30d = 0
            total_30d = 0
            for ts, status in events:
                age = now - ts
                if age <= long_window:
                    velocity_1h += 1
                    if age <= short_window:
                        velocity_10min += 1
                if age <= failed_window and status == "failed":
                    failed_10min += 1
                if age <= ratio_window:
                    total_30d += 1
                    if status == "failed":
                        failed_30d += 1

            out["velocity_count_10min"][i] = velocity_10min
            out["velocity_count_1h"][i] = velocity_1h
            out["failed_attempts_10min"][i] = failed_10min
            out["failed_ratio_30d"][i] = (failed_30d / total_30d) if total_30d > 0 else np.nan

            # --- identifier reuse (prior only, global across customers) ---
            device_ref, card_ref, ip_ref = device_refs[i], card_refs[i], ip_refs[i]

            prior_device_users = device_users[device_ref] - {cust}
            prior_card_users = card_users[card_ref] - {cust}
            prior_ip_users = ip_users[ip_ref] - {cust}
            out["device_prior_distinct_customers"][i] = len(prior_device_users)
            out["card_prior_distinct_customers"][i] = len(prior_card_users)
            out["ip_prior_distinct_customers"][i] = len(prior_ip_users)

            out["is_new_device_for_customer"][i] = device_ref not in cust_devices_seen[cust]
            out["is_new_card_for_customer"][i] = card_ref not in cust_cards_seen[cust]
            out["is_new_ip_for_customer"][i] = ip_ref not in cust_ips_seen[cust]

            # --- geography ---
            country = countries[i]
            country_counts = cust_country_counts[cust]
            if country_counts:
                usual_country = max(country_counts, key=country_counts.get)
                out["country_mismatch_prior"][i] = country != usual_country
            # else: no prior history -> False (can't call a mismatch on a
            # customer's very first transaction).

            # --- delayed prior-fraud count ---
            fraud_times = cust_fraud_times[cust]
            delayed_cutoff = now - resolution_delay
            out["prior_confirmed_fraud_count"][i] = bisect.bisect_left(fraud_times, delayed_cutoff)

            # --- update state with the CURRENT row (after computing features) ---
            cust_count[cust] = prior_count + 1
            cust_sum[cust] = cust_sum[cust] + amount
            events.append((now, statuses[i]))
            device_users[device_ref].add(cust)
            card_users[card_ref].add(cust)
            ip_users[ip_ref].add(cust)
            cust_devices_seen[cust].add(device_ref)
            cust_cards_seen[cust].add(card_ref)
            cust_ips_seen[cust].add(ip_ref)
            country_counts[country] += 1
            if is_fraud[i]:
                cust_fraud_times[cust].append(now)  # stays sorted: appended in time order

        for col, values in out.items():
            df[col] = values

        return df
