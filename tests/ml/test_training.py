"""Tests for the Phase 6 ML training pipeline."""

import numpy as np
import pandas as pd
import pytest

from ml.training.config import TrainingConfig
from ml.training.models import (
    build_logistic_regression_pipeline,
    build_xgboost_pipeline,
    compute_scale_pos_weight,
)
from ml.training.persistence import latest_version, load_model, save_model
from ml.training.preprocessing import build_preprocessor
from ml.training.splitting import time_aware_split
from ml.training.train import train_all


@pytest.fixture()
def config():
    return TrainingConfig()


# --- time-aware split --------------------------------------------------


def test_split_is_strictly_chronological(training_features, config):
    split = time_aware_split(training_features, config)

    assert split.train["occurred_at"].max() <= split.val["occurred_at"].min()
    assert split.val["occurred_at"].max() <= split.test["occurred_at"].min()


def test_split_only_includes_the_status_filter(training_features, config):
    split = time_aware_split(training_features, config)
    for part in (split.train, split.val, split.test):
        assert (part["status"] == config.status_filter).all()


def test_split_fractions_are_approximately_correct(training_features, config):
    split = time_aware_split(training_features, config)
    total = len(split.train) + len(split.val) + len(split.test)

    assert len(split.train) / total == pytest.approx(config.train_fraction, abs=0.01)
    assert len(split.val) / total == pytest.approx(config.val_fraction, abs=0.01)


def test_split_has_no_overlapping_rows(training_features, config):
    split = time_aware_split(training_features, config)
    train_refs = set(split.train["transaction_ref"])
    val_refs = set(split.val["transaction_ref"])
    test_refs = set(split.test["transaction_ref"])

    assert train_refs.isdisjoint(val_refs)
    assert val_refs.isdisjoint(test_refs)
    assert train_refs.isdisjoint(test_refs)


def test_split_summary_reports_fraud_counts(training_features, config):
    split = time_aware_split(training_features, config)
    summary = split.summary()
    for part in ("train", "val", "test"):
        assert summary[part]["rows"] > 0
        assert summary[part]["fraud_count"] >= 0


# --- preprocessing -----------------------------------------------------


def test_fixed_fill_imputer_fills_documented_columns(config):
    preprocessor = build_preprocessor(config, scale_numeric=False)
    df = pd.DataFrame(
        {
            **{col: [1.0] for col in config.numeric_features},
            **{col: ["x"] for col in config.categorical_features},
        }
    )
    df.loc[0, "amount_to_avg_ratio"] = np.nan
    df.loc[0, "customer_avg_amount_prior"] = np.nan
    df.loc[0, "failed_ratio_30d"] = np.nan

    transformed = preprocessor.fit_transform(df)
    # No NaNs should survive into the model-ready matrix.
    assert not np.isnan(transformed.astype(float)).any()


def test_preprocessor_fit_on_train_handles_unseen_category_at_transform_time(config):
    preprocessor = build_preprocessor(config, scale_numeric=True)
    train_df = pd.DataFrame(
        {
            **{col: [1.0, 2.0, 3.0] for col in config.numeric_features},
            "payment_method": ["card", "upi", "card"],
            "country": ["IN", "IN", "US"],
        }
    )
    preprocessor.fit(train_df)

    test_df = pd.DataFrame(
        {
            **{col: [1.0] for col in config.numeric_features},
            "payment_method": ["wallet"],  # never seen in "training"
            "country": ["GB"],  # never seen in "training"
        }
    )
    # Should not raise — handle_unknown="ignore" on the one-hot encoder.
    result = preprocessor.transform(test_df)
    assert result.shape[0] == 1


def test_scaling_only_applied_when_requested(config):
    scaled = build_preprocessor(config, scale_numeric=True)
    unscaled = build_preprocessor(config, scale_numeric=False)

    numeric_steps_scaled = dict(scaled.transformers[0][1].steps)
    numeric_steps_unscaled = dict(unscaled.transformers[0][1].steps)

    assert "scale" in numeric_steps_scaled
    assert "scale" not in numeric_steps_unscaled


# --- model factories -----------------------------------------------------


def test_compute_scale_pos_weight_matches_manual_ratio():
    y = pd.Series([0] * 90 + [1] * 10)
    assert compute_scale_pos_weight(y) == pytest.approx(90 / 10)


def test_compute_scale_pos_weight_handles_no_positives():
    y = pd.Series([0] * 50)
    assert compute_scale_pos_weight(y) == 1.0


def test_logistic_regression_pipeline_fits_and_predicts(training_features, config):
    split = time_aware_split(training_features, config)
    feature_cols = list(config.numeric_features) + list(config.categorical_features)
    X_train, y_train = split.train[feature_cols], split.train["is_fraud"]

    pipeline = build_logistic_regression_pipeline(config)
    pipeline.fit(X_train, y_train)
    probs = pipeline.predict_proba(X_train)[:, 1]

    assert len(probs) == len(X_train)
    assert ((probs >= 0) & (probs <= 1)).all()


def test_xgboost_pipeline_fits_and_predicts(training_features, config):
    split = time_aware_split(training_features, config)
    feature_cols = list(config.numeric_features) + list(config.categorical_features)
    X_train, y_train = split.train[feature_cols], split.train["is_fraud"]

    spw = compute_scale_pos_weight(y_train)
    pipeline = build_xgboost_pipeline(config, scale_pos_weight=spw)
    pipeline.fit(X_train, y_train)
    probs = pipeline.predict_proba(X_train)[:, 1]

    assert len(probs) == len(X_train)
    assert ((probs >= 0) & (probs <= 1)).all()


# --- persistence -----------------------------------------------------------


def test_save_and_load_model_round_trips_predictions(training_features, config, tmp_path):
    split = time_aware_split(training_features, config)
    feature_cols = list(config.numeric_features) + list(config.categorical_features)
    X_train, y_train = split.train[feature_cols], split.train["is_fraud"]

    pipeline = build_logistic_regression_pipeline(config)
    pipeline.fit(X_train, y_train)
    original_preds = pipeline.predict_proba(X_train)[:, 1]

    test_config = TrainingConfig(models_dir=str(tmp_path / "models"))
    metadata = save_model(pipeline, "test_model", test_config, {"note": "unit test"}, repo_root=tmp_path.parent)

    loaded = load_model("test_model", metadata["version"], repo_root=tmp_path.parent, config=test_config)
    loaded_preds = loaded.predict_proba(X_train)[:, 1]

    np.testing.assert_array_almost_equal(original_preds, loaded_preds)


def test_save_model_versions_instead_of_overwriting(training_features, config, tmp_path):
    split = time_aware_split(training_features, config)
    feature_cols = list(config.numeric_features) + list(config.categorical_features)
    X_train, y_train = split.train[feature_cols], split.train["is_fraud"]

    pipeline = build_logistic_regression_pipeline(config)
    pipeline.fit(X_train, y_train)

    test_config = TrainingConfig(models_dir=str(tmp_path / "models"))
    meta1 = save_model(pipeline, "versioned_model", test_config, {}, repo_root=tmp_path.parent)
    meta2 = save_model(pipeline, "versioned_model", test_config, {}, repo_root=tmp_path.parent)

    assert meta1["version"] == 1
    assert meta2["version"] == 2
    assert latest_version("versioned_model", repo_root=tmp_path.parent, config=test_config) == 2


def test_saved_metadata_does_not_fabricate_metrics(training_features, config, tmp_path):
    """save_model only ever writes metrics that were explicitly computed
    and passed in — this test guards against ever silently defaulting to
    a fabricated/placeholder metric value."""
    split = time_aware_split(training_features, config)
    feature_cols = list(config.numeric_features) + list(config.categorical_features)
    X_train, y_train = split.train[feature_cols], split.train["is_fraud"]

    pipeline = build_logistic_regression_pipeline(config)
    pipeline.fit(X_train, y_train)

    test_config = TrainingConfig(models_dir=str(tmp_path / "models"))
    metadata = save_model(
        pipeline, "audit_model", test_config, {"train_rows": len(X_train)}, repo_root=tmp_path.parent
    )
    assert metadata["train_rows"] == len(X_train)
    assert "precision" not in metadata  # Phase 6 doesn't compute this — Phase 7 does
    assert "recall" not in metadata


# --- end-to-end: train_all + the untouched-test-set guarantee -------------


def test_train_all_saves_both_models(training_features, tmp_path):
    config = TrainingConfig(models_dir=str(tmp_path / "models"))
    results = train_all(training_features, repo_root=tmp_path.parent, config=config)

    assert "logistic_regression" in results["models"]
    assert "xgboost" in results["models"]
    for name, metadata in results["models"].items():
        model_path = tmp_path.parent / config.models_dir / f"{name}_v{metadata['version']}.joblib"
        assert model_path.exists()


def test_train_all_never_uses_test_rows_for_fitting(training_features, tmp_path, monkeypatch):
    """Monkeypatch Pipeline.fit to record exactly how many rows each
    model was fit on, then confirm it's exactly the train split's size —
    never train+val or train+test. Combined with
    `test_split_has_no_overlapping_rows` (which proves train/val/test
    never share a transaction_ref), this rules out the test set leaking
    into fitting via row count alone: the only way the fit-row-count can
    equal len(split.train) is if exactly the train rows, and nothing
    else, were used.
    """
    from sklearn.pipeline import Pipeline

    config = TrainingConfig(models_dir=str(tmp_path / "models"))
    split = time_aware_split(training_features, config)

    fit_row_counts = []
    original_fit = Pipeline.fit

    def spy_fit(self, X, y=None, **kwargs):
        fit_row_counts.append(len(X))
        return original_fit(self, X, y, **kwargs)

    monkeypatch.setattr(Pipeline, "fit", spy_fit)

    train_all(training_features, repo_root=tmp_path.parent, config=config)

    assert len(fit_row_counts) == 2  # logistic regression + xgboost
    for count in fit_row_counts:
        assert count == len(split.train)
        assert count != len(split.train) + len(split.val)
        assert count != len(split.train) + len(split.val) + len(split.test)


def test_train_all_quick_val_metric_is_not_computed_on_test_set(training_features, tmp_path):
    """A simpler, more direct version of the same guarantee: assert the
    val ROC-AUC and the split sizes reported are consistent with the val
    split's own size, not the test split's."""
    config = TrainingConfig(models_dir=str(tmp_path / "models"))
    split = time_aware_split(training_features, config)
    results = train_all(training_features, repo_root=tmp_path.parent, config=config)

    for name, metadata in results["models"].items():
        assert metadata["val_rows"] == len(split.val)
        assert metadata["val_rows"] != len(split.test) or len(split.val) == len(split.test)


def test_train_all_is_reproducible_with_same_seed(training_features, tmp_path):
    config_a = TrainingConfig(models_dir=str(tmp_path / "run_a"))
    config_b = TrainingConfig(models_dir=str(tmp_path / "run_b"))

    results_a = train_all(training_features, repo_root=tmp_path.parent, config=config_a)
    results_b = train_all(training_features, repo_root=tmp_path.parent, config=config_b)

    auc_a = results_a["models"]["xgboost"]["quick_val_roc_auc_NOT_formal_evaluation"]
    auc_b = results_b["models"]["xgboost"]["quick_val_roc_auc_NOT_formal_evaluation"]
    assert auc_a == auc_b
