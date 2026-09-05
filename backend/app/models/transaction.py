"""Transaction model.

The raw transaction record. This is intentionally close to what a real
payment gateway would emit — amount, timestamp, payment method, and
synthetic identifiers for card/device/IP — so the feature-engineering
pipeline (Phase 4) has realistic raw material to work with.

Only synthetic identifiers are stored for card/device/IP (see security
rules) — never raw card numbers or full IP addresses.
"""

from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING, Optional

from sqlalchemy import DateTime, ForeignKey, Numeric, String
from sqlalchemy import Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.db.base import Base
from app.models.enums import PaymentMethod, TransactionStatus

if TYPE_CHECKING:
    from app.models.alert import Alert
    from app.models.customer import Customer
    from app.models.risk_assessment import RiskAssessment


class Transaction(Base):
    __tablename__ = "transactions"

    id: Mapped[int] = mapped_column(primary_key=True)

    # Merchant-facing identifier, e.g. "TXN_10392".
    transaction_ref: Mapped[str] = mapped_column(
        String(64), unique=True, index=True
    )

    customer_id: Mapped[int] = mapped_column(
        ForeignKey("customers.id", ondelete="CASCADE"), index=True
    )

    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    currency: Mapped[str] = mapped_column(String(3), default="INR")

    payment_method: Mapped[PaymentMethod] = mapped_column(
        SAEnum(PaymentMethod, name="payment_method_enum")
    )
    status: Mapped[TransactionStatus] = mapped_column(
        SAEnum(TransactionStatus, name="transaction_status_enum")
    )

    # Synthetic identifiers used for velocity / reuse features and
    # fraud-ring detection (Phase 4 & Phase 9). Never real PII.
    card_ref: Mapped[str] = mapped_column(String(64), index=True)
    device_ref: Mapped[str] = mapped_column(String(64), index=True)
    ip_ref: Mapped[str] = mapped_column(String(64), index=True)
    country: Mapped[str] = mapped_column(String(2))  # ISO 3166-1 alpha-2

    occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    customer: Mapped["Customer"] = relationship(back_populates="transactions")
    risk_assessment: Mapped[Optional["RiskAssessment"]] = relationship(
        back_populates="transaction", uselist=False, cascade="all, delete-orphan"
    )
    alerts: Mapped[list["Alert"]] = relationship(
        back_populates="transaction", cascade="all, delete-orphan"
    )
