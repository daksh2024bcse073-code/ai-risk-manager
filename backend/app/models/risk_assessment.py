"""RiskAssessment model.

One risk assessment per transaction: the 0-100 score, its risk tier, the
human-readable reasons behind it, and the recommended action. In Phase 2
this is populated by seed data / manual CRUD; from Phase 8 onward it will
be populated by the real risk engine.
"""

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import JSON, DateTime, Float, ForeignKey, String
from sqlalchemy import Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.db.base import Base
from app.models.enums import RecommendedAction, RiskLevel

if TYPE_CHECKING:
    from app.models.transaction import Transaction


class RiskAssessment(Base):
    __tablename__ = "risk_assessments"

    id: Mapped[int] = mapped_column(primary_key=True)

    transaction_id: Mapped[int] = mapped_column(
        ForeignKey("transactions.id", ondelete="CASCADE"),
        unique=True,
        index=True,
    )

    risk_score: Mapped[float] = mapped_column(Float)  # 0-100
    risk_level: Mapped[RiskLevel] = mapped_column(
        SAEnum(RiskLevel, name="risk_level_enum")
    )
    recommended_action: Mapped[RecommendedAction] = mapped_column(
        SAEnum(RecommendedAction, name="recommended_action_enum")
    )

    # Human-readable reasons, e.g.
    # ["Transaction amount is 4.8x customer's historical average", ...]
    reasons: Mapped[list[str]] = mapped_column(JSON, default=list)

    # Which model produced this score, e.g. "rule_engine_v1" or "xgboost_v3".
    # Free-text for now; formalized against `model_versions` in Phase 6.
    model_version: Mapped[str] = mapped_column(String(64), default="rule_engine_v1")

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    transaction: Mapped["Transaction"] = relationship(
        back_populates="risk_assessment"
    )
