"""Model factories.

Two models, matching the product spec's "Baselines" + "Final Model"
requirement:

- **Logistic Regression** ("Baseline 2"): simple, interpretable linear
  model. Compared against the rule engine (Baseline 1, Phase 5) and the
  final model in Phase 7.
- **XGBoost** (final model): chosen over Random Forest for this dataset
  because it has native, well-understood imbalance handling
  (`scale_pos_weight`) and is generally strong on tabular data with mixed
  numeric/categorical features. Phase 7 will show the actual comparison
  numbers rather than assuming this choice is better — "do not blindly
  claim the complex model is better" per the product spec.

Both handle class imbalance explicitly rather than relying on the
model's default behavior, since fraud is rare (~1.5% of the modeling
population — see `data/DATASET_CARD.md`):

- Logistic Regression: `class_weight="balanced"` re-weights the loss
  inversely proportional to class frequency, computed from whatever data
  it's fit on (the training split only).
- XGBoost: `scale_pos_weight` is computed explicitly from the training
  split's actual class counts (not a library default), so it's visible
  and auditable rather than a hidden heuristic.
"""

from __future__ import annotations

from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from xgboost import XGBClassifier

from ml.training.config import TrainingConfig
from ml.training.preprocessing import build_preprocessor


def build_logistic_regression_pipeline(config: TrainingConfig) -> Pipeline:
    preprocessor = build_preprocessor(config, scale_numeric=True)
    model = LogisticRegression(
        max_iter=config.logistic_regression_max_iter,
        C=config.logistic_regression_C,
        class_weight="balanced",
        random_state=config.seed,
    )
    return Pipeline([("preprocess", preprocessor), ("model", model)])


def build_xgboost_pipeline(config: TrainingConfig, scale_pos_weight: float) -> Pipeline:
    preprocessor = build_preprocessor(config, scale_numeric=False)
    model = XGBClassifier(
        n_estimators=config.xgboost_n_estimators,
        max_depth=config.xgboost_max_depth,
        learning_rate=config.xgboost_learning_rate,
        min_child_weight=config.xgboost_min_child_weight,
        reg_lambda=config.xgboost_reg_lambda,
        subsample=config.xgboost_subsample,
        colsample_bytree=config.xgboost_colsample_bytree,
        scale_pos_weight=scale_pos_weight,
        eval_metric="aucpr",  # PR-AUC is the right default for imbalanced data
        random_state=config.seed,
        n_jobs=-1,
    )
    return Pipeline([("preprocess", preprocessor), ("model", model)])


def compute_scale_pos_weight(y_train) -> float:
    """neg/pos ratio from the TRAINING labels only — never from
    validation or test, which would leak class-balance information from
    data the model isn't supposed to have seen yet.
    """
    positives = int(y_train.sum())
    negatives = int(len(y_train) - positives)
    if positives == 0:
        return 1.0
    return negatives / positives
