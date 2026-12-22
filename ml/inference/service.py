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

from ml.inference.calibration import calibrate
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

        return self.score_batch(transaction_features).to_dict("records")[0]

    def score_batch(self, transaction_features: pd.DataFrame) -> pd.DataFrame:
        """Keep the decision policy on its original class-weighted score scale."""
        name = self.config.primary_model
        scores = self.scorer.score(transaction_features, name)
        params = self.loader.get_metadata(name)["calibration"]
        decisions = [self.decision_engine.decide(score) for score in scores]
        refs = transaction_features.get("transaction_ref", [None] * len(scores))
        return pd.DataFrame({
            "transaction_ref": [None if pd.isna(ref) else ref for ref in refs],
            "model": name,
            "risk_score": scores.to_numpy(dtype=float),
            "fraud_probability": calibrate(scores, params),
            "action": [d.action for d in decisions],
            "risk_level": [d.risk_level for d in decisions],
            "threshold_used": [d.threshold_used for d in decisions],
            "reason": [d.reason for d in decisions],
        })
