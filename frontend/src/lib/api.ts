export const inBrowser =
  import.meta.env.VITE_BROWSER_MODEL === "true" &&
  !import.meta.env.VITE_API_BASE_URL;
const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL ?? "http://127.0.0.1:8000";

export interface HealthResponse {
  status: string;
  service: string;
  model?: string;
}

export interface ModelInfoResponse {
  review_threshold: number;
  block_threshold: number;
  primary_model: string;
  version: number;
  trained_at: string;
  feature_count: number;
  features: string[];
  quick_validation_roc_auc: number;
}

export interface TransactionInput {
  transaction_ref: string;
  amount: number;
  hour_of_day: number;
  day_of_week: number;
  account_age_days: number;
  customer_txn_count_prior: number;
  customer_avg_amount_prior: number;
  velocity_count_10min: number;
  velocity_count_1h: number;
  failed_attempts_10min: number;
  failed_ratio_30d: number;
  device_prior_distinct_customers: number;
  card_prior_distinct_customers: number;
  ip_prior_distinct_customers: number;
  is_new_device_for_customer: number;
  is_new_card_for_customer: number;
  is_new_ip_for_customer: number;
  country_mismatch_prior: number;
  prior_confirmed_fraud_count: number;
  payment_method: string;
  country: string;
}

export interface ScoreResponse {
  transaction_ref: string | null;
  model: string;
  risk_score: number;
  fraud_probability: number;
  action: "APPROVE" | "REVIEW" | "BLOCK";
  risk_level: "LOW" | "HIGH" | "CRITICAL";
  threshold_used: number;
  reason: string;
}

export interface AnalyticsResponse {
  total_transactions: number;
  approved_transactions: number;
  review_transactions: number;
  blocked_transactions: number;
  transactions: {
    id: number;
    transaction_reference: string | null;
    amount: number;
    created_at: string;
    fraud_probability: number;
    recommended_action: ScoreResponse["action"];
  }[];
}

export async function getHealth(): Promise<HealthResponse> {
  if (inBrowser) return { status: "ok", service: "On-device XGBoost" };
  const response = await fetch(`${API_BASE_URL}/health`, {
    signal: AbortSignal.timeout(10000),
  });

  if (!response.ok) {
    throw new Error(`Health check failed: ${response.status}`);
  }

  return response.json();
}

export async function getModelInfo(): Promise<ModelInfoResponse> {
  if (inBrowser) return (await import("./browser")).info;
  const response = await fetch(`${API_BASE_URL}/model-info`, {
    signal: AbortSignal.timeout(10000),
  });

  if (!response.ok) {
    throw new Error(`Model info request failed: ${response.status}`);
  }

  return response.json();
}

export async function scoreTransaction(
  transaction: TransactionInput,
): Promise<ScoreResponse> {
  if (inBrowser) return (await import("./browser")).score(transaction);
  const response = await fetch(`${API_BASE_URL}/score`, {
    method: "POST",
    signal: AbortSignal.timeout(15000),

    headers: {
      "Content-Type": "application/json",
      Accept: "application/json",
    },

    body: JSON.stringify(transaction),
  });

  if (!response.ok) {
    const { detail } = await response.json().catch(() => ({}));
    throw new Error(
      Array.isArray(detail)
        ? detail.map((e) => e.loc.slice(1).join(" ") + " " + e.msg).join(". ")
        : detail || `Scoring failed (${response.status})`,
    );
  }

  return response.json();
}

export async function getAnalytics(): Promise<AnalyticsResponse> {
  if (inBrowser) return (await import("./browser")).analytics();
  const response = await fetch(`${API_BASE_URL}/analytics`, {
    signal: AbortSignal.timeout(10000),
  });

  if (!response.ok) {
    throw new Error(`Analytics request failed: ${response.status}`);
  }

  return response.json();
}
