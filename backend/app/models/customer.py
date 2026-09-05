"""Customer model.

Represents a merchant's end-customer. Only synthetic identifiers are
stored (no real PII) — see project security rules.
"""

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Date, DateTime, String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.transaction import Transaction


class Customer(Base):
    __tablename__ = "customers"

    id: Mapped[int] = mapped_column(primary_key=True)

    # Synthetic, merchant-facing identifier, e.g. "CUST_00042".
    customer_ref: Mapped[str] = mapped_column(
        String(64), unique=True, index=True
    )

    # Minimal, non-sensitive profile fields used as risk-engine inputs.
    signup_date: Mapped[datetime] = mapped_column(Date)
    country: Mapped[str] = mapped_column(String(2))  # ISO 3166-1 alpha-2

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    transactions: Mapped[list["Transaction"]] = relationship(
        back_populates="customer", cascade="all, delete-orphan"
    )
