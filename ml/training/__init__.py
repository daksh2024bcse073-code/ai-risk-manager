"""ML training pipeline — Phase 6.

Time-aware train/validation/test split, leakage-conscious preprocessing,
and two trained + persisted models: Logistic Regression ("Baseline 2")
and XGBoost (the final model). Formal evaluation against the held-out
test set and the rule engine (Baseline 1) happens in Phase 7 — this
package only trains and saves.
"""

from ml.training.config import TrainingConfig
from ml.training.splitting import DataSplit, time_aware_split

__all__ = ["TrainingConfig", "DataSplit", "time_aware_split"]
