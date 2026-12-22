"""Model loading utilities for the production inference pipeline."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import joblib

from ml.inference.config import InferenceConfig


class ModelLoader:
    """Loads trained models and their metadata from disk."""

    def __init__(self, config: InferenceConfig | None = None) -> None:
        self.config = config or InferenceConfig()

        self._models: dict[str, Any] = {}
        self._metadata: dict[str, dict] = {}

    def _paths_for_model(self, model_name: str) -> tuple[Path, Path]:
        """Return the model and metadata paths for a supported model."""

        versions = {
            "logistic_regression": self.config.logistic_regression_version,
            "xgboost": self.config.xgboost_version,
        }

        if model_name not in versions:
            raise ValueError(
                f"Unsupported model '{model_name}'. "
                f"Supported models: {list(versions.keys())}"
            )

        version = versions[model_name]

        model_path = self.config.models_dir / f"{model_name}_v{version}.joblib"
        metadata_path = self.config.models_dir / f"{model_name}_v{version}.json"

        return model_path, metadata_path

    def load(self, model_name: str) -> Any:
        """Load a trained model, using an in-memory cache when available."""

        if model_name in self._models:
            return self._models[model_name]

        model_path, metadata_path = self._paths_for_model(model_name)

        if not model_path.exists():
            raise FileNotFoundError(
                f"Model file not found: {model_path}"
            )

        if not metadata_path.exists():
            raise FileNotFoundError(
                f"Metadata file not found: {metadata_path}"
            )

        model = joblib.load(model_path)
        if model_name == "xgboost":
            # Avoid launching a full CPU thread pool per small web request.
            model.named_steps["model"].set_params(n_jobs=2)

        with open(metadata_path, "r", encoding="utf-8") as file:
            metadata = json.load(file)

        self._models[model_name] = model
        self._metadata[model_name] = metadata

        return model

    def get_metadata(self, model_name: str) -> dict:
        """Return metadata for a model, loading it first if necessary."""

        if model_name not in self._metadata:
            self.load(model_name)

        return self._metadata[model_name]

    def get_feature_columns(self, model_name: str) -> list[str]:
        """Return the exact feature columns expected by a model."""

        metadata = self.get_metadata(model_name)

        if "feature_columns" not in metadata:
            raise KeyError(
                f"Model metadata for '{model_name}' does not contain "
                "'feature_columns'."
            )

        return metadata["feature_columns"]

    def load_all(self) -> dict[str, Any]:
        """Load all supported production models."""

        return {
            "logistic_regression": self.load("logistic_regression"),
            "xgboost": self.load("xgboost"),
        }