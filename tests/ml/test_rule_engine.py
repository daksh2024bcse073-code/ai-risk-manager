"""Tests for the Phase 5 rule-based risk engine."""

import pandas as pd
import pytest

from ml.data_generation.config import GenerationConfig
from ml.data_generation.generator import SyntheticDataGenerator
from ml.features.config import FeatureConfig
from ml.features.pipeline import FeaturePipeline
from ml.rule_engine.config import RuleEngineConfig
from ml.rule_engine.engine import RuleBasedRiskEngine
from ml.rule_engine.rules import (
    rule_geo_mismatch,
    rule_high_amount_ratio,
    rule_identifier_reuse,
    rule_new_account_high_value,
    rule_prior_fraud_history,
    rule_repeated_failed_payments,
    rule_velocity,
)


@pytest.fixture()
def config():
    return RuleEngineConfig()


def base_row(**overrides) -> dict:
    row = {
        "amount": 500.0,
        "amount_to_avg_ratio": 1.0,
        "account_age_days": 400.0,
        "is_first_transaction": False,
        "velocity_count_10min": 0,
        "velocity_count_1h": 0,
        "failed_attempts_10min": 0,
        "card_prior_distinct_customers": 0,
        "device_prior_distinct_customers": 0,
        "ip_prior_distinct_customers": 0,
        "country_mismatch_prior": False,
        "prior_confirmed_fraud_count": 0,
    }
    row.update(overrides)
    return row


# --- individual rules --------------------------------------------------


def test_high_amount_ratio_does_not_fire_below_moderate_threshold(config):
    assert rule_high_amount_ratio(base_row(amount_to_avg_ratio=1.5), config) is None


def test_high_amount_ratio_tiers_scale_with_severity(config):
    moderate = rule_high_amount_ratio(base_row(amount_to_avg_ratio=2.5), config)
    high = rule_high_amount_ratio(base_row(amount_to_avg_ratio=4.0), config)
    critical = rule_high_amount_ratio(base_row(amount_to_avg_ratio=7.0), config)

    assert moderate.points == config.amount_ratio_points_moderate
    assert high.points == config.amount_ratio_points_high
    assert critical.points == config.amount_ratio_points_critical
    assert moderate.points < high.points < critical.points


def test_high_amount_ratio_does_not_fire_when_no_history(config):
    row = base_row()
    row["amount_to_avg_ratio"] = None
    assert rule_high_amount_ratio(row, config) is None


def test_new_account_high_value_requires_both_conditions(config):
    only_new = rule_new_account_high_value(
        base_row(is_first_transaction=True, amount=100.0), config
    )
    only_high_value = rule_new_account_high_value(
        base_row(is_first_transaction=False, account_age_days=400, amount=50000.0), config
    )
    both = rule_new_account_high_value(
        base_row(is_first_transaction=True, amount=50000.0), config
    )

    assert only_new is None
    assert only_high_value is None
    assert both is not None
    assert both.points == config.new_account_points


def test_velocity_rule_fires_on_10min_burst(config):
    result = rule_velocity(base_row(velocity_count_10min=3), config)
    assert result is not None
    assert result.points == config.velocity_10min_points


def test_velocity_rule_fires_on_1h_high_but_less_than_10min(config):
    result = rule_velocity(base_row(velocity_count_10min=0, velocity_count_1h=5), config)
    assert result is not None
    assert result.points == config.velocity_1h_points


def test_velocity_rule_silent_when_normal(config):
    assert rule_velocity(base_row(velocity_count_10min=1, velocity_count_1h=2), config) is None


def test_repeated_failed_payments_tiers(config):
    minor = rule_repeated_failed_payments(base_row(failed_attempts_10min=1), config)
    severe = rule_repeated_failed_payments(base_row(failed_attempts_10min=4), config)
    none = rule_repeated_failed_payments(base_row(failed_attempts_10min=0), config)

    assert minor.points == config.failed_10min_moderate_points
    assert severe.points == config.failed_10min_points
    assert none is None


def test_identifier_reuse_prioritizes_card_over_device_or_ip(config):
    result = rule_identifier_reuse(
        base_row(card_prior_distinct_customers=3, device_prior_distinct_customers=3), config
    )
    assert result.points == config.reuse_points_card
    assert "Card" in result.reason


def test_identifier_reuse_falls_back_to_device_or_ip(config):
    result = rule_identifier_reuse(base_row(device_prior_distinct_customers=2), config)
    assert result.points == config.reuse_points_device_or_ip


def test_identifier_reuse_minor_tier(config):
    result = rule_identifier_reuse(base_row(ip_prior_distinct_customers=1), config)
    assert result.points == config.reuse_points_minor


def test_identifier_reuse_silent_when_no_reuse(config):
    assert rule_identifier_reuse(base_row(), config) is None


def test_geo_mismatch_rule(config):
    assert rule_geo_mismatch(base_row(country_mismatch_prior=False), config) is None
    result = rule_geo_mismatch(base_row(country_mismatch_prior=True), config)
    assert result.points == config.geo_mismatch_points


def test_prior_fraud_history_scales_and_caps(config):
    one_incident = rule_prior_fraud_history(base_row(prior_confirmed_fraud_count=1), config)
    many_incidents = rule_prior_fraud_history(base_row(prior_confirmed_fraud_count=10), config)

    assert one_incident.points == config.prior_fraud_points_per_incident
    assert many_incidents.points == config.prior_fraud_points_cap  # capped, not 10x


# --- engine: composition, capping, classification -----------------------


def test_clean_transaction_scores_zero_with_no_reasons():
    engine = RuleBasedRiskEngine()
    result = engine.assess(base_row())
    assert result.risk_score == 0
    assert result.risk_level == "low"
    assert result.recommended_action == "approve"
    assert result.reasons == []


def test_score_is_capped_at_100():
    engine = RuleBasedRiskEngine()
    maximally_suspicious = base_row(
        amount_to_avg_ratio=10.0,
        velocity_count_10min=10,
        failed_attempts_10min=10,
        card_prior_distinct_customers=10,
        country_mismatch_prior=True,
        prior_confirmed_fraud_count=10,
    )
    result = engine.assess(maximally_suspicious)
    assert result.risk_score == 100.0
    assert result.risk_level == "critical"


def test_reasons_list_length_matches_triggered_rules():
    engine = RuleBasedRiskEngine()
    row = base_row(amount_to_avg_ratio=4.0, velocity_count_10min=3)
    result = engine.assess(row)
    assert len(result.reasons) == len(result.triggered_rules) == 2


def test_recommended_action_matches_each_risk_level():
    engine = RuleBasedRiskEngine()
    assert engine.classify_risk_level(0) == "low"
    assert engine.classify_risk_level(29.9) == "low"
    assert engine.classify_risk_level(30) == "medium"
    assert engine.classify_risk_level(59.9) == "medium"
    assert engine.classify_risk_level(60) == "high"
    assert engine.classify_risk_level(79.9) == "high"
    assert engine.classify_risk_level(80) == "critical"


def test_thresholds_are_configurable_not_hardcoded():
    strict_config = RuleEngineConfig(risk_threshold_low=5, risk_threshold_medium=10, risk_threshold_high=20)
    engine = RuleBasedRiskEngine(strict_config)
    # A score of 8 would be "low" under defaults (< 30), but "medium"
    # under the stricter custom config (>= 5, < 10) — proves
    # classification reads from config, not a hardcoded cutoff.
    assert engine.classify_risk_level(8) == "medium"


def test_rule_weights_are_configurable():
    custom_config = RuleEngineConfig(amount_ratio_points_critical=99.0)
    default_engine = RuleBasedRiskEngine()
    custom_engine = RuleBasedRiskEngine(custom_config)

    row = base_row(amount_to_avg_ratio=10.0)
    default_result = default_engine.assess(row)
    custom_result = custom_engine.assess(row)

    assert custom_result.risk_score > default_result.risk_score


# --- assess_batch ----------------------------------------------------------


def test_assess_batch_matches_assess_for_each_row():
    engine = RuleBasedRiskEngine()
    rows = [
        base_row(transaction_ref="TXN_A"),
        base_row(transaction_ref="TXN_B", amount_to_avg_ratio=6.0, velocity_count_10min=5),
    ]
    df = pd.DataFrame(rows)
    batch_result = engine.assess_batch(df)

    for row in rows:
        single = engine.assess(row)
        batch_row = batch_result[batch_result["transaction_ref"] == row["transaction_ref"]].iloc[0]
        assert batch_row["risk_score"] == single.risk_score
        assert batch_row["risk_level"] == single.risk_level
        assert batch_row["recommended_action"] == single.recommended_action
        assert batch_row["num_rules_triggered"] == len(single.triggered_rules)


# --- end-to-end sanity check against real generated + featurized data -----


@pytest.fixture(scope="module")
def scored_generated_data():
    gen_config = GenerationConfig(
        num_customers=300, avg_transactions_per_customer=20,
        num_fraud_rings=6, ring_size_min=3, ring_size_max=6,
    )
    data = SyntheticDataGenerator(gen_config).generate()
    features = FeaturePipeline(FeatureConfig()).transform(data["transactions"], data["customers"])

    engine = RuleBasedRiskEngine()
    return engine.assess_batch(features).merge(
        features[["transaction_ref", "is_fraud"]], on="transaction_ref"
    )


def test_fraud_transactions_score_higher_on_average_than_legitimate_ones(scored_generated_data):
    scored = scored_generated_data
    mean_fraud = scored.loc[scored["is_fraud"] == 1, "risk_score"].mean()
    mean_legit = scored.loc[scored["is_fraud"] == 0, "risk_score"].mean()

    assert mean_fraud > mean_legit * 2


def test_higher_risk_levels_have_higher_fraud_rate(scored_generated_data):
    scored = scored_generated_data
    fraud_rate_by_level = scored.groupby("risk_level")["is_fraud"].mean()
    levels_present = [lvl for lvl in ["low", "medium", "high", "critical"] if lvl in fraud_rate_by_level.index]

    # Fraud rate should be non-decreasing as risk level severity increases
    # (allowing ties where a level has very few observations).
    rates = [fraud_rate_by_level[lvl] for lvl in levels_present]
    assert rates == sorted(rates)
