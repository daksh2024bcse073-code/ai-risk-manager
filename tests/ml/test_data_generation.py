"""Tests for the Phase 3 synthetic dataset generator.

Beyond basic schema/integrity checks, the important tests here are the
ones that verify labels are NOT random: fraud-flagged transactions should
disproportionately involve ring-shared identifiers, larger amounts
relative to the customer's own history, and other planted signals. If
someone breaks the label-generation logic such that it degenerates into
a coin flip, these tests should catch it.
"""

import numpy as np

from ml.data_generation.config import GenerationConfig
from ml.data_generation.generator import SyntheticDataGenerator


# --- schema & integrity ----------------------------------------------------


def test_generated_transactions_have_expected_columns(generated_data):
    txns = generated_data["transactions"]
    expected = {
        "transaction_ref",
        "customer_ref",
        "occurred_at",
        "amount",
        "currency",
        "payment_method",
        "status",
        "card_ref",
        "device_ref",
        "ip_ref",
        "country",
        "is_fraud",
        "fraud_type",
    }
    assert expected.issubset(set(txns.columns))


def test_transaction_refs_are_unique(generated_data):
    txns = generated_data["transactions"]
    assert txns["transaction_ref"].is_unique


def test_no_missing_values_in_core_fields(generated_data):
    txns = generated_data["transactions"]
    core_fields = [
        "transaction_ref", "customer_ref", "occurred_at", "amount",
        "payment_method", "status", "card_ref", "device_ref", "ip_ref",
        "country", "is_fraud",
    ]
    assert txns[core_fields].isnull().sum().sum() == 0


def test_all_transaction_customer_refs_exist_in_customers_table(generated_data):
    txns = generated_data["transactions"]
    customers = generated_data["customers"]
    assert set(txns["customer_ref"]).issubset(set(customers["customer_ref"]))


def test_amounts_are_positive(generated_data):
    txns = generated_data["transactions"]
    assert (txns["amount"] > 0).all()


def test_is_fraud_is_binary(generated_data):
    txns = generated_data["transactions"]
    assert set(txns["is_fraud"].unique()).issubset({0, 1})


# --- reproducibility ---------------------------------------------------


def test_same_seed_produces_identical_dataset(small_config):
    gen_a = SyntheticDataGenerator(GenerationConfig(**small_config.__dict__))
    gen_b = SyntheticDataGenerator(GenerationConfig(**small_config.__dict__))

    data_a = gen_a.generate()
    data_b = gen_b.generate()

    assert data_a["transactions"].equals(data_b["transactions"])
    assert data_a["customers"].equals(data_b["customers"])


def test_different_seed_produces_different_dataset(small_config):
    config_a = GenerationConfig(**{**small_config.__dict__, "seed": 1})
    config_b = GenerationConfig(**{**small_config.__dict__, "seed": 2})

    data_a = SyntheticDataGenerator(config_a).generate()
    data_b = SyntheticDataGenerator(config_b).generate()

    assert not data_a["transactions"]["amount"].equals(data_b["transactions"]["amount"])


# --- class imbalance -----------------------------------------------------


def test_fraud_rate_is_realistically_imbalanced(generated_data):
    txns = generated_data["transactions"]
    fraud_rate = txns["is_fraud"].mean()
    # A meaningful fraud detection problem, not a toy 50/50 split, and not
    # so rare that a small test dataset would have ~zero positives either.
    assert 0.005 < fraud_rate < 0.15


# --- fraud rings -----------------------------------------------------------


def test_fraud_ring_members_share_identifiers(generated_data):
    rings = generated_data["fraud_ring_ground_truth"]
    assert len(rings) > 0

    for ring_id, group in rings.groupby("ring_id"):
        assert group["customer_ref"].nunique() == len(group)  # no duplicate members
        assert group["shared_card_ref"].nunique() == 1
        assert group["shared_device_ref"].nunique() == 1
        assert group["shared_ip_ref"].nunique() == 1


def test_ring_shared_identifiers_appear_in_transactions_of_multiple_customers(generated_data):
    txns = generated_data["transactions"]
    rings = generated_data["fraud_ring_ground_truth"]

    # Take the first ring, confirm its shared card was actually used by
    # more than one distinct customer in the transaction log — this is
    # the concrete signal Phase 9's fraud-ring detector will look for.
    first_ring_card = rings.iloc[0]["shared_card_ref"]
    customers_using_card = txns.loc[txns["card_ref"] == first_ring_card, "customer_ref"].nunique()
    assert customers_using_card > 1


# --- labels correlate with signals, not random ------------------------


def test_ring_identifier_transactions_are_far_more_likely_to_be_fraud(generated_data):
    txns = generated_data["transactions"]
    rings = generated_data["fraud_ring_ground_truth"]

    ring_cards = set(rings["shared_card_ref"])
    txns = txns.copy()
    txns["uses_ring_card"] = txns["card_ref"].isin(ring_cards)

    fraud_rate_ring = txns.loc[txns["uses_ring_card"], "is_fraud"].mean()
    fraud_rate_non_ring = txns.loc[~txns["uses_ring_card"], "is_fraud"].mean()

    assert fraud_rate_ring > fraud_rate_non_ring * 3


def test_fraudulent_transactions_have_higher_amount_ratio_on_average(generated_data):
    txns = generated_data["transactions"].merge(
        generated_data["customers"], on="customer_ref", suffixes=("", "_cust")
    )
    customer_avg_amount = (
        generated_data["transactions"].groupby("customer_ref")["amount"].mean()
    )
    txns["customer_avg_amount"] = txns["customer_ref"].map(customer_avg_amount)
    txns["amount_ratio"] = txns["amount"] / txns["customer_avg_amount"]

    fraud_ratio_mean = txns.loc[txns["is_fraud"] == 1, "amount_ratio"].mean()
    legit_ratio_mean = txns.loc[txns["is_fraud"] == 0, "amount_ratio"].mean()

    assert fraud_ratio_mean > legit_ratio_mean


def test_fraud_labeled_rows_generally_have_a_populated_fraud_type(generated_data):
    txns = generated_data["transactions"]
    fraud_rows = txns.loc[txns["is_fraud"] == 1]
    non_empty_type_share = (fraud_rows["fraud_type"] != "").mean()
    # Most fraud rows should have an identifiable dominant reason; a
    # small unclassified tail (noise-driven fraud) is expected and fine.
    assert non_empty_type_share > 0.6


def test_legitimate_transactions_never_have_a_fraud_type(generated_data):
    txns = generated_data["transactions"]
    legit_rows = txns.loc[txns["is_fraud"] == 0]
    assert (legit_rows["fraud_type"] == "").all()
