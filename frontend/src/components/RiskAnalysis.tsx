import { useState } from "react";
import {
  scoreTransaction,
  type ScoreResponse,
  type TransactionInput,
} from "../lib/api";

const routine: TransactionInput = {
  transaction_ref: "",
  amount: 1500,
  customer_avg_amount_prior: 1400,
  account_age_days: 260,
  customer_txn_count_prior: 30,
  hour_of_day: 14,
  day_of_week: 2,
  country: "IN",
  payment_method: "upi",
  velocity_count_10min: 0,
  velocity_count_1h: 1,
  failed_attempts_10min: 0,
  failed_ratio_30d: 0,
  prior_confirmed_fraud_count: 0,
  device_prior_distinct_customers: 0,
  card_prior_distinct_customers: 0,
  ip_prior_distinct_customers: 0,
  is_new_device_for_customer: 0,
  is_new_card_for_customer: 0,
  is_new_ip_for_customer: 0,
  country_mismatch_prior: 0,
};
const suspicious = {
  ...routine,
  amount: 7369.17,
  customer_avg_amount_prior: 16989.58,
  account_age_days: 830,
  customer_txn_count_prior: 76,
  hour_of_day: 15,
  day_of_week: 4,
  country: "AU",
  payment_method: "card",
  velocity_count_10min: 4,
  velocity_count_1h: 6,
  failed_attempts_10min: 2,
  failed_ratio_30d: 0.4444,
  prior_confirmed_fraud_count: 8,
  device_prior_distinct_customers: 5,
  card_prior_distinct_customers: 5,
  ip_prior_distinct_customers: 5,
  country_mismatch_prior: 1,
};
type Key = keyof TransactionInput;
const fields: [Key, string, number?, number?, string?][] = [
  ["amount", "Amount (₹)", 0.01, undefined, "any"],
  ["customer_avg_amount_prior", "Prior average (₹)", 0.01, undefined, "any"],
  ["customer_txn_count_prior", "Prior transactions"],
  ["account_age_days", "Account age in days", 0, undefined, "any"],
  ["hour_of_day", "Hour (UTC)", 0, 23],
  ["velocity_count_1h", "Transactions in 1 hour"],
  ["velocity_count_10min", "Transactions in 10 min"],
  ["failed_attempts_10min", "Failures in 10 min"],
  ["failed_ratio_30d", "30-day failure ratio (0–1)", 0, 1, "any"],
  ["prior_confirmed_fraud_count", "Confirmed prior frauds"],
  ["device_prior_distinct_customers", "Other device users"],
  ["card_prior_distinct_customers", "Other card users"],
  ["ip_prior_distinct_customers", "Other IP users"],
];
const flags: [Key, string][] = [
  ["is_new_device_for_customer", "New device"],
  ["is_new_card_for_customer", "New card"],
  ["is_new_ip_for_customer", "New IP"],
  ["country_mismatch_prior", "Country changed"],
];
const control =
  "mt-2 w-full rounded-xl border border-white/15 bg-slate-950 px-3 py-2.5 text-sm text-white focus:outline-cyan-400";
const button =
  "rounded-xl border border-white/15 px-4 py-2 text-sm hover:border-cyan-400";

export default function RiskAnalysis() {
  const [values, setValues] = useState<TransactionInput>(routine);
  const [result, setResult] = useState<ScoreResponse>();
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const first = values.customer_txn_count_prior === 0;
  function change(next: TransactionInput) {
    setValues(next);
    setResult(undefined);
    setError("");
  }
  function update(key: Key, value: number | string) {
    const next = { ...values, [key]: value };
    if (key === "customer_txn_count_prior" && value === 0) {
      Object.assign(next, {
        velocity_count_1h: 0,
        velocity_count_10min: 0,
        failed_attempts_10min: 0,
        failed_ratio_30d: 0,
        prior_confirmed_fraud_count: 0,
        country_mismatch_prior: 0,
        is_new_device_for_customer: 1,
        is_new_card_for_customer: 1,
        is_new_ip_for_customer: 1,
      });
    }
    change(next);
  }
  async function submit(event: React.FormEvent) {
    event.preventDefault();
    setBusy(true);
    setResult(undefined);
    setError("");
    try {
      setResult(
        await scoreTransaction({
          ...values,
          transaction_ref: "TXN_" + crypto.randomUUID(),
        }),
      );
      window.dispatchEvent(new Event("risk-scored"));
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Unable to reach the scoring API",
      );
    } finally {
      setBusy(false);
    }
  }
  return (
    <form
      onSubmit={submit}
      className="rounded-3xl border border-white/10 bg-[#0c1322] p-5 md:p-7"
    >
      <fieldset disabled={busy} className="min-w-0">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <h2 className="text-xl font-semibold">Check a transaction</h2>
          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              className={button}
              onClick={() => change(routine)}
            >
              Routine example
            </button>
            <button
              type="button"
              className={button}
              onClick={() => change(suspicious)}
            >
              Suspicious example
            </button>
          </div>
        </div>
        <p className="my-4 text-sm text-slate-400">
          Edit the example values. Counts exclude the current transaction.
        </p>
        <div className="grid gap-4 text-xs text-slate-300 sm:grid-cols-2 xl:grid-cols-4">
          {fields.map(([key, label, min = 0, max, step = "1"]) => {
            const inactive =
              first && /^(customer_avg|velocity|failed|prior_)/.test(key);
            return (
              <label key={key}>
                {label}
                <input
                  required
                  type="number"
                  min={min}
                  max={max}
                  step={step}
                  disabled={inactive}
                  className={control + " disabled:opacity-40"}
                  value={inactive ? "" : values[key]}
                  onChange={(e) =>
                    update(
                      key,
                      e.target.value === "" ? "" : Number(e.target.value),
                    )
                  }
                />
              </label>
            );
          })}
          <label>
            Day (UTC)
            <select
              className={control}
              value={values.day_of_week}
              onChange={(e) => update("day_of_week", Number(e.target.value))}
            >
              {[
                "Monday",
                "Tuesday",
                "Wednesday",
                "Thursday",
                "Friday",
                "Saturday",
                "Sunday",
              ].map((day, i) => (
                <option key={day} value={i}>
                  {day}
                </option>
              ))}
            </select>
          </label>
          <label>
            Payment method
            <select
              className={control}
              value={values.payment_method}
              onChange={(e) => update("payment_method", e.target.value)}
            >
              {["upi", "card", "netbanking", "wallet"].map((m) => (
                <option key={m} value={m}>
                  {m.toUpperCase()}
                </option>
              ))}
            </select>
          </label>
          <label>
            Country
            <select
              className={control}
              value={values.country}
              onChange={(e) => update("country", e.target.value)}
            >
              {["IN", "US", "GB", "SG", "AU", "AE"].map((c) => (
                <option key={c}>{c}</option>
              ))}
            </select>
          </label>
        </div>
        <div className="my-6 flex flex-wrap gap-5 text-sm">
          {flags.map(([key, label]) => (
            <label key={key}>
              <input
                type="checkbox"
                className="mr-2 accent-cyan-400"
                disabled={first}
                checked={Boolean(values[key])}
                onChange={(e) => update(key, Number(e.target.checked))}
              />
              {label}
            </label>
          ))}
        </div>
        <div className="flex flex-wrap items-center gap-5">
          <button className="rounded-xl bg-cyan-300 px-6 py-3 font-semibold text-slate-950 disabled:opacity-60">
            {busy ? "Scoring…" : "Analyze risk"}
          </button>
          <span className="text-sm text-slate-400">
            {first
              ? "First transaction"
              : values.customer_avg_amount_prior > 0 && values.amount > 0
                ? (values.amount / values.customer_avg_amount_prior).toFixed(
                    2,
                  ) + "× prior average"
                : ""}
          </span>
        </div>
      </fieldset>
      {error && (
        <p role="alert" className="mt-4 text-rose-300">
          {error}
        </p>
      )}
      {result && (
        <div
          role="status"
          className="mt-6 rounded-xl border border-white/10 bg-slate-950 p-5"
        >
          <div className="flex flex-wrap justify-between gap-2 text-xl font-semibold">
            <span
              className={
                {
                  APPROVE: "text-emerald-300",
                  REVIEW: "text-amber-300",
                  BLOCK: "text-rose-300",
                }[result.action]
              }
            >
              {result.action}
            </span>
            <span>
              {(100 * result.fraud_probability).toFixed(2)}% estimated fraud
              probability
            </span>
          </div>
          <p className="mt-3 text-sm text-slate-300">
            Risk score {result.risk_score.toFixed(4)} · Decision threshold{" "}
            {result.threshold_used.toFixed(2)}. {result.reason}
          </p>
          <p className="mt-2 text-xs text-slate-400">
            The policy uses a class-weighted score. The percentage is calibrated
            on synthetic data. No payment is processed.
          </p>
        </div>
      )}
    </form>
  );
}
