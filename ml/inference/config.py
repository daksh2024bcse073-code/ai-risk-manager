"""Configuration for the Phase 8 production inference pipeline."""

from dataclasses import dataclass
from pathlib import Path


@dataclass
class InferenceConfig:
    """Central configuration for model inference and risk decisions."""

    # Repository paths
    repo_root: Path = Path(__file__).resolve().parents[2]
    models_dir: Path | None = None
    evaluation_dir: Path | None = None

    # Model versions selected for production inference
    logistic_regression_version: int = 2
    xgboost_version: int = 2

    # Thresholds selected during Phase 7 using validation data
    rule_engine_threshold: float = 0.60
    logistic_regression_threshold: float = 0.95
    xgboost_threshold: float = 0.91

    # Primary production model
    primary_model: str = "xgboost"

    def __post_init__(self) -> None:
        """Resolve project paths after initialization."""

        if self.models_dir is None:
            self.models_dir = self.repo_root / "ml" / "models"

        if self.evaluation_dir is None:
            self.evaluation_dir = self.repo_root / "data" / "evaluation"