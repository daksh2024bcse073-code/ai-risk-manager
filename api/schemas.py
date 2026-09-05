"""Pydantic schemas for the fraud risk API."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class TransactionFeatures(BaseModel):
    """Input schema for a single transaction."""

    transaction_ref: str | None = None

    amount: float

    hour_of_day: int
    day_of_week: int

    is_weekend: int
    is_night: int

    account_age_days: float

    customer_txn_count_prior: int
    customer_avg_amount_prior: float | None = None
    amount_to_avg_ratio: float | None = None

    is_first_transaction: int

    velocity_count_10min: int
    velocity_count_1h: int

    failed_attempts_10min: int
    failed_ratio_30d: float | None = None

    device_prior_distinct_customers: int
    card_prior_distinct_customers: int
    ip_prior_distinct_customers: int

    is_new_device_for_customer: int
    is_new_card_for_customer: int
    is_new_ip_for_customer: int

    country_mismatch_prior: int
    prior_confirmed_fraud_count: int

    payment_method: str
    country: str


class ScoreResponse(BaseModel):
    """Response schema for fraud scoring."""

    transaction_ref: str | None

    model: str

    fraud_probability: float

    action: str

    risk_level: str

    threshold_used: float

    reason: str


class BatchScoreRequest(BaseModel):
    """Request schema for batch transaction scoring."""

    transactions: list[TransactionFeatures]


class BatchScoreResponse(BaseModel):
    """Response schema for batch transaction scoring."""

    count: int

    results: list[ScoreResponse]


class HealthResponse(BaseModel):
    """Health check response."""

    status: str

    service: str

    model: str