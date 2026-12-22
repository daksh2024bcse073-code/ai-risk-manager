"""Integration checks using the versioned artifacts shipped with the demo."""
import pytest
from fastapi.testclient import TestClient

from api.main import app, service
from api.schemas import TransactionFeatures
from api.transaction_store import transactions

client = TestClient(app)
routine = dict(
    amount=1500, customer_avg_amount_prior=1400, account_age_days=260,
    customer_txn_count_prior=30, hour_of_day=14, day_of_week=2, country="in",
    payment_method="UPI", velocity_count_10min=0, velocity_count_1h=1,
    failed_attempts_10min=0, failed_ratio_30d=0, prior_confirmed_fraud_count=0,
    device_prior_distinct_customers=0, card_prior_distinct_customers=0,
    ip_prior_distinct_customers=0, is_new_device_for_customer=0,
    is_new_card_for_customer=0, is_new_ip_for_customer=0, country_mismatch_prior=0,
)


def test_score_matches_batch_and_analytics():
    transactions.clear()
    risky = dict(routine, country="AU", payment_method="card", velocity_count_10min=4,
                 velocity_count_1h=6, failed_attempts_10min=2, failed_ratio_30d=.44,
                 prior_confirmed_fraud_count=8, device_prior_distinct_customers=5,
                 card_prior_distinct_customers=5, ip_prior_distinct_customers=5,
                 country_mismatch_prior=1, transaction_ref="B")
    records = [routine, risky]
    singles = [client.post("/score", json=row).json() for row in records]
    batch = client.post("/score/batch", json={"transactions": records}).json()
    assert batch["results"] == singles
    assert singles[0]["transaction_ref"] is None
    assert singles[0]["fraud_probability"] < .05
    assert singles[0]["action"] == "APPROVE"
    assert singles[1]["action"] == "BLOCK"
    assert singles[1]["threshold_used"] == .91
    assert client.get("/analytics").json()["blocked_transactions"] == 2
    assert len([route for route in app.routes if route.path == "/score"]) == 1


def test_derived_features_are_authoritative():
    item = TransactionFeatures(**dict(routine, day_of_week=6, hour_of_day=5,
                                      is_weekend=0, is_night=0, amount_to_avg_ratio=80))
    assert item.is_night == item.is_weekend == 1
    assert item.amount_to_avg_ratio == pytest.approx(1500 / 1400)
    assert item.payment_method == "upi" and item.country == "IN"
    new = dict(routine, customer_txn_count_prior=0, velocity_count_1h=0)
    first = TransactionFeatures(**new)
    assert first.is_new_device_for_customer == first.is_first_transaction == 1
    assert first.amount_to_avg_ratio is first.customer_avg_amount_prior is None
    assert client.post("/score", json=new).status_code == 200


@pytest.mark.parametrize("bad", [
    {"amount": -1}, {"day_of_week": 7}, {"hour_of_day": 24}, {"failed_ratio_30d": 2},
    {"failed_attempts_10min": 1}, {"velocity_count_10min": 2}, {"country": "ZZ"},
    {"payment_method": "unknown"}, {"customer_avg_amount_prior": 0},
])
def test_reject_invalid_transactions(bad):
    assert client.post("/score", json={**routine, **bad}).status_code == 422


def test_decision_boundaries():
    decide = service.decision_engine.decide
    assert [decide(x).action for x in (.599, .6, .90, .91)] == [
        "APPROVE", "REVIEW", "REVIEW", "BLOCK"]
    with pytest.raises(ValueError):
        decide(float("nan"))
