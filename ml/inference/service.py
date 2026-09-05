"""Production inference service for fraud-risk scoring.

This module connects:

ModelLoader
    ↓
ModelScorer
    ↓
DecisionEngine

It provides a single interface for scoring one transaction or a batch
of transactions.
"""

from __future__ import annotations

import pandas as pd

from ml.inference.config import InferenceConfig
from ml.inference.decision import DecisionEngine
from ml.inference.model_loader import ModelLoader
from ml.inference.scorer import ModelScorer


class InferenceService:
    """Complete production inference pipeline."""

    def __init__(
        self,
        config: InferenceConfig | None = None,
    ) -> None:
        """Initialize the complete inference pipeline."""

        self.config = config or InferenceConfig()

        # Create one shared model loader.
        self.loader = ModelLoader(self.config)

        # Create model scorer using the shared loader.
        self.scorer = ModelScorer(self.loader)

        # Create business decision engine.
        self.decision_engine = DecisionEngine(self.config)

    def score_transaction(
        self,
        transaction_features: pd.DataFrame,
    ) -> dict:
        """Score a single transaction.

        Parameters
        ----------
        transaction_features:
            A DataFrame containing exactly one transaction with all
            required engineered features.

        Returns
        -------
        dict
            Complete inference result including:
            - transaction_ref
            - model name
            - fraud probability
            - action
            - risk level
            - reason
        """

        if len(transaction_features) != 1:
            raise ValueError(
                "score_transaction expects exactly one transaction."
            )

        # Use the configured primary production model.
        model_name = self.config.primary_model

        # Generate fraud probability.
        probability_series = self.scorer.score(
            transaction_features,
            model_name,
        )

        probability = float(probability_series.iloc[0])

        # Convert probability into business decision.
        decision = self.decision_engine.decide(probability)

        # Get transaction ID if available.
        transaction_ref = None

        if "transaction_ref" in transaction_features.columns:
            transaction_ref = transaction_features[
                "transaction_ref"
            ].iloc[0]

        return {
            "transaction_ref": transaction_ref,
            "model": model_name,
            "fraud_probability": round(probability, 6),
            "action": decision.action,
            "risk_level": decision.risk_level,
            "threshold_used": decision.threshold_used,
            "reason": decision.reason,
        }

    def score_batch(
        self,
        transaction_features: pd.DataFrame,
    ) -> pd.DataFrame:
        """Score multiple transactions.

        Parameters
        ----------
        transaction_features:
            DataFrame containing multiple transactions.

        Returns
        -------
        pd.DataFrame
            Original transaction references plus fraud probability and
            business decision.
        """

        model_name = self.config.primary_model

        probabilities = self.scorer.score(
            transaction_features,
            model_name,
        )

        results = pd.DataFrame()

        # Preserve transaction reference if available.
        if "transaction_ref" in transaction_features.columns:
            results["transaction_ref"] = transaction_features[
                "transaction_ref"
            ].values

        results["model"] = model_name
        results["fraud_probability"] = probabilities.values

        # Apply the decision engine to every probability.
        decisions = [
            self.decision_engine.decide(probability)
            for probability in probabilities
        ]

        results["action"] = [
            decision.action
            for decision in decisions
        ]

        results["risk_level"] = [
            decision.risk_level
            for decision in decisions
        ]

        results["threshold_used"] = [
            decision.threshold_used
            for decision in decisions
        ]

        results["reason"] = [
            decision.reason
            for decision in decisions
        ]

        return results