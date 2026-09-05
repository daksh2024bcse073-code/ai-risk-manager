# ML Training Pipeline — Phase 6

`ml/training/` trains and persists two models on top of Phase 4's
engineered features: **Logistic Regression** ("Baseline 2") and
**XGBoost** (the final model). Formal evaluation — precision, recall,
F1, ROC-AUC, PR-AUC, confusion matrix, threshold selection, and the full
three-way comparison against the rule engine — is Phase 7. This phase
only trains and saves.

## The modeling population: why `status == "success"` only

Phase 3's synthetic failed-attempt rows share their parent transaction's
`is_fraud` label by construction (see `data/DATASET_CARD.md`) — that's
intentional for the raw event log (a card-testing burst of failed
attempts *is* part of the same fraudulent episode as the transaction that
follows it), but it would be a trivial leakage shortcut for a classifier:
a model could learn "status == failed" as a near-perfect proxy for the
label instead of learning the actual risk signals. Fraud/chargebacks also
only really apply to transactions that *went through* in the first place.

So the modeling population is filtered to `status == "success"` before
splitting or training. Failed-attempt history remains fully available as
model **input** — `failed_attempts_10min`, `failed_ratio_30d`, and
`velocity_count_*` were all computed from the complete raw event log in
Phase 4 — it's just not used as rows to classify.

## Time-aware train / validation / test split

`ml/training/splitting.py` sorts the modeling population by `occurred_at`
and splits by position — **no shuffling**. Validation always comes
chronologically after training, and test always comes after validation.
This matches how the system would actually be deployed: at decision
time, a model only ever has the past to learn from.

Default split (70% / 15% / 15%), measured on the seed=42 dataset:

| Split | Rows | Fraud count | Fraud rate | Date range |
|---|---:|---:|---:|---|
| train | 66,346 | 944 | 1.42% | 2025-12-01 to 2026-05-01 |
| val | 14,217 | 253 | 1.78% | 2026-05-01 to 2026-06-25 |
| test | 14,217 | 223 | 1.57% | 2026-06-25 to 2026-08-27 |

Every split has a healthy number of positive examples — important, since
a held-out set with too few fraud cases would make Phase 7's evaluation
metrics noisy and unreliable.

## Preprocessing (leakage-conscious)

`ml/training/preprocessing.py` builds an sklearn `ColumnTransformer` that
must be fit on the **training split only**, then applied unchanged to
validation/test/production data — fitting on anything else would leak
distributional information (e.g. a category or scale statistic from data
the model isn't supposed to have seen yet) backward into training.

- **Numeric features**: two NaN-producing features from Phase 4
  (`amount_to_avg_ratio`, `customer_avg_amount_prior`) get a fixed,
  documented fill rather than a train-set statistic, since their NaNs
  mean something specific ("no history yet" — already flagged by
  `is_first_transaction`), not "value missing at random."
  `failed_ratio_30d` similarly gets a fixed 0 fill ("no failures
  observed"). A defensive median-imputer catches anything unexpected.
  Logistic Regression additionally gets `StandardScaler`'d numeric
  features (needed for the model to train well and for coefficients to
  be comparable); XGBoost does not (tree splits are invariant to
  monotonic scaling).
- **Categorical features** (`payment_method`, `country`): one-hot
  encoded with `handle_unknown="ignore"`, so a category that only
  appears in validation/test/production doesn't break inference.

## Class imbalance handling

Fraud is ~1.5% of the modeling population — both models handle this
explicitly rather than relying on default behavior:

- **Logistic Regression**: `class_weight="balanced"`.
- **XGBoost**: `scale_pos_weight` computed explicitly from the
  **training split's own class counts** (not a library default, not
  computed from val/test) — visible in each model's saved metadata.

## Why XGBoost over Random Forest, and why these particular hyperparameters

XGBoost was chosen as the final model for its native `scale_pos_weight`
imbalance handling and generally strong performance on tabular data with
mixed numeric/categorical features. That said, the more aggressive
hyperparameters one might reach for first — 300 trees, depth 5 — badly
overfit this dataset: training ROC-AUC hit 0.99 while validation sat at
0.77, checked directly during development (never against the held-out
test set). The shipped defaults (100 trees, depth 3, `min_child_weight`
8, `reg_lambda` 2.0, subsample 0.7) bring that gap down substantially
(train 0.88 / val 0.79) without touching test data at all.

This is a genuine, if slightly unglamorous, finding worth stating
plainly: on this particular dataset, a well-regularized shallow XGBoost
performs **about the same as** Logistic Regression on validation ROC-AUC
(0.79 vs. 0.80). That's not a failure of the pipeline — the product spec
explicitly warns against "blindly claim the complex model is better," and
here it plainly isn't, at least not yet. Phase 7's formal test-set
evaluation (including precision/recall/F1, not just ROC-AUC) is what
actually decides which model — if either — beats the rule engine baseline
in practice.

## Model persistence

`ml/training/persistence.py` saves each fitted pipeline (preprocessing +
model together — never separately, so there's no risk of a saved model
being paired with the wrong preprocessing step later) as a versioned
`.joblib` file, plus a `.json` metadata file with everything needed to
audit the run: full config (feature list, imputation fills,
hyperparameters), row counts per split, `scale_pos_weight` used, and a
quick validation ROC-AUC. Re-running training never overwrites a
previous model — `logistic_regression_v1.joblib`, `_v2.joblib`, etc. —
so Phase 7 always knows exactly which artifact produced which
evaluation number.

Model artifacts (`ml/models/*.joblib`, `*.json`) are git-ignored, same as
the datasets — regenerate locally rather than committing binary blobs.

## What Phase 6 deliberately does NOT do

- No precision/recall/F1/confusion matrix/PR-AUC — those require
  choosing a decision threshold and are Phase 7's job.
- No test-set evaluation at all. The only metric computed here (a quick
  validation ROC-AUC) is printed purely as a training sanity check, with
  an explicit warning in both the script output and the saved metadata
  key name (`quick_val_roc_auc_NOT_formal_evaluation`) that it isn't the
  number that belongs in the model comparison table.
- No hyperparameter tuning against test data — the regularization
  choice above was validated only against the train/val gap.

## Regenerating

```bash
python scripts/generate_dataset.py    # if data/raw/ doesn't exist yet
python scripts/build_features.py      # if data/processed/features.csv doesn't exist yet
python scripts/train_models.py
```

Or all of Phases 3-6 in one command: `python scripts/run_all_ml.py`
(also runs the rule engine). Via Docker:
`docker compose run --rm backend python scripts/run_all_ml.py`.
