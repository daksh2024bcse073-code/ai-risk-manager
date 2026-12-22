"""Business decision logic for fraud-risk inference.

This module converts fraud probabilities into actionable decisions.

Possible decisions:
- APPROVE: Low fraud risk.
- REVIEW: Medium/high risk requiring manual investigation.
- BLOCK: Very high fraud risk.
"""

from __future__ import annotations

from dataclasses import dataclass

from ml.inference.config import InferenceConfig


@dataclass
class RiskDecision:
    """Represents the final fraud-risk decision for a transaction."""

    action: str
    risk_level: str
    fraud_probability: float
    threshold_used: float
    reason: str


class DecisionEngine:
    """Convert model fraud probabilities into business actions."""

    def __init__(
        self,
        config: InferenceConfig | None = None,
    ) -> None:
        self.config = config or InferenceConfig()

        # Primary model threshold selected during Phase 7 evaluation.
        self.block_threshold = (self.config.logistic_regression_threshold
                                if self.config.primary_model == "logistic_regression"
                                else self.config.xgboost_threshold)

        # Transactions above this level but below the block threshold
        # are sent for manual review.
        self.review_threshold = self.config.rule_engine_threshold

    def decide(
        self,
        fraud_probability: float,
    ) -> RiskDecision:
        """Convert a fraud probability into a business decision."""

        probability = float(fraud_probability)

        if not 0.0 <= probability <= 1.0:
            raise ValueError(
                "Fraud probability must be between 0 and 1."
            )

        # Very high risk.
        if probability >= self.block_threshold:
            return RiskDecision(
                action="BLOCK",
                risk_level="CRITICAL",
                fraud_probability=probability,
                threshold_used=self.block_threshold,
                reason=(
                    "Risk score meets or exceeds the production "
                    "block threshold."
                ),
            )

        # Suspicious transaction requiring investigation.
        if probability >= self.review_threshold:
            return RiskDecision(
                action="REVIEW",
                risk_level="HIGH",
                fraud_probability=probability,
                threshold_used=self.review_threshold,
                reason=(
                    "Risk score meets or exceeds the manual review "
                    "threshold."
                ),
            )

        # Low-risk transaction.
        return RiskDecision(
            action="APPROVE",
            risk_level="LOW",
            fraud_probability=probability,
            threshold_used=self.review_threshold,
            reason=(
                "Risk score is below the manual review "
                "threshold."
            ),
        )