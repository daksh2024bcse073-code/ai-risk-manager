"""Alert model.

An alert is raised for a transaction that crossed a risk threshold. It
carries its own status so merchants can work an investigation queue
(New -> Investigating -> Resolved / False Positive) independent of the
underlying risk score, which never changes after the fact.
"""

from datetime import datetime
from typing import TYPE_CHECKING, Optional

from sqlalchemy import DateTime, ForeignKey, String
from sqlalchemy import Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.db.base import Base
from app.models.enums import AlertStatus

if TYPE_CHECKING:
    from app.models.risk_assessment import RiskAssessment
    from app.models.transaction import Transaction


class Alert(Base):
    __tablename__ = "alerts"

    id: Mapped[int] = mapped_column(primary_key=True)

    transaction_id: Mapped[int] = mapped_column(
        ForeignKey("transactions.id", ondelete="CASCADE"), index=True
    )
    risk_assessment_id: Mapped[int] = mapped_column(
        ForeignKey("risk_assessments.id", ondelete="CASCADE")
    )

    status: Mapped[AlertStatus] = mapped_column(
        SAEnum(AlertStatus, name="alert_status_enum"), default=AlertStatus.NEW
    )

    # Short summary shown in the alerts list, e.g.
    # "Transaction TXN_10392 has a 94/100 risk score."
    summary: Mapped[str] = mapped_column(String(500))

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    resolved_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    transaction: Mapped["Transaction"] = relationship(back_populates="alerts")
    risk_assessment: Mapped["RiskAssessment"] = relationship()
