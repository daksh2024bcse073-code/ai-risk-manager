"""Pydantic schemas for RiskAssessment.

There is no `RiskAssessmentCreate` exposed over the public API — risk
assessments are written by the risk engine (rule-based in Phase 5, ML in
Phase 8), not created directly by API consumers. An internal creation
helper lives in `app/services/risk_assessments.py` and is used by seed
scripts and, later, the risk engine.
"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.enums import RecommendedAction, RiskLevel


class RiskAssessmentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True, protected_namespaces=())

    id: int
    transaction_id: int
    risk_score: float
    risk_level: RiskLevel
    recommended_action: RecommendedAction
    reasons: list[str]
    model_version: str
    created_at: datetime
