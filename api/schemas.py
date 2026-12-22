"""Pydantic schemas for the fraud risk API."""

from __future__ import annotations

from math import isfinite

from pydantic import BaseModel, ConfigDict, Field, model_validator


class TransactionFeatures(BaseModel):
    """Input schema for a single transaction."""

    model_config = ConfigDict(allow_inf_nan=False, str_strip_whitespace=True)
    transaction_ref: str | None = None

    amount: float = Field(gt=0)

    hour_of_day: int = Field(ge=0, le=23)
    day_of_week: int = Field(ge=0, le=6)

    is_weekend: int = Field(ge=0, le=1, default=0)
    is_night: int = Field(ge=0, le=1, default=0)

    account_age_days: float = Field(ge=0)

    customer_txn_count_prior: int = Field(ge=0)
    customer_avg_amount_prior: float | None = None
    amount_to_avg_ratio: float | None = None

    is_first_transaction: int = Field(ge=0, le=1, default=0)

    velocity_count_10min: int = Field(ge=0)
    velocity_count_1h: int = Field(ge=0)

    failed_attempts_10min: int = Field(ge=0)
    failed_ratio_30d: float | None = Field(None, ge=0, le=1)

    device_prior_distinct_customers: int = Field(ge=0)
    card_prior_distinct_customers: int = Field(ge=0)
    ip_prior_distinct_customers: int = Field(ge=0)

    is_new_device_for_customer: int = Field(ge=0, le=1)
    is_new_card_for_customer: int = Field(ge=0, le=1)
    is_new_ip_for_customer: int = Field(ge=0, le=1)

    country_mismatch_prior: int = Field(ge=0, le=1)
    prior_confirmed_fraud_count: int = Field(ge=0)

    payment_method: str
    country: str


    @model_validator(mode="after")
    def prepare_features(self):
        self.country = self.country.upper()
        self.payment_method = self.payment_method.lower()
        if self.country not in {"IN", "US", "GB", "SG", "AU", "AE"}:
            raise ValueError("Unsupported country")
        if self.payment_method not in {"card", "upi", "netbanking", "wallet"}:
            raise ValueError("Unsupported payment method")
        prior = self.customer_txn_count_prior
        if not self.failed_attempts_10min <= self.velocity_count_10min <= self.velocity_count_1h <= prior:
            raise ValueError("Require failures ≤ 10-minute count ≤ hourly count ≤ prior transactions")
        if self.prior_confirmed_fraud_count > prior:
            raise ValueError("Confirmed fraud count exceeds prior transaction count")
        self.is_first_transaction = int(prior == 0)
        self.is_night = int(self.hour_of_day <= 5)
        self.is_weekend = int(self.day_of_week >= 5)
        if prior == 0:
            self.customer_avg_amount_prior = self.amount_to_avg_ratio = self.failed_ratio_30d = None
            self.is_new_device_for_customer = self.is_new_card_for_customer = self.is_new_ip_for_customer = 1
            self.country_mismatch_prior = 0
        else:
            if not self.customer_avg_amount_prior or self.customer_avg_amount_prior < 0:
                raise ValueError("Enter a positive historical average for a returning customer")
            self.amount_to_avg_ratio = self.amount / self.customer_avg_amount_prior
            if not isfinite(self.amount_to_avg_ratio):
                raise ValueError("Amount ratio is out of range")
        return self


class ScoreResponse(BaseModel):
    """Response schema for fraud scoring."""

    transaction_ref: str | None

    model: str

    risk_score: float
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