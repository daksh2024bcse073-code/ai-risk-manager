"""Model scoring utilities for production inference.

This module takes engineered transaction features and uses the trained
machine learning models to generate fraud probabilities.

The scorer is responsible only for probability prediction.
Business decisions such as APPROVE, REVIEW, and BLOCK are handled
separately by the decision engine.
"""

from __future__ import annotations

import pandas as pd

from ml.inference.model_loader import ModelLoader


class ModelScorer:
    """Generate fraud probabilities using trained models."""

    def __init__(self, loader: ModelLoader | None = None) -> None:
        """Initialize the scorer."""

        self.loader = loader or ModelLoader()

        # Load both production models into memory.
        self.loader.load_all()

    def score(
        self,
        features: pd.DataFrame,
        model_name: str,
    ) -> pd.Series:
        """Generate fraud probabilities using one model.

        Parameters
        ----------
        features:
            DataFrame containing engineered transaction features.

        model_name:
            Name of the model to use:
            - logistic_regression
            - xgboost

        Returns
        -------
        pd.Series
            Fraud probability for each transaction.
        """

        # Load the requested model.
        model = self.loader.load(model_name)

        # Get the exact feature columns used during training.
        feature_columns = self.loader.get_feature_columns(model_name)

        # Check that all required features are available.
        missing_columns = [
            column
            for column in feature_columns
            if column not in features.columns
        ]

        if missing_columns:
            raise ValueError(
                f"Missing required features for {model_name}: "
                f"{missing_columns}"
            )

        # Keep only the columns expected by the model.
        model_input = features[feature_columns].copy()

        # predict_proba returns:
        # [:, 0] -> probability of non-fraud
        # [:, 1] -> probability of fraud
        probabilities = model.predict_proba(model_input)[:, 1]

        return pd.Series(
            probabilities,
            index=features.index,
            name=f"{model_name}_fraud_probability",
        )

    def score_all(
        self,
        features: pd.DataFrame,
    ) -> pd.DataFrame:
        """Generate fraud probabilities from all production models."""

        results = pd.DataFrame(index=features.index)

        model_names = [
            "logistic_regression",
            "xgboost",
        ]

        for model_name in model_names:
            results[f"{model_name}_fraud_probability"] = self.score(
                features,
                model_name,
            )

        return results