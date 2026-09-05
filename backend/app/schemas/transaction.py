"""Pydantic schemas for Transaction CRUD."""

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import PaymentMethod, TransactionStatus
from app.schemas.risk_assessment import RiskAssessmentRead


class TransactionCreate(BaseModel):
    transaction_ref: str = Field(..., max_length=64, examples=["TXN_10392"])
    customer_id: int
    amount: Decimal = Field(..., gt=0)
    currency: str = Field(default="INR", min_length=3, max_length=3)
    payment_method: PaymentMethod
    status: TransactionStatus
    card_ref: str = Field(..., max_length=64)
    device_ref: str = Field(..., max_length=64)
    ip_ref: str = Field(..., max_length=64)
    country: str = Field(..., min_length=2, max_length=2)
    occurred_at: datetime


class TransactionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    transaction_ref: str
    customer_id: int
    amount: Decimal
    currency: str
    payment_method: PaymentMethod
    status: TransactionStatus
    card_ref: str
    device_ref: str
    ip_ref: str
    country: str
    occurred_at: datetime
    created_at: datetime


class TransactionDetail(TransactionRead):
    """Extended view used by the transaction detail page (Phase 10)."""

    risk_assessment: RiskAssessmentRead | None = None
