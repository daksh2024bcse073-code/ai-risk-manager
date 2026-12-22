# AI Risk Manager

A local fraud-screening demo built with React, FastAPI, PostgreSQL and XGBoost.
Use synthetic, successful INR payments. The recommendations simulate a merchant
workflow and never authorize or decline real payments.

**Start with Docker Desktop.** Run `run.bat` on Windows or `./run.sh` on Linux
or macOS, then visit [the dashboard](http://127.0.0.1:5173).
Open [API docs](http://127.0.0.1:8000/docs) to test individual endpoints.
The app uses the bundled v2 models without retraining at startup.

## How to read the prediction

- Both forms submit the same editable inputs. Use UTC hours and Monday as day 0.
  Counts exclude the current transaction. Set prior transactions to zero for a
  new customer. The API derives the amount ratio, first-payment and time flags.
- `POST /score`, `POST /score/batch` and `scripts/run_inference.py` share one policy.
  The weighted XGBoost score triggers REVIEW at 0.60 and BLOCK at 0.91.
  The response fields `risk_score` and `threshold_used` are on this scale.
- `fraud_probability` estimates frequency using sigmoid calibration fitted
  to the validation split. A risk score of 0.91 corresponds to an estimated
  probability of about 18.75%. The policy reflects a demo trade-off.
- Analytics covers the last 100 scored payments in the current API process.
  Restarting clears this list. Database CRUD and seeded assessments are separate.
  There is no login. Keep the demo local and avoid sensitive data.

## Validation on synthetic data

The earliest 70% of successful transactions train the models. The next 15%
fit calibration. The final 15% measure performance. Run
`python scripts/check_calibration.py` from the repository root after installing
the backend and ML requirements to check all 14,217 test rows for API parity.

| v2 policy outcome | Legitimate | Fraud |
| --- | ---: | ---: |
| Approve | 13,143 | 89 |
| Review | 609 | 59 |
| Block | 242 | 75 |

The mean calibrated estimate was 1.82% against 1.57% observed.
Calibration reduced Brier loss from 0.12054 to 0.01378. ROC AUC remained
0.7733 and average precision remained 0.2271. The policy flagged 134 of
223 fraud cases and 851 legitimate payments. Real-world performance is unknown.

The following design notes include planned features and earlier milestones.

## 1. Problem

Merchants accepting online payments lose revenue in three connected ways:
outright payment fraud, chargebacks/disputes they can't win, and abuse
patterns (promo abuse, account takeover, return fraud) that look like normal
transactions until you see them in aggregate. Static rule engines catch the
obvious cases but miss evolving fraud patterns and generate too many false
positives, which blocks legitimate customers and costs the merchant sales.

## 2. Why fraud/chargeback risk matters

Every wrongly approved fraudulent transaction is a direct loss (the goods
or service, plus chargeback fees and penalties). Every wrongly *declined*
legitimate transaction is lost revenue and a damaged customer relationship.
A risk-management system's job is to separate these two cases as accurately
as possible, and to make the tradeoff between them an explicit, tunable
business decision rather than a fixed rule.

## 3. Product overview

AI Risk Manager ingests transaction data, engineers behavioral risk
features, scores each transaction with a trained ML model, and presents the
result to a merchant as:

- A **0–100 risk score** and a Low / Medium / High / Critical tier
- A **plain-language explanation** of why it was flagged
- A **recommended action** (approve, monitor, verify, hold for review)
- **Fraud-ring detection** across shared cards, devices, IPs and accounts
- A **merchant dashboard** with analytics, alerts, and full model-performance
  reporting (precision, recall, F1, ROC-AUC, PR-AUC, confusion matrix,
  threshold analysis)

## 4. Architecture (target)

```
Transaction Data → Feature Engineering → Risk Engine → ML Model
        → Risk Score → Explanation → Recommended Action → Merchant Dashboard
```

```
ai-risk-manager/
├── frontend/    React + TypeScript + Vite + Tailwind merchant dashboard
├── backend/     FastAPI REST API, Pydantic schemas, SQLAlchemy models
├── ml/          Feature engineering, training, evaluation pipelines
├── data/        Synthetic transaction datasets (raw/processed, git-ignored)
├── scripts/     One-off / operational scripts (data generation, seeding)
├── tests/       Cross-cutting backend / ML / end-to-end tests
├── docs/        Architecture notes, screenshots, presentation materials
├── run.sh       One-script entrypoint (macOS/Linux): starts the demo with bundled models
├── stop.sh      Stops everything started by run.sh
├── run.bat      Same as run.sh, for plain Windows cmd.exe/PowerShell
├── stop.bat     Same as stop.sh, for plain Windows cmd.exe/PowerShell
└── docker-compose.yml
```

## 5. Dataset

No private fintech dataset is used. A **synthetic transaction generator**
(`ml/data_generation/`, built in Phase 3) produces a realistic,
behaviorally-grounded dataset — fraud patterns are encoded through
relationships (amount deviation, velocity, device/card/IP reuse, new-
customer + high-value combinations, planted fraud rings, etc.), not
random labels. Full methodology, schema, and measured statistics are in
[`data/DATASET_CARD.md`](data/DATASET_CARD.md). All data is clearly
labeled as synthetic; no results from this project represent real
Razorpay data or real merchant transactions.

## 6. Feature engineering

A reusable, leakage-free pipeline (`ml/features/`) turns the raw
transaction log into model-ready features: customer history stats,
velocity, failed-payment ratios, identity (device/card/IP) reuse counts,
geographic deviation, account age, and time-based features — each
computed using only information available strictly before the
transaction being scored. Full feature list, NaN semantics, and the
leakage-avoidance strategy are documented in
[`data/FEATURE_CATALOG.md`](data/FEATURE_CATALOG.md).

## 7. Baselines & final model

**Baseline 1 — Rule-based risk engine** (`ml/rule_engine/`, Phase 5):
scores a transaction into a 0–100 risk score using transparent,
independently-firing rules (high amount ratio, new-account-high-value,
velocity, repeated failed payments, identifier reuse, geo mismatch, prior
fraud history), each contributing configurable points with a
human-readable reason. Full writeup, measured behavior, and design
rationale in [`data/RULE_ENGINE.md`](data/RULE_ENGINE.md).

**Baseline 2 — Logistic Regression** and **Final Model — XGBoost**
(`ml/training/`, Phase 6): trained on a strictly chronological
train/validation/test split (no shuffling — validation and test always
come after training in time), with explicit class-imbalance handling and
versioned model persistence. Full methodology, including an honest
account of XGBoost vs. Logistic Regression validation performance on
this dataset, in [`data/TRAINING.md`](data/TRAINING.md).

All three are compared against each other on the same held-out test set
in Phase 7 — "the complex model is better" will be demonstrated with real
metrics, not assumed.

## 8–13. ML evaluation, explainability, fraud rings

Documented as each phase lands. See the [Phase Plan](#phase-plan) below for
what's coming and in what order.

## 14. API documentation

Interactive OpenAPI docs are available at `/docs` when the backend is
running. Implemented so far:

| Method | Path | Description |
|---|---|---|
| GET | `/health` | Service health check |
| POST | `/api/customers` | Create a customer |
| GET | `/api/customers` | List customers (paginated, filter by country) |
| GET | `/api/customers/{id}` | Get a customer |
| POST | `/api/transactions` | Create a transaction |
| GET | `/api/transactions` | List transactions (paginated; filter by status, payment method, customer, amount range, risk level) |
| GET | `/api/transactions/{id}` | Get a transaction, including its risk assessment if scored |
| GET | `/api/alerts` | List alerts (paginated, filter by status) |
| GET | `/api/alerts/{id}` | Get an alert |
| POST | `/api/alerts/{id}/resolve` | Mark an alert resolved |
| POST | `/api/alerts/{id}/false-positive` | Mark an alert a false positive |

Endpoints for predictions, analytics, model metrics, and fraud rings are
added in later phases per the [API design section](#api-design) below.

## 15. Database design

Implemented tables (see `backend/app/models/`):

- **`users`** — merchant-dashboard users (auth endpoints come later)
- **`customers`** — a merchant's end-customers, synthetic identifiers only
- **`transactions`** — raw transaction records (amount, timestamp, payment
  method, and synthetic card/device/IP references)
- **`risk_assessments`** — one per transaction: score, risk level,
  recommended action, human-readable reasons, model version
- **`alerts`** — raised when a risk assessment crosses the alert
  threshold; carries its own investigation-workflow status

`model_versions`, `fraud_relationships`, and `audit_logs` are added in the
phases that need them (6, 9, and 12 respectively) rather than upfront, to
avoid modeling tables before there's real logic to populate them.

## 16. Running locally

See [Current Status](#current-status) for what's runnable today.

## 17. Screenshots

Added once the dashboard (Phase 10) exists.

## 18. Limitations

This is a portfolio/learning project, not a production fraud system. All
transaction data is synthetic, the dataset size and fraud patterns are
simplified relative to real payment ecosystems, and nothing here should be
treated as production-ready for real financial transactions.

## 19. Future improvements

Tracked implicitly through the [Phase Plan](#phase-plan); a dedicated
"Future Improvements" section will be added once the core system (through
Phase 13) is complete.

---

## Current Status

See [Run it](#run-it) for setup. The following milestones document earlier development.

### What's implemented

**Phase 1 — Project Foundation**
- Monorepo structure: `frontend/`, `backend/`, `ml/`, `data/`, `scripts/`,
  `tests/`, `docs/`
- FastAPI app with CORS, `GET /health`, centralized settings
- React + TypeScript + Vite + Tailwind frontend with a backend
  connectivity check
- Environment configuration via `.env` / `.env.example`, `.gitignore`

**Phase 2 — Database & Core Backend**
- PostgreSQL database (`ai_risk_manager`) with SQLAlchemy 2.0 models:
  `User`, `Customer`, `Transaction`, `RiskAssessment`, `Alert`
- Alembic migrations (`backend/alembic/`), wired to read `DATABASE_URL`
  from the same settings the app uses
- `app/services/risk_assessments.py` — turns a raw risk score into a risk
  level + recommended action using the *configurable* thresholds from
  settings, and raises an `Alert` when the score crosses the alert
  threshold. This is a shared helper, not the risk engine itself (that's
  Phase 5/8) — for now it's exercised by the seed script and by tests.
- CRUD REST APIs:
  - `POST/GET /api/customers`, `GET /api/customers/{id}`
  - `POST/GET /api/transactions`, `GET /api/transactions/{id}` (with
    filtering by status, payment method, customer, amount range, risk
    level; detail view includes the nested risk assessment)
  - `GET /api/alerts`, `GET /api/alerts/{id}`,
    `POST /api/alerts/{id}/resolve`, `POST /api/alerts/{id}/false-positive`
- A seed mechanism (`python -m app.db.seed`) using Faker — creates
  customers, transactions, and a handful of illustrative risk
  assessments/alerts so the APIs and (later) frontend have real data to
  work with during development. This is **not** the Phase 3 synthetic
  fraud dataset generator — that's a separate, much larger, behaviorally
  realistic dataset built specifically for ML training.
- 24 backend tests (customers, transactions, alerts, risk-classification
  service logic) running against an isolated `ai_risk_manager_test`
  database — all passing.

**Phase 3 — Synthetic Fintech Dataset**
- `ml/data_generation/` — a reproducible synthetic transaction generator:
  customer archetypes (normal / new_high_value / compromised_late /
  promo_abuser), 45 planted fraud rings sharing card/device/IP
  identifiers, and a fraud-probability model driven by real generated
  risk signals (amount deviation, ring identifiers, velocity bursts,
  failed attempts, geo mismatch, account-takeover phase, prior fraud
  history) rather than random labels.
- `scripts/generate_dataset.py` — CLI to regenerate the dataset into
  `data/raw/` (git-ignored; not committed as a binary blob). Default run:
  4,000 customers, ~110,000 transactions, **2.34% fraud rate**, 45 fraud
  rings, in ~7 seconds.
- [`data/DATASET_CARD.md`](data/DATASET_CARD.md) — full methodology,
  schema, and measured statistics.
- 15 tests in `tests/ml/test_data_generation.py` covering schema/
  integrity, reproducibility, realistic class imbalance, and — the
  important one — that fraud labels actually correlate with the planted
  signals (e.g. ring-identifier transactions have a 3x+ higher fraud
  rate) rather than being assigned randomly.

**Phase 4 — Feature Engineering**
- `ml/features/` — a leakage-free feature pipeline computed as a single
  time-ordered pass: for any transaction, every stateful feature only
  reads state from strictly-earlier transactions. Covers customer
  history (running average amount, transaction count), velocity (10-min
  / 1-hour windows), failed-payment counts/ratios, identity reuse counts
  for device/card/IP (the fraud-ring signal), geographic deviation, and a
  `prior_confirmed_fraud_count` feature that applies a realistic 21-day
  chargeback-resolution delay so it can't leak same-day knowledge of
  very recent fraud.
- `scripts/build_features.py` — CLI to build `data/processed/features.csv`
  from the raw dataset (git-ignored; regenerate locally). ~110K rows,
  35 columns, in ~3 seconds.
- [`data/FEATURE_CATALOG.md`](data/FEATURE_CATALOG.md) — every feature
  documented with its NaN semantics and leakage-avoidance guarantee.
- 14 tests in `tests/ml/test_feature_engineering.py`, including: several
  features independently recomputed via plain pandas filtering and
  compared against the pipeline's output; a mutation test that changes a
  transaction 75% through the timeline and confirms every earlier row's
  features are completely unaffected; and an order-independence test.

**Phase 5 — Baseline Risk Engine**
- `ml/rule_engine/` — a transparent, rule-based risk engine ("Baseline
  1"): 7 independent rules (high amount ratio, new-account-high-value,
  velocity, repeated failed payments, identifier reuse, geo mismatch,
  prior fraud history) each contribute configurable points with a
  human-readable reason; points sum and cap at 100, classified into the
  same Low/Medium/High/Critical levels and approve/monitor/verify/
  hold_for_review actions the backend uses.
- `scripts/run_rule_engine.py` — CLI that scores the full feature table
  and writes `data/processed/rule_engine_scores.csv` (git-ignored).
  Measured on the full ~110K-row dataset: mean risk score 43.6 for fraud
  vs. 7.4 for legitimate transactions, with fraud rate increasing
  monotonically from 0.7% (low) to 34.5% (critical) across risk levels —
  without any training.
- [`data/RULE_ENGINE.md`](data/RULE_ENGINE.md) — full rule list, design
  rationale, and measured behavior, with an explicit caveat that these
  numbers are a sanity check, not the formal Phase 7 held-out evaluation.
- 23 tests in `tests/ml/test_rule_engine.py` covering each rule's
  trigger conditions and point tiers, score capping, configurable
  thresholds/weights (proven by showing a different config produces a
  different result), `assess()`/`assess_batch()` consistency, and an
  end-to-end sanity check against freshly generated data.

**Phase 6 — ML Training Pipeline**
- `ml/training/` — time-aware train/validation/test split (70/15/15,
  strictly chronological, no shuffling), leakage-conscious preprocessing
  (fit on train only; documented fixed fills for Phase 4's NaN-producing
  features; one-hot encoding with `handle_unknown="ignore"`), explicit
  class-imbalance handling (`class_weight="balanced"` for Logistic
  Regression, an auditable train-set-only `scale_pos_weight` for
  XGBoost), and versioned model persistence (fitted pipeline + full
  metadata as JSON, never overwriting a previous version).
- The modeling population is filtered to `status == "success"` — a
  deliberate anti-leakage decision documented in
  [`data/TRAINING.md`](data/TRAINING.md), since failed-attempt rows share
  their parent transaction's label by construction.
- Trained Logistic Regression ("Baseline 2") and XGBoost (final model).
  XGBoost's hyperparameters were deliberately chosen after checking for
  overfitting on the train/val gap (never against test) — the honest
  result is that a well-regularized XGBoost performs about the same as
  Logistic Regression on validation ROC-AUC (0.79 vs. 0.80) on this
  dataset. Phase 7's formal test-set evaluation will be the real
  comparison.
- `scripts/train_models.py` — CLI, trains and saves both models in a
  few seconds; `scripts/run_all_ml.py` now chains dataset generation →
  features → rule engine → training into a single command.
- 19 tests in `tests/ml/test_training.py`, including a strict
  never-touches-the-test-set check (monkeypatches `Pipeline.fit` to
  record exactly how many rows each model was fit on, and confirms it's
  always exactly the train split's size), a save/load round-trip that
  confirms identical predictions, and a test that model metadata never
  contains a metric that wasn't explicitly computed and passed in.

The current demo also includes the scoring API, model metadata, live
dashboard and the held-out check above. Authentication and live payment
processing remain outside the demo.

### Run it

**Option A — one script (recommended)**

Requires Docker installed and running. This single script builds and
starts Postgres, the backend API, and the frontend, applies migrations,
seeds sample data and checks that model metadata is available.

macOS / Linux (or Windows with Git Bash / WSL):
```bash
./run.sh
```

Windows (plain `cmd.exe` or PowerShell — no Git Bash/WSL needed):
```bat
run.bat
```

Visit [the dashboard](http://127.0.0.1:5173) or [API docs](http://127.0.0.1:8000/docs).

```bash
./stop.sh              # macOS/Linux: stop everything (keeps the database volume)
./stop.sh --wipe        # macOS/Linux: stop everything and also delete the database volume
```
```bat
stop.bat                REM Windows: stop everything (keeps the database volume)
stop.bat --wipe         REM Windows: stop everything and also delete the database volume
```

For a manual rebuild use `docker compose up -d --build`. Optional training with
`docker compose run --rm backend python scripts/run_all_ml.py` regenerates data and
writes new model versions. Review the new artifacts before changing the pinned
versions in `ml/inference/config.py` and rebuilding the backend.

**Option B — run each piece locally without Docker**

Useful for faster iteration (hot reload) or if Docker isn't available.

*1. Database*
```bash
# One-time local setup (creates the risk_user role + ai_risk_manager /
# ai_risk_manager_test databases). Adjust for your OS if not using apt/Ubuntu.
./scripts/setup_local_db.sh
```

*2. Backend*
```bash
cd backend
python -m pip install -r requirements.txt -r ../ml/requirements.txt
cp .env.example .env
alembic upgrade head          # create tables
python -m app.db.seed         # optional: seed sample data
uvicorn combined:app --app-dir .. --reload --port 8000
```
Visit `http://localhost:8000/health`, `http://localhost:8000/docs`, or
try `http://localhost:8000/api/transactions`.

*3. Frontend*
```bash
cd frontend
npm install
cp .env.example .env.local
npm run dev
```
Visit `http://localhost:5173` — it should show "Backend connectivity:
online" once the backend is running.

*4. Synthetic dataset + features + baseline risk engine + ML training*
```bash
pip install -r ml/requirements.txt --break-system-packages
python scripts/run_all_ml.py
# equivalent to running generate_dataset.py, build_features.py,
# run_rule_engine.py, and train_models.py individually, in that order
```

See [`data/DATASET_CARD.md`](data/DATASET_CARD.md),
[`data/FEATURE_CATALOG.md`](data/FEATURE_CATALOG.md),
[`data/RULE_ENGINE.md`](data/RULE_ENGINE.md), and
[`data/TRAINING.md`](data/TRAINING.md) for details.

*5. Tests*
```bash
cd backend && pytest -v      # backend: 24 tests, isolated test DB
cd .. && pytest -v            # ml (data gen + features + rule engine + training): 71 tests
```

---

## Phase Plan

| Phase | Scope |
|---|---|
| 1 | Project foundation (this phase) |
| 2 | Database & core backend (PostgreSQL, SQLAlchemy models, CRUD APIs) |
| 3 | Synthetic fintech dataset generator |
| 4 | Feature engineering pipeline |
| 5 | Baseline rule-based risk engine |
| 6 | ML training pipeline (Logistic Regression, tree-based model) |
| 7 | Model evaluation on held-out test set |
| 8 | Risk scoring (0–100) & explainability |
| 9 | Fraud ring detection |
| 10 | Merchant dashboard (frontend) |
| 11 | Alerts & model performance pages |
| 12 | Production polish (security, logging, indexes, docs) |
| 13 | Testing & evaluation (backend, ML, API, e2e) |
| 14 | Internship presentation preparation |

---

## Disclaimer

This project uses synthetic data and is built for educational / portfolio
purposes. It is not affiliated with, endorsed by, or built using any
proprietary Razorpay data or systems, and it should not be treated as a
production-ready fraud detection system for real financial transactions.
