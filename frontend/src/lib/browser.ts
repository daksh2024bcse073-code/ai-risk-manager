import model from "./model.json";
import type {
  TransactionInput,
  AnalyticsResponse,
  ScoreResponse,
  ModelInfoResponse,
} from "./api";

export const info: ModelInfoResponse = {
  primary_model: "XGBoost",
  version: 2,
  trained_at: model.trained,
  features: model.features,
  feature_count: model.features.length,
  review_threshold: 0.6,
  block_threshold: 0.91,
  quick_validation_roc_auc: model.auc,
};
const rows: AnalyticsResponse["transactions"] = [];
export function analytics(): AnalyticsResponse {
  const count = (action: string) =>
    rows.filter((row) => row.recommended_action === action).length;
  return {
    transactions: [...rows],
    total_transactions: rows.length,
    approved_transactions: count("APPROVE"),
    blocked_transactions: count("BLOCK"),
    review_transactions: count("REVIEW"),
  };
}

export function score(t: TransactionInput): ScoreResponse {
  const prior = t.customer_txn_count_prior;
  if (
    t.failed_attempts_10min > t.velocity_count_10min ||
    t.velocity_count_10min > t.velocity_count_1h ||
    t.velocity_count_1h > prior
  )
    throw new Error(
      "Check advanced signals. Failures ≤ 10-minute count ≤ hourly count ≤ prior transactions.",
    );
  if (t.prior_confirmed_fraud_count > prior)
    throw new Error("Confirmed fraud count exceeds prior transactions.");
  const fields: Record<string, string | number> = {
    ...t,
    is_first_transaction: Number(!prior),
    is_weekend: Number(t.day_of_week >= 5),
    is_night: Number(t.hour_of_day <= 5),
    amount_to_avg_ratio: prior ? t.amount / t.customer_avg_amount_prior : 1,
    customer_avg_amount_prior: prior ? t.customer_avg_amount_prior : 0,
    failed_ratio_30d: prior ? t.failed_ratio_30d : 0,
  };
  const values = model.numeric.map((k) => Math.fround(Number(fields[k])));
  if (!values.every(Number.isFinite))
    throw new Error("A transaction value is out of range.");
  for (const [i, value] of [t.payment_method, t.country].entries()) {
    values.push(
      ...model.categories[i].map((category) => Number(category === value)),
    );
  }
  // XGBoost compares float32 features and sums leaf weights on the logit scale.
  let margin = Math.log(model.base / (1 - model.base));
  for (const tree of model.trees) {
    let node = 0;
    while (tree[node][2] !== -1) {
      const [feature, split, left, right] = tree[node];
      node = values[feature] < Math.fround(split) ? left : right;
    }
    margin = Math.fround(margin + Math.fround(tree[node][1]));
  }
  const risk_score = Math.fround(1 / (1 + Math.exp(-margin)));
  const { slope, offset } = model.calibration;
  const fraud_probability =
    1 /
    (1 + Math.exp(-(slope * Math.log(risk_score / (1 - risk_score)) + offset)));
  const block = risk_score >= info.block_threshold;
  const review = risk_score >= info.review_threshold;
  const action = block ? "BLOCK" : review ? "REVIEW" : "APPROVE";
  rows.unshift({
    id: Date.now(),
    transaction_reference: t.transaction_ref,
    created_at: new Date().toISOString(),
    amount: t.amount,
    fraud_probability,
    recommended_action: action,
  });
  if (rows.length > 100) rows.pop();
  return {
    action,
    risk_score,
    fraud_probability,
    model: info.primary_model,
    transaction_ref: t.transaction_ref,
    risk_level: block ? "CRITICAL" : review ? "HIGH" : "LOW",
    threshold_used: block ? info.block_threshold : info.review_threshold,
    reason: block
      ? "Risk score meets the block threshold."
      : review
        ? "Risk score meets the manual review threshold."
        : "Risk score is below the manual review threshold.",
  };
}
