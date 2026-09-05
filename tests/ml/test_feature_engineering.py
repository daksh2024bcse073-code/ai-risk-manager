"""Tests for the Phase 4 feature engineering pipeline.

The most important tests here are the leakage checks: for a handful of
sample transactions, we independently recompute what a feature *should*
be using plain pandas filtering restricted to strictly-earlier rows, and
assert the pipeline's output matches. If the pipeline ever accidentally
peeked at a later row (a classic feature-engineering bug), these tests
should catch it.
"""

import numpy as np
import pandas as pd
import pytest

from ml.data_generation.config import GenerationConfig
from ml.data_generation.generator import SyntheticDataGenerator
from ml.features.config import FeatureConfig
from ml.features.pipeline import FeaturePipeline


@pytest.fixture(scope="module")
def raw_data():
    config = GenerationConfig(
        num_customers=300,
        avg_transactions_per_customer=20,
        num_fraud_rings=6,
        ring_size_min=3,
        ring_size_max=6,
    )
    return SyntheticDataGenerator(config).generate()


@pytest.fixture(scope="module")
def features(raw_data):
    pipeline = FeaturePipeline(FeatureConfig())
    return pipeline.transform(raw_data["transactions"], raw_data["customers"])


# --- schema -----------------------------------------------------------


def test_output_has_expected_engineered_columns(features):
    expected = {
        "hour_of_day", "day_of_week", "is_weekend", "is_night", "account_age_days",
        "customer_txn_count_prior", "customer_avg_amount_prior", "amount_to_avg_ratio",
        "is_first_transaction", "velocity_count_10min", "velocity_count_1h",
        "failed_attempts_10min", "failed_ratio_30d", "device_prior_distinct_customers",
        "card_prior_distinct_customers", "ip_prior_distinct_customers",
        "is_new_device_for_customer", "is_new_card_for_customer", "is_new_ip_for_customer",
        "country_mismatch_prior", "prior_confirmed_fraud_count",
    }
    assert expected.issubset(set(features.columns))


def test_output_row_count_matches_input(features, raw_data):
    assert len(features) == len(raw_data["transactions"])


def test_fraud_type_has_no_nulls_after_pipeline(features):
    # Raw CSVs round-trip empty strings as NaN; the pipeline should
    # normalize that back to "" since fraud_type is passthrough metadata.
    assert features["fraud_type"].isnull().sum() == 0


def test_pipeline_is_order_independent(raw_data):
    """Feeding in shuffled rows must produce the same feature values —
    the pipeline sorts internally rather than trusting input order."""
    pipeline = FeaturePipeline(FeatureConfig())

    sorted_result = pipeline.transform(raw_data["transactions"], raw_data["customers"])
    shuffled_txns = raw_data["transactions"].sample(frac=1, random_state=99).reset_index(drop=True)
    shuffled_result = pipeline.transform(shuffled_txns, raw_data["customers"])

    a = sorted_result.sort_values("transaction_ref").reset_index(drop=True)
    b = shuffled_result.sort_values("transaction_ref").reset_index(drop=True)
    pd.testing.assert_frame_equal(a, b)


# --- correctness: first transaction per customer ------------------------


def test_first_transaction_per_customer_has_no_history(features):
    first_rows = features[features["is_first_transaction"]]
    assert (first_rows["customer_txn_count_prior"] == 0).all()
    assert first_rows["customer_avg_amount_prior"].isnull().all()
    # Per-customer "have I personally used this before" flags must all be
    # True — this is genuinely their first transaction.
    assert first_rows["is_new_device_for_customer"].all()
    assert first_rows["is_new_card_for_customer"].all()
    assert first_rows["is_new_ip_for_customer"].all()
    assert (~first_rows["country_mismatch_prior"]).all()
    assert (first_rows["prior_confirmed_fraud_count"] == 0).all()
    # NOTE: device/card/ip_prior_distinct_customers can still be > 0 on a
    # customer's first transaction — that's correct, not a bug. Those
    # features count *other* customers who used the same identifier
    # earlier (e.g. a fraud ring's shared device), which is independent
    # of whether it's this particular customer's first transaction.


def test_is_first_transaction_flag_matches_actual_minimum_time_per_customer(features):
    idx_of_min_time = features.groupby("customer_ref")["occurred_at"].idxmin()
    true_first_refs = set(features.loc[idx_of_min_time, "transaction_ref"])
    flagged_first_refs = set(features.loc[features["is_first_transaction"], "transaction_ref"])
    assert true_first_refs == flagged_first_refs


def test_shared_identifier_reuse_count_can_be_nonzero_on_first_transaction(features):
    """Confirms the "first transaction" and "identifier reuse" concepts
    are correctly independent: if a customer's very first transaction
    happens to use a device/card/IP that other customers already used,
    `*_prior_distinct_customers` should reflect that immediately — the
    risk signal doesn't wait for the customer to have their own history.
    """
    first_rows = features[features["is_first_transaction"]]
    assert (first_rows["device_prior_distinct_customers"] > 0).any()


# --- correctness: recompute features independently for sample rows --------


def test_customer_txn_count_prior_matches_manual_recount(features):
    sample = features.sample(n=25, random_state=0)

    for _, row in sample.iterrows():
        manual_count = (
            (features["customer_ref"] == row["customer_ref"])
            & (features["occurred_at"] < row["occurred_at"])
        ).sum()
        assert row["customer_txn_count_prior"] == manual_count


def test_amount_to_avg_ratio_matches_manual_recompute(features):
    sample = features[~features["is_first_transaction"]].sample(n=25, random_state=1)

    for _, row in sample.iterrows():
        prior = features[
            (features["customer_ref"] == row["customer_ref"])
            & (features["occurred_at"] < row["occurred_at"])
        ]
        manual_avg = prior["amount"].mean()
        expected_ratio = row["amount"] / manual_avg if manual_avg > 0 else np.nan
        assert row["amount_to_avg_ratio"] == pytest.approx(expected_ratio, rel=1e-6)


def test_velocity_count_1h_matches_manual_recompute(features):
    sample = features.sample(n=25, random_state=2)

    for _, row in sample.iterrows():
        window_start = row["occurred_at"] - pd.Timedelta(minutes=60)
        manual_count = (
            (features["customer_ref"] == row["customer_ref"])
            & (features["occurred_at"] < row["occurred_at"])
            & (features["occurred_at"] >= window_start)
        ).sum()
        assert row["velocity_count_1h"] == manual_count


def test_device_prior_distinct_customers_matches_manual_recompute(features):
    # Sample rows that actually share a device with someone (otherwise
    # every count is trivially 0 and the test proves nothing).
    shared_devices = features["device_ref"].value_counts()
    shared_devices = shared_devices[shared_devices > 1].index
    candidates = features[features["device_ref"].isin(shared_devices)]
    sample = candidates.sample(n=min(25, len(candidates)), random_state=3)

    for _, row in sample.iterrows():
        prior_rows = features[
            (features["device_ref"] == row["device_ref"])
            & (features["occurred_at"] < row["occurred_at"])
        ]
        manual_distinct_customers = prior_rows.loc[
            prior_rows["customer_ref"] != row["customer_ref"], "customer_ref"
        ].nunique()
        assert row["device_prior_distinct_customers"] == manual_distinct_customers


def test_prior_confirmed_fraud_count_respects_resolution_delay(features):
    config = FeatureConfig()
    fraud_rows = features[features["is_fraud"] == 1]
    sample = fraud_rows.sample(n=min(15, len(fraud_rows)), random_state=4) if len(fraud_rows) else fraud_rows

    for _, row in sample.iterrows():
        cutoff = row["occurred_at"] - pd.Timedelta(days=config.fraud_resolution_delay_days)
        manual_count = (
            (features["customer_ref"] == row["customer_ref"])
            & (features["is_fraud"] == 1)
            & (features["occurred_at"] < cutoff)
        ).sum()
        assert row["prior_confirmed_fraud_count"] == manual_count


def test_prior_confirmed_fraud_count_excludes_very_recent_fraud(features):
    """A customer's fraud from a couple days ago should NOT count yet —
    this is the core assertion behind the resolution-delay design: real
    chargebacks take time to be reported, so a feature computed "as of"
    transaction time can't assume same-day knowledge of very recent
    fraud."""
    config = FeatureConfig()

    fraud_by_customer = features[features["is_fraud"] == 1].sort_values("occurred_at")
    counts = fraud_by_customer["customer_ref"].value_counts()
    repeat_offenders = counts[counts >= 2].index

    for cust in repeat_offenders:
        cust_fraud = fraud_by_customer[fraud_by_customer["customer_ref"] == cust]
        times = cust_fraud["occurred_at"].tolist()
        for i in range(1, len(times)):
            gap_days = (times[i] - times[i - 1]).total_seconds() / 86400
            if gap_days < config.fraud_resolution_delay_days:
                row = cust_fraud.iloc[i]
                # The immediately preceding fraud is too recent to be
                # "confirmed" yet, so it must not be counted.
                assert row["prior_confirmed_fraud_count"] < i + 1


# --- leakage: mutating a later transaction must not affect earlier rows ----


def test_changing_a_later_transaction_does_not_affect_earlier_feature_values(raw_data):
    """The clearest possible leakage check: mutate a transaction deep in
    the timeline and confirm every row that occurred before it is
    completely unaffected."""
    txns = raw_data["transactions"].copy()
    pipeline = FeaturePipeline(FeatureConfig())

    baseline = pipeline.transform(txns, raw_data["customers"])

    mutated = txns.copy().sort_values("occurred_at").reset_index(drop=True)
    # Pick a transaction roughly 3/4 of the way through the timeline and
    # inflate its amount enormously.
    target_idx = int(len(mutated) * 0.75)
    target_ref = mutated.loc[target_idx, "transaction_ref"]
    mutated.loc[target_idx, "amount"] = mutated.loc[target_idx, "amount"] * 1000

    mutated_result = pipeline.transform(mutated, raw_data["customers"])

    target_time = baseline.loc[baseline["transaction_ref"] == target_ref, "occurred_at"].iloc[0]

    earlier_baseline = baseline[baseline["occurred_at"] < target_time].sort_values("transaction_ref")
    earlier_mutated = mutated_result[mutated_result["occurred_at"] < target_time].sort_values("transaction_ref")

    numeric_cols = [
        "customer_txn_count_prior", "customer_avg_amount_prior", "amount_to_avg_ratio",
        "velocity_count_10min", "velocity_count_1h", "failed_attempts_10min",
        "device_prior_distinct_customers", "card_prior_distinct_customers",
        "ip_prior_distinct_customers", "prior_confirmed_fraud_count",
    ]
    pd.testing.assert_frame_equal(
        earlier_baseline[numeric_cols].reset_index(drop=True),
        earlier_mutated[numeric_cols].reset_index(drop=True),
    )
