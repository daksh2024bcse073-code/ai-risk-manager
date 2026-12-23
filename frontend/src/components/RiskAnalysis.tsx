import {
  ArrowRight,
  ChevronDown,
  ScanLine,
  SlidersHorizontal,
  CreditCard,
  CircleCheck,
  TriangleAlert,
  RotateCcw,
  Activity,
} from "lucide-react";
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
        customer_avg_amount_prior: routine.customer_avg_amount_prior,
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
        err instanceof TypeError
          ? "Cannot reach the scoring API. Check the connection and try again."
          : err instanceof Error
            ? err.message
            : "Unable to reach the scoring API",
      );
    } finally {
      if (window.matchMedia("(max-width: 850px)").matches)
        requestAnimationFrame(() =>
          document
            .getElementById("assessment")
            ?.scrollIntoView({ block: "center" }),
        );

      setBusy(false);
    }
  }
  function numeric([
    key,
    label,
    min = 0,
    max,
    step = "1",
  ]: (typeof fields)[number]) {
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

          value={inactive ? "" : values[key]}
          onChange={(e) =>
            update(key, e.target.value === "" ? "" : Number(e.target.value))
          }
        />
      </label>
    );
  }
  const probability = result && result.fraud_probability * 100;
  return (
    <div className="workspace">
      <form
        className="panel"
        onSubmit={submit}
        onInvalid={(e) => {
          const group = (e.target as HTMLElement).closest("details");
          if (group) group.open = true;
        }}
      >
        <fieldset disabled={busy} className="min-w-0">
          <div className="row">
            <h3>
              <CreditCard />
              Transaction details
            </h3>
            <button
              type="button"
              className="reset"
              onClick={() => change(routine)}
            >
              <RotateCcw size={14} />
              Reset
            </button>
          </div>
          <div className="examples">
            {(
              [
                ["Routine", routine, CircleCheck],
                ["Suspicious", suspicious, TriangleAlert],
              ] as const
            ).map(([name, preset, Icon]) => (
              <button
                type="button"
                key={name}
                aria-pressed={values === preset}
                onClick={() => change(preset)}
              >
                <Icon size={16} />
                {name} example
              </button>
            ))}
          </div>
          <div className="inputs">
            {numeric(fields[0])}
            <label>
              Payment method
              <select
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
                value={values.country}
                onChange={(e) => update("country", e.target.value)}
              >
                {["IN", "US", "GB", "SG", "AU", "AE"].map((c) => (
                  <option key={c}>{c}</option>
                ))}
              </select>
            </label>

            {numeric(fields[4])}
            <label>
              Day (UTC)
              <select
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

            {numeric(fields[3])}
            {numeric(fields[2])}
            {numeric(fields[1])}
            {numeric(fields[5])}
          </div>
          <details>
            <summary>
              <SlidersHorizontal size={17} />
              Advanced signals
              <ChevronDown size={18} />
            </summary>
            <p>
              Counts exclude this payment. Set prior transactions to zero for a
              first payment.
            </p>
            <div className="inputs">{fields.slice(6).map(numeric)}</div>
            <div className="flags">
              {" "}
              {flags.map(([key, label]) => (
                <label key={key}>
                  <input
                    type="checkbox"
                    className="mr-2 accent-indigo-600"
                    disabled={first}
                    checked={Boolean(values[key])}
                    onChange={(e) => update(key, Number(e.target.checked))}
                  />
                  {label}
                </label>
              ))}
            </div>
          </details>
          <button className="primary">
            <ScanLine size={19} />
            {busy ? "Scoring…" : "Analyze risk"}
            <ArrowRight size={18} />
          </button>
        </fieldset>
      </form>
      <aside>
        <div className="snapshot">
          <svg
            aria-hidden="true"
            viewBox="0 0 400 160"
            preserveAspectRatio="none"
          >
            {Array.from({ length: 44 }, (_, i) => (
              <path
                key={i}
                d={`M 0 ${150 + i} C 165 ${200 - i * 2}, 190 ${20 + i * 4}, 300 ${85 + i} S 390 ${-40 + i * 4}, 460 10`}
              />
            ))}
          </svg>
          <span>Transaction amount</span>
          <strong>
            {values.amount
              ? "₹" +
                Number(values.amount).toLocaleString("en-IN", {
                  minimumFractionDigits: 2,
                })
              : "—"}
          </strong>
          <span>
            {first
              ? "First transaction"
              : values.customer_avg_amount_prior > 0 && values.amount > 0
                ? (values.amount / values.customer_avg_amount_prior).toFixed(
                    2,
                  ) + "× prior average"
                : ""}
          </span>
        </div>
        <section id="assessment" className="panel" aria-live="polite">
          <h3>
            <Activity />
            Risk assessment
          </h3>
          <div className="meter">
            <svg viewBox="0 0 220 120" aria-hidden="true">
              {Array.from({ length: 49 }, (_, i) => (
                <path
                  key={i}
                  transform={`rotate(${i * 3.75} 110 110)`}
                  d="M10 110H25"
                  stroke={
                    probability === undefined ||
                    i >= Math.round(probability * 0.49)
                      ? "#e2e4f0"
                      : "#6254ed"
                  }
                  strokeWidth="4"
                  strokeLinecap="round"
                />
              ))}
            </svg>
            <strong>
              {probability === undefined ? "—" : probability.toFixed(2) + "%"}
            </strong>
            Fraud probability
          </div>
          {error ? (
            <p role="alert">{error}</p>
          ) : result ? (
            <>
              <b className={result.action}>{result.action}</b>
              <p>{result.reason}</p>
              <p>
                Risk score {result.risk_score.toFixed(4)} · Threshold{" "}
                {result.threshold_used.toFixed(2)}
              </p>
              <p>
                Decisions use the weighted score. Probability is calibrated
                separately on synthetic data.
              </p>
            </>
          ) : (
            <>
              <b>{busy ? "Analyzing…" : "Awaiting analysis"}</b>
              <p>Run a check to see the model’s recommendation.</p>
            </>
          )}
        </section>
      </aside>
    </div>
  );
}
