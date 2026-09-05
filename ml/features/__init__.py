"""Leakage-free feature engineering pipeline.

Turns Phase 3's raw transaction log into a feature table for the risk
engine (Phase 5) and ML model (Phase 6+). See `pipeline.py` for the
leakage-avoidance strategy and `data/FEATURE_CATALOG.md` for the full
list of engineered features.
"""

from ml.features.config import FeatureConfig
from ml.features.pipeline import FeaturePipeline

__all__ = ["FeatureConfig", "FeaturePipeline"]
