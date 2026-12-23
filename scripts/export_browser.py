"""Run from the repository root after training v2 using the ML requirements."""
import json
from pathlib import Path

import joblib

base = Path("ml/models/xgboost_v2")
pipeline = joblib.load(base.with_suffix(".joblib"))
meta = json.loads(base.with_suffix(".json").read_text())
model = json.loads(pipeline[-1].get_booster().save_raw(raw_format="json"))["learner"]
trees = model["gradient_booster"]["model"]["trees"]
categories = pipeline[0].transformers_[1][1][-1].categories_
output = {
    "base": float(model["learner_model_param"]["base_score"]),
    "categories": [c.tolist() for c in categories],
    "numeric": meta["config"]["numeric_features"],
    "features": meta["feature_columns"],
    "trained": meta["trained_at"],
    "auc": meta["quick_val_roc_auc_NOT_formal_evaluation"],
    "calibration": meta["calibration"],
    "trees": [
        list(zip(tree["split_indices"], tree["split_conditions"],
                 tree["left_children"], tree["right_children"]))
        for tree in trees
    ],
}
Path("frontend/src/lib/model.json").write_text(json.dumps(output, separators=(",", ":")) + "\n")
