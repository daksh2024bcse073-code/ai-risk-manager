"""Rule-based risk engine (Phase 5, "Baseline 1").

`RuleBasedRiskEngine.assess()` scores a single transaction (as a feature
row from `ml/features/pipeline.py`); `.assess_batch()` scores a whole
DataFrame at once for evaluation (Phase 7) and comparison against the ML
models.

The engine itself is intentionally simple: run every rule, sum the
points from the ones that fire, cap at 100, classify into a risk level,
map to a recommended action. All the actual judgment calls (thresholds,
weights) live in `RuleEngineConfig`; this module just wires them
together.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Mapping

import pandas as pd

from ml.rule_engine.config import RuleEngineConfig
from ml.rule_engine.rules import ALL_RULES, RuleResult

RISK_LEVELS = ("low", "medium", "high", "critical")
RECOMMENDED_ACTIONS = {
    "low": "approve",
    "medium": "monitor",
    "high": "verify",
    "critical": "hold_for_review",
}


@dataclass
class RiskAssessment:
    risk_score: float
    risk_level: str
    recommended_action: str
    reasons: list[str] = field(default_factory=list)
    triggered_rules: list[RuleResult] = field(default_factory=list)


class RuleBasedRiskEngine:
    def __init__(self, config: RuleEngineConfig | None = None):
        self.config = config or RuleEngineConfig()

    def classify_risk_level(self, score: float) -> str:
        config = self.config
        if score < config.risk_threshold_low:
            return "low"
        if score < config.risk_threshold_medium:
            return "medium"
        if score < config.risk_threshold_high:
            return "high"
        return "critical"

    def assess(self, row: Mapping) -> RiskAssessment:
        config = self.config
        triggered: list[RuleResult] = []
        for rule_fn in ALL_RULES:
            result = rule_fn(row, config)
            if result is not None:
                triggered.append(result)

        raw_score = sum(r.points for r in triggered)
        score = min(raw_score, config.score_cap)
        risk_level = self.classify_risk_level(score)
        action = RECOMMENDED_ACTIONS[risk_level]
        reasons = [r.reason for r in triggered]

        return RiskAssessment(
            risk_score=round(score, 2),
            risk_level=risk_level,
            recommended_action=action,
            reasons=reasons,
            triggered_rules=triggered,
        )

    def assess_batch(self, features: pd.DataFrame) -> pd.DataFrame:
        """Score every row in a feature DataFrame. Returns a new
        DataFrame with `transaction_ref` plus the assessment columns, for
        joining back or for direct use in Phase 7's evaluation.
        """
        records = []
        for row in features.to_dict(orient="records"):
            assessment = self.assess(row)
            records.append(
                {
                    "transaction_ref": row.get("transaction_ref"),
                    "risk_score": assessment.risk_score,
                    "risk_level": assessment.risk_level,
                    "recommended_action": assessment.recommended_action,
                    "reasons": " | ".join(assessment.reasons),
                    "num_rules_triggered": len(assessment.triggered_rules),
                }
            )
        return pd.DataFrame.from_records(records)
