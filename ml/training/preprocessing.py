"""Preprocessing: imputation + encoding.

`build_preprocessor()` returns an sklearn `ColumnTransformer` that must
be `.fit()` on the TRAINING split only, then `.transform()`-ed on
validation/test/production data. Fitting on anything but train would leak
distributional information (e.g. a category seen only in test) backward
into what the model is allowed to have learned from.

Two variants exist because Logistic Regression needs scaled numeric
features to train well and to make its coefficients comparable, while
tree-based models (XGBoost) are invariant to monotonic feature scaling —
scaling them would be unnecessary and slightly wasteful, not incorrect.
"""

from __future__ import annotations

from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from ml.training.config import TrainingConfig


class ColumnFillImputer:
    """Fills specific columns with specific fixed values (not a
    train-set statistic like mean/median) — see `TrainingConfig` for why
    `amount_to_avg_ratio` etc. use documented fixed fills rather than an
    imputation strategy learned from data.

    Implements the minimal fit/transform interface needed to sit inside
    an sklearn ColumnTransformer/Pipeline.
    """

    def __init__(self, fill_values: dict):
        self.fill_values = fill_values

    def fit(self, X, y=None):
        return self

    def transform(self, X):
        X = X.copy()
        for col, value in self.fill_values.items():
            if col in X.columns:
                X[col] = X[col].astype(float).fillna(value)
        return X

    def get_params(self, deep=True):
        return {"fill_values": self.fill_values}

    def set_params(self, **params):
        for k, v in params.items():
            setattr(self, k, v)
        return self


def build_preprocessor(config: TrainingConfig, scale_numeric: bool) -> ColumnTransformer:
    fixed_fills = {
        "amount_to_avg_ratio": config.amount_to_avg_ratio_fill,
        "customer_avg_amount_prior": config.customer_avg_amount_prior_fill,
        "failed_ratio_30d": config.failed_ratio_30d_fill,
    }

    numeric_steps = [("fixed_fill", ColumnFillImputer(fixed_fills))]
    # Any remaining/unexpected NaNs (defensive — shouldn't occur given
    # the fixed fills above, but median-impute rather than silently
    # erroring if the feature set ever changes) fit on train only.
    numeric_steps.append(("median_fill", SimpleImputer(strategy="median")))
    if scale_numeric:
        numeric_steps.append(("scale", StandardScaler()))
    numeric_pipeline = Pipeline(numeric_steps)

    categorical_pipeline = Pipeline(
        [
            ("impute", SimpleImputer(strategy="most_frequent")),
            ("onehot", OneHotEncoder(handle_unknown="ignore")),
        ]
    )

    return ColumnTransformer(
        transformers=[
            ("numeric", numeric_pipeline, list(config.numeric_features)),
            ("categorical", categorical_pipeline, list(config.categorical_features)),
        ]
    )
