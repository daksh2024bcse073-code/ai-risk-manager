"""Evaluate the bundled scoring path on the final chronological split."""
from pathlib import Path
import sys

import pandas as pd
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from api.schemas import TransactionFeatures
from ml.inference.service import InferenceService
from ml.training.config import TrainingConfig
from ml.training.splitting import time_aware_split


def main():
    features = pd.read_csv(ROOT / "data/processed/features.csv")
    test = time_aware_split(features, TrainingConfig()).test
    service = InferenceService()
    direct = service.score_batch(test)
    inputs = test.astype(object).where(test.notna(), None).to_dict("records")
    normalized = [TransactionFeatures(**row).model_dump() for row in inputs]
    results = service.score_batch(pd.DataFrame(normalized))
    pd.testing.assert_frame_equal(direct, results, check_exact=True)
    labels = test.is_fraud
    print(f"{len(labels)} matching scores. Observed fraud share {labels.mean():.3%}")
    for column in ("risk_score", "fraud_probability"):
        score = results[column]
        print(column, "mean", score.mean(), "Brier", brier_score_loss(labels, score),
              "ROC AUC", roc_auc_score(labels, score),
              "average precision", average_precision_score(labels, score))
    print(pd.crosstab(results.action, labels))


if __name__ == "__main__":
    main()
