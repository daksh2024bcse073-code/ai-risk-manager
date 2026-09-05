from app.core.config import Settings
from app.models.enums import RecommendedAction, RiskLevel
from app.services.risk_assessments import classify_risk_score, recommend_action


def test_classify_risk_score_uses_configured_thresholds():
    settings = Settings(
        risk_threshold_low=30, risk_threshold_medium=60, risk_threshold_high=80
    )

    assert classify_risk_score(0, settings) == RiskLevel.LOW
    assert classify_risk_score(29, settings) == RiskLevel.LOW
    assert classify_risk_score(30, settings) == RiskLevel.MEDIUM
    assert classify_risk_score(59, settings) == RiskLevel.MEDIUM
    assert classify_risk_score(60, settings) == RiskLevel.HIGH
    assert classify_risk_score(79, settings) == RiskLevel.HIGH
    assert classify_risk_score(80, settings) == RiskLevel.CRITICAL
    assert classify_risk_score(100, settings) == RiskLevel.CRITICAL


def test_classify_risk_score_respects_custom_thresholds():
    # A stricter merchant config: everything above 50 is already critical.
    settings = Settings(risk_threshold_low=10, risk_threshold_medium=25, risk_threshold_high=50)
    assert classify_risk_score(51, settings) == RiskLevel.CRITICAL
    assert classify_risk_score(49, settings) == RiskLevel.HIGH


def test_recommend_action_maps_each_risk_level():
    assert recommend_action(RiskLevel.LOW) == RecommendedAction.APPROVE
    assert recommend_action(RiskLevel.MEDIUM) == RecommendedAction.MONITOR
    assert recommend_action(RiskLevel.HIGH) == RecommendedAction.VERIFY
    assert recommend_action(RiskLevel.CRITICAL) == RecommendedAction.HOLD_FOR_REVIEW
