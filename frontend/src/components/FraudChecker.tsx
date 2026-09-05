import { useState } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  Loader2,
  ShieldAlert,
} from "lucide-react";

import {
  scoreTransaction,
  type ScoreResponse,
  type TransactionInput,
} from "../lib/api";

const initialTransaction: TransactionInput = {
  transaction_ref: `WEB_TXN_${Date.now()}`,
  amount: 5000,
  hour_of_day: 23,
  day_of_week: 6,
  is_weekend: 1,
  is_night: 1,
  account_age_days: 2,
  customer_txn_count_prior: 1,
  customer_avg_amount_prior: 500,
  amount_to_avg_ratio: 10,
  is_first_transaction: 0,
  velocity_count_10min: 5,
  velocity_count_1h: 12,
  failed_attempts_10min: 2,
  failed_ratio_30d: 0.3,
  device_prior_distinct_customers: 4,
  card_prior_distinct_customers: 3,
  ip_prior_distinct_customers: 5,
  is_new_device_for_customer: 1,
  is_new_card_for_customer: 1,
  is_new_ip_for_customer: 1,
  country_mismatch_prior: 1,
  prior_confirmed_fraud_count: 0,
  payment_method: "card",
  country: "US",
};

export default function FraudChecker() {
  const [amount, setAmount] = useState(5000);
  const [velocity, setVelocity] = useState(12);
  const [accountAge, setAccountAge] = useState(2);

  const [result, setResult] = useState<ScoreResponse | null>(null);
  const [loading, setLoading] = useState(false);

  async function handleCheck() {
    setLoading(true);
    setResult(null);

    try {
      const transaction: TransactionInput = {
        ...initialTransaction,
        transaction_ref: `WEB_TXN_${Date.now()}`,
        amount,
        velocity_count_1h: velocity,
        account_age_days: accountAge,
      };

      const response = await scoreTransaction(transaction);
      setResult(response);
    } catch (error) {
      console.error(error);
      alert("Could not connect to the AI Risk Manager API.");
    } finally {
      setLoading(false);
    }
  }

  const isBlocked = result?.action === "BLOCK";
  const isReview = result?.action === "REVIEW";

  return (
    <div className="rounded-2xl border border-white/10 bg-[#111827]/70 p-6">
      <div className="mb-6 flex items-center justify-between">
        <div>
          <h2 className="font-medium text-white">
            Live Fraud Checker
          </h2>
          <p className="mt-1 text-xs text-slate-500">
            Test a transaction against the production ML model
          </p>
        </div>

        <div className="rounded-lg bg-cyan-400/10 p-2 text-cyan-300">
          <ShieldAlert size={20} />
        </div>
      </div>

      <div className="grid gap-4 md:grid-cols-3">
        <div>
          <label className="mb-2 block text-xs text-slate-400">
            Transaction Amount
          </label>
          <input
            type="number"
            value={amount}
            onChange={(e) => setAmount(Number(e.target.value))}
            className="w-full rounded-xl border border-white/10 bg-black/20 px-3 py-2.5 text-sm text-white outline-none transition focus:border-cyan-400/50"
          />
        </div>

        <div>
          <label className="mb-2 block text-xs text-slate-400">
            Transactions / Hour
          </label>
          <input
            type="number"
            value={velocity}
            onChange={(e) => setVelocity(Number(e.target.value))}
            className="w-full rounded-xl border border-white/10 bg-black/20 px-3 py-2.5 text-sm text-white outline-none transition focus:border-cyan-400/50"
          />
        </div>

        <div>
          <label className="mb-2 block text-xs text-slate-400">
            Account Age (Days)
          </label>
          <input
            type="number"
            value={accountAge}
            onChange={(e) => setAccountAge(Number(e.target.value))}
            className="w-full rounded-xl border border-white/10 bg-black/20 px-3 py-2.5 text-sm text-white outline-none transition focus:border-cyan-400/50"
          />
        </div>
      </div>

      <button
        onClick={handleCheck}
        disabled={loading}
        className="mt-5 flex w-full items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-cyan-500 to-blue-600 py-3 text-sm font-medium text-white shadow-lg shadow-cyan-500/20 transition hover:brightness-110 disabled:opacity-60"
      >
        {loading ? (
          <>
            <Loader2 size={18} className="animate-spin" />
            Analyzing Transaction...
          </>
        ) : (
          <>
            <ShieldAlert size={18} />
            Analyze Transaction
          </>
        )}
      </button>

      {result && (
        <div
          className={`mt-5 rounded-xl border p-4 ${
            isBlocked
              ? "border-rose-500/30 bg-rose-500/10"
              : isReview
                ? "border-amber-500/30 bg-amber-500/10"
                : "border-emerald-500/30 bg-emerald-500/10"
          }`}
        >
          <div className="flex items-center gap-3">
            {isBlocked || isReview ? (
              <AlertTriangle
                className={isBlocked ? "text-rose-400" : "text-amber-400"}
              />
            ) : (
              <CheckCircle2 className="text-emerald-400" />
            )}

            <div>
              <p className="text-sm font-medium text-white">
                {result.action} — {result.risk_level} RISK
              </p>

              <p className="mt-1 text-xs text-slate-400">
                Fraud probability:{" "}
                <span className="font-semibold text-white">
                  {(result.fraud_probability * 100).toFixed(2)}%
                </span>
              </p>
            </div>
          </div>

          <p className="mt-3 text-xs leading-relaxed text-slate-400">
            {result.reason}
          </p>
        </div>
      )}
    </div>
  );
}