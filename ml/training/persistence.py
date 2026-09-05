"""Model persistence.

Saves a fitted sklearn Pipeline (preprocessing + model together, so
there's no risk of a saved model being paired with the wrong
preprocessor later) plus a metadata JSON file with everything needed to
audit how it was trained: feature list, row counts per split, imputation
values, hyperparameters, and a timestamp.

Filenames are versioned (`{name}_v{n}.joblib`) — re-running training
never silently overwrites a previous model, so Phase 7's evaluation can
always tell exactly which artifact it's scoring.
"""

from __future__ import annotations

import json
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path

import joblib
from sklearn.pipeline import Pipeline

from ml.training.config import TrainingConfig


def _next_version(models_dir: Path, model_name: str) -> int:
    existing = list(models_dir.glob(f"{model_name}_v*.joblib"))
    versions = []
    for p in existing:
        try:
            versions.append(int(p.stem.split("_v")[-1]))
        except ValueError:
            continue
    return max(versions, default=0) + 1


def save_model(
    pipeline: Pipeline,
    model_name: str,
    config: TrainingConfig,
    metadata: dict,
    repo_root: Path,
) -> dict:
    """Save a fitted pipeline + metadata. Returns the metadata dict
    actually written (including the assigned version and file paths).
    """
    models_dir = repo_root / config.models_dir
    models_dir.mkdir(parents=True, exist_ok=True)

    version = _next_version(models_dir, model_name)
    model_filename = f"{model_name}_v{version}.joblib"
    metadata_filename = f"{model_name}_v{version}.json"

    joblib.dump(pipeline, models_dir / model_filename)

    full_metadata = {
        "model_name": model_name,
        "version": version,
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "config": asdict(config),
        **metadata,
    }
    with open(models_dir / metadata_filename, "w") as f:
        json.dump(full_metadata, f, indent=2, default=str)

    return full_metadata


def load_model(model_name: str, version: int, repo_root: Path, config: TrainingConfig) -> Pipeline:
    models_dir = repo_root / config.models_dir
    return joblib.load(models_dir / f"{model_name}_v{version}.joblib")


def latest_version(model_name: str, repo_root: Path, config: TrainingConfig) -> int | None:
    models_dir = repo_root / config.models_dir
    existing = list(models_dir.glob(f"{model_name}_v*.joblib"))
    versions = []
    for p in existing:
        try:
            versions.append(int(p.stem.split("_v")[-1]))
        except ValueError:
            continue
    return max(versions) if versions else None
