# Rule-Based Risk Engine — Phase 5 ("Baseline 1")

`ml/rule_engine/` implements the first of the product spec's two required
baselines (the second, Logistic Regression, is Phase 6). It scores a
transaction's engineered features (from `ml/features/`) into a 0–100 risk
score, a Low/Medium/High/Critical risk level, a recommended action, and
plain-English reasons — with every threshold and weight configurable.

## Why a rule engine at all, if ML is coming next

Three reasons, matching the product spec directly:

1. **It's the baseline the ML model has to beat.** Phase 7 will compare
   Rule Engine vs. Logistic Regression vs. the final tree-based model on
   the same held-out test set — "the complex model is better" has to be
   demonstrated, not assumed.
2. **It's fully transparent.** Every score decomposes into named rules
   with human-readable reasons — useful on its own merits (a merchant can
   audit exactly why a transaction was flagged) and as a sanity check
   that the fraud patterns in the dataset are actually detectable by
   simple logic before reaching for a model.
3. **It works with zero training data.** A new merchant with no
   transaction history yet can still get risk scores from day one.

## How scoring works

`RuleBasedRiskEngine.assess(row)`:

1. Runs every rule in `ml/rule_engine/rules.py` against the row.
2. Each rule either doesn't fire (returns `None`) or fires with a point
   value and a reason string.
3. Points from all firing rules are summed and capped at 100.
4. The capped score is classified into a risk level using the same
   30/60/80 default cutoffs as `backend/app/services/risk_assessments.py`
   (configurable via `RuleEngineConfig`).
5. The risk level maps to a recommended action: `low` -> approve,
   `medium` -> monitor, `high` -> verify, `critical` -> hold_for_review —
   the same mapping the backend uses.

`RuleBasedRiskEngine.assess_batch(df)` scores an entire feature
DataFrame at once (used by `scripts/run_rule_engine.py` and, later,
Phase 7's evaluation).

## Rules implemented

| Rule | Signal | Product-spec pattern |
|---|---|---|
| `rule_high_amount_ratio` | `amount_to_avg_ratio` above 2x/3x/5x (graduated points) | "Transaction amount significantly above customer's historical average" |
| `rule_new_account_high_value` | First transaction (or account < 3 days old) with amount above a threshold | "New customer + high-value transaction" |
| `rule_velocity` | 3+ transactions in 10 minutes, or 5+ in an hour | "Unusual transaction velocity" |
| `rule_repeated_failed_payments` | 1+ (moderate) or 3+ (severe) failed attempts in the last 10 minutes | "Repeated failed payments" |
| `rule_identifier_reuse` | Card/device/IP previously used by other customer accounts | "Multiple accounts sharing identifiers" / "one card used across many accounts" / "device reuse" |
| `rule_geo_mismatch` | Country differs from the customer's usual country | "Unusual geographical behavior" |
| `rule_prior_fraud_history` | Customer has confirmed prior fraud (respecting the 21-day resolution delay from Phase 4) | "Repeated chargeback history" |

Each rule is a small, independent function with the same signature —
see `rules.py` for the full implementation and point values, and
`config.py` for every tunable threshold/weight.

## Design choices worth noting

- **Points, not multipliers.** Each rule contributes a flat point value
  when it fires (graduated by severity for amount/velocity/failed
  payments), rather than a multiplicative risk factor. This keeps the
  score easy to reason about — "this transaction is at 65 because of
  these three things" — which is the whole point of a rule-based
  baseline being transparent.
- **`rule_high_amount_ratio` vs. `rule_new_account_high_value` are
  separate rules**, not one. A ratio needs history to compare against;
  a brand-new account has none. Rather than a single rule with awkward
  fallback logic, these are two clean, independent rules that naturally
  cover complementary cases.
- **Identifier reuse only reports the strongest signal**, not every
  identifier separately, to avoid the score being dominated by highly
  correlated reasons (a ring transaction usually trips card, device, and
  IP reuse simultaneously — reporting all three as separate points would
  overweight what is really one underlying signal).

## Measured behavior (seed=42 dataset, default config)

Running `scripts/run_rule_engine.py` over the full ~110K-row feature
table:

| Risk level | Count | Fraud rate |
|---|---:|---:|
| low | 97,126 | 0.7% |
| medium | 8,961 | 10.0% |
| high | 2,751 | 21.8% |
| critical | 1,054 | 34.5% |

Mean risk score for fraud-labeled transactions: **43.6** vs. **7.4** for
legitimate ones — a clear, monotonic separation, without any training.

A quick sanity check at a 60-point threshold (not the formal held-out
evaluation — see caveat below): precision 0.25, recall 0.38, F1 0.30,
false positive rate 2.65%.

**This is not the Phase 7 evaluation.** These numbers are computed over
the *full* dataset the engine has already "seen" in the sense that its
thresholds were hand-tuned while looking at this data's overall
statistics — there's no train/test split here, and no formal precision-
recall curve or ROC-AUC. Phase 7 will evaluate the rule engine (unchanged
from this phase) against Logistic Regression and the final model on a
proper held-out test set, which is the number that actually belongs in
the model comparison table.

## Regenerating

```bash
python scripts/generate_dataset.py    # if data/raw/ doesn't exist yet
python scripts/build_features.py      # if data/processed/features.csv doesn't exist yet
python scripts/run_rule_engine.py
```

Writes `data/processed/rule_engine_scores.csv` and
`data/processed/rule_engine_summary.json` (both git-ignored).
