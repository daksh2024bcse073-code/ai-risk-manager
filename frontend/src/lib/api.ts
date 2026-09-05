const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL ?? "http://127.0.0.1:8000";


export interface HealthResponse {
  status: string;
  service: string;
  model: string;
}


export interface ModelInfoResponse {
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
  is_weekend: number;
  is_night: number;
  account_age_days: number;
  customer_txn_count_prior: number;
  customer_avg_amount_prior: number;
  amount_to_avg_ratio: number;
  is_first_transaction: number;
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
  fraud_probability: number;
  action: "APPROVE" | "REVIEW" | "BLOCK";
  risk_level: "LOW" | "HIGH" | "CRITICAL";
  threshold_used: number;
  reason: string;
}


export interface TransactionActivity {
  time: string;
  transactions: number;
}


export interface AnalyticsResponse {
  total_transactions: number;

  approved_transactions: number;
  review_transactions: number;
  blocked_transactions: number;

  detection_rate: number;
  roc_auc: number;
  fraud_growth: number;

  transaction_activity: TransactionActivity[];

  risk_distribution?: {
    low: number;
    high: number;
    critical: number;
  };
}


export async function getHealth(): Promise<HealthResponse> {
  const response = await fetch(`${API_BASE_URL}/health`);

  if (!response.ok) {
    throw new Error(
      `Health check failed: ${response.status}`
    );
  }

  return response.json();
}


export async function getModelInfo(): Promise<ModelInfoResponse> {
  const response = await fetch(`${API_BASE_URL}/model-info`);

  if (!response.ok) {
    throw new Error(
      `Model info request failed: ${response.status}`
    );
  }

  return response.json();
}


export async function scoreTransaction(
  transaction: TransactionInput,
): Promise<ScoreResponse> {
  const response = await fetch(
    `${API_BASE_URL}/score`,
    {
      method: "POST",

      headers: {
        "Content-Type": "application/json",
        Accept: "application/json",
      },

      body: JSON.stringify(transaction),
    },
  );

  if (!response.ok) {
    const error = await response.text();

    throw new Error(
      error || `Scoring failed: ${response.status}`
    );
  }

  return response.json();
}


export async function getAnalytics(): Promise<AnalyticsResponse> {
  const response = await fetch(
    `${API_BASE_URL}/analytics`
  );

  if (!response.ok) {
    throw new Error(
      `Analytics request failed: ${response.status}`
    );
  }

  return response.json();
}