"""Risk-assessment service helpers.

Phase 2 doesn't have a real risk engine yet (that's Phase 5 rule engine /
Phase 8 ML). This module exists so seed data and future phases share one
place that turns a raw `risk_score` into a `RiskLevel` + recommended
action, using the *configurable* thresholds from settings rather than
hardcoding cutoffs in multiple places.
"""

from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.models.alert import Alert
from app.models.enums import AlertStatus, RecommendedAction, RiskLevel
from app.models.risk_assessment import RiskAssessment
from app.models.transaction import Transaction


def classify_risk_score(score: float, settings: Settings | None = None) -> RiskLevel:
    settings = settings or get_settings()
    if score < settings.risk_threshold_low:
        return RiskLevel.LOW
    if score < settings.risk_threshold_medium:
        return RiskLevel.MEDIUM
    if score < settings.risk_threshold_high:
        return RiskLevel.HIGH
    return RiskLevel.CRITICAL


def recommend_action(risk_level: RiskLevel) -> RecommendedAction:
    return {
        RiskLevel.LOW: RecommendedAction.APPROVE,
        RiskLevel.MEDIUM: RecommendedAction.MONITOR,
        RiskLevel.HIGH: RecommendedAction.VERIFY,
        RiskLevel.CRITICAL: RecommendedAction.HOLD_FOR_REVIEW,
    }[risk_level]


def create_risk_assessment(
    db: Session,
    transaction: Transaction,
    risk_score: float,
    reasons: list[str],
    model_version: str = "rule_engine_v1",
    raise_alert_threshold: RiskLevel = RiskLevel.HIGH,
) -> RiskAssessment:
    """Create a risk assessment for a transaction and, if the risk level is
    at or above `raise_alert_threshold`, an accompanying alert.
    """
    settings = get_settings()
    risk_level = classify_risk_score(risk_score, settings)
    action = recommend_action(risk_level)

    assessment = RiskAssessment(
        transaction_id=transaction.id,
        risk_score=risk_score,
        risk_level=risk_level,
        recommended_action=action,
        reasons=reasons,
        model_version=model_version,
    )
    db.add(assessment)
    db.flush()  # populate assessment.id without committing

    severity_order = [RiskLevel.LOW, RiskLevel.MEDIUM, RiskLevel.HIGH, RiskLevel.CRITICAL]
    if severity_order.index(risk_level) >= severity_order.index(raise_alert_threshold):
        summary = (
            f"Transaction {transaction.transaction_ref} has a "
            f"{risk_score:.0f}/100 risk score."
        )
        alert = Alert(
            transaction_id=transaction.id,
            risk_assessment_id=assessment.id,
            status=AlertStatus.NEW,
            summary=summary,
        )
        db.add(alert)

    return assessment
