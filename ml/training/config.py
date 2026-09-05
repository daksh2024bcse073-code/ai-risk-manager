"""Configuration for the ML training pipeline (Phase 6).

Everything that shapes what gets trained — which columns are features,
how the time-aware split is sized, how missing values are filled, and
model hyperparameters — lives here rather than scattered through
`train.py`, so the whole pipeline is auditable and reproducible from one
place.
"""

from dataclasses import dataclass


@dataclass
class TrainingConfig:
    seed: int = 42

    # --- Modeling population ---
    # Chargebacks/fraud only apply to transactions that actually went
    # through. Failed/pending attempts are informative CONTEXT for
    # features (velocity, failed-attempt counts, ...) computed in Phase 4,
    # but including them as rows to classify would be a form of leakage:
    # our synthetic failed-attempt rows share their parent transaction's
    # label by construction (see data/DATASET_CARD.md), so a model could
    # trivially learn "status == failed" as a proxy for the label. Only
    # `status == "success"` rows are used as the modeling population.
    status_filter: str = "success"

    # --- Time-aware split ---
    # No shuffling: transactions are sorted by `occurred_at` and split by
    # position, so validation and test always come chronologically after
    # training — the same way a real deployment would only ever see past
    # data at decision time.
    train_fraction: float = 0.70
    val_fraction: float = 0.15
    # test_fraction is implicitly 1 - train_fraction - val_fraction

    # --- Feature columns ---
    numeric_features: tuple = (
        "amount",
        "hour_of_day",
        "day_of_week",
        "is_weekend",
        "is_night",
        "account_age_days",
        "customer_txn_count_prior",
        "customer_avg_amount_prior",
        "amount_to_avg_ratio",
        "is_first_transaction",
        "velocity_count_10min",
        "velocity_count_1h",
        "failed_attempts_10min",
        "failed_ratio_30d",
        "device_prior_distinct_customers",
        "card_prior_distinct_customers",
        "ip_prior_distinct_customers",
        "is_new_device_for_customer",
        "is_new_card_for_customer",
        "is_new_ip_for_customer",
        "country_mismatch_prior",
        "prior_confirmed_fraud_count",
    )
    categorical_features: tuple = ("payment_method", "country")

    target_column: str = "is_fraud"

    # --- Missing-value imputation (fit on train only, applied everywhere) ---
    # customer_avg_amount_prior / amount_to_avg_ratio are NaN exactly when
    # is_first_transaction is True (see data/FEATURE_CATALOG.md) — that
    # flag already tells the model "no history", so these get a fixed,
    # neutral fill rather than a train-set statistic.
    amount_to_avg_ratio_fill: float = 1.0       # "no deviation known yet"
    customer_avg_amount_prior_fill: float = 0.0
    # failed_ratio_30d is NaN when there's no prior activity in the
    # window at all — 0 is the natural "no failures observed" fill.
    failed_ratio_30d_fill: float = 0.0

    # --- Model hyperparameters ---
    logistic_regression_max_iter: int = 2000
    logistic_regression_C: float = 1.0

    # XGBoost hyperparameters. Chosen after checking the train/val
    # ROC-AUC gap directly (never against the held-out test set): the
    # more aggressive defaults one might reach for first (300 trees,
    # depth 5) badly overfit here — train ROC-AUC 0.99 vs. validation
    # 0.77 — because the training split only has ~944 fraud examples.
    # These shallower, more regularized settings bring train/val much
    # closer together (0.88 / 0.79) without touching the test set.
    xgboost_n_estimators: int = 100
    xgboost_max_depth: int = 3
    xgboost_learning_rate: float = 0.05
    xgboost_min_child_weight: float = 8.0
    xgboost_reg_lambda: float = 2.0
    xgboost_subsample: float = 0.7
    xgboost_colsample_bytree: float = 0.8

    # --- Output ---
    models_dir: str = "ml/models"
