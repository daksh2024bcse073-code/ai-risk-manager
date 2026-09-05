"""Rule-based risk engine — Phase 5's transparent "Baseline 1".

Scores a transaction's engineered features (from `ml.features`) into a
0-100 risk score, a Low/Medium/High/Critical risk level, a recommended
action, and plain-English reasons — with every threshold and weight
configurable via `RuleEngineConfig`.
"""

from ml.rule_engine.config import RuleEngineConfig
from ml.rule_engine.engine import RiskAssessment, RuleBasedRiskEngine

__all__ = ["RuleEngineConfig", "RiskAssessment", "RuleBasedRiskEngine"]
