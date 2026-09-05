import { useState } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  Loader2,
  ShieldAlert,
  Sparkles,
} from "lucide-react";

import {
  scoreTransaction,
  type ScoreResponse,
  type TransactionInput,
} from "../lib/api";


const safeExample: TransactionInput = {
  transaction_ref: "TXN_172072",
  amount: 3265.99,
  hour_of_day: 1,
  day_of_week: 6,
  is_weekend: 1,
  is_night: 1,
  account_age_days: 60.06489592965277,
  customer_txn_count_prior: 14,
  customer_avg_amount_prior: 65454.9,
  amount_to_avg_ratio: 0.0498967991701155,
  is_first_transaction: 0,
  velocity_count_10min: 0,
  velocity_count_1h: 0,
  failed_attempts_10min: 0,
  failed_ratio_30d: 0.25,
  device_prior_distinct_customers: 0,
  card_prior_distinct_customers: 0,
  ip_prior_distinct_customers: 0,
  is_new_device_for_customer: 0,
  is_new_card_for_customer: 0,
  is_new_ip_for_customer: 0,
  country_mismatch_prior: 0,
  prior_confirmed_fraud_count: 2,
  payment_method: "wallet",
  country: "IN",
};

const riskyExample: TransactionInput = {
  transaction_ref: "TXN_111621",
  amount: 7369.17,
  hour_of_day: 15,
  day_of_week: 4,
  is_weekend: 0,
  is_night: 0,
  account_age_days: 830.6329965531365,
  customer_txn_count_prior: 76,
  customer_avg_amount_prior: 16989.579078947365,
  amount_to_avg_ratio: 0.4337464728088235,
  is_first_transaction: 0,
  velocity_count_10min: 4,
  velocity_count_1h: 6,
  failed_attempts_10min: 2,
  failed_ratio_30d: 0.4444444444444444,
  device_prior_distinct_customers: 5,
  card_prior_distinct_customers: 5,
  ip_prior_distinct_customers: 5,
  is_new_device_for_customer: 0,
  is_new_card_for_customer: 0,
  is_new_ip_for_customer: 0,
  country_mismatch_prior: 1,
  prior_confirmed_fraud_count: 8,
  payment_method: "card",
  country: "AU",
};

const initialTransaction: TransactionInput = safeExample;


export default function RiskAnalysis() {
  const [transaction, setTransaction] =
    useState<TransactionInput>(initialTransaction);

  const [result, setResult] =
    useState<ScoreResponse | null>(null);

  const [loading, setLoading] =
    useState(false);

  const [error, setError] =
    useState<string | null>(null);


  function updateField(
    field: keyof TransactionInput,
    value: string,
  ) {
    setTransaction((previous) => ({
      ...previous,

      [field]:
        field === "transaction_ref" ||
        field === "payment_method" ||
        field === "country"
          ? value
          : Number(value),
    }));
  }


  async function handleAnalyze() {
    try {
      setLoading(true);
      setError(null);
      setResult(null);

      const response =
        await scoreTransaction(transaction);

      setResult(response);

    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to analyze transaction.",
      );

    } finally {
      setLoading(false);
    }
  }


  function loadSafeExample() {
    setTransaction(safeExample);
    setResult(null);
  }


  function loadRiskyExample() {
    setTransaction(riskyExample);
    setResult(null);
  }


  const actionStyles = {
    APPROVE: {
      color: "text-emerald-400",
      bg: "bg-emerald-400/10",
      border: "border-emerald-400/20",
      icon: <CheckCircle2 size={28} />,
    },

    REVIEW: {
      color: "text-amber-400",
      bg: "bg-amber-400/10",
      border: "border-amber-400/20",
      icon: <AlertTriangle size={28} />,
    },

    BLOCK: {
      color: "text-rose-400",
      bg: "bg-rose-400/10",
      border: "border-rose-400/20",
      icon: <ShieldAlert size={28} />,
    },
  };


  return (
    <div>

      {/* Header */}
      <section className="mb-8">
        <div className="inline-flex items-center gap-2 rounded-full border border-cyan-400/20 bg-cyan-400/10 px-3 py-1 text-xs text-cyan-300">
          <Sparkles size={13} />
          Live ML Inference
        </div>

        <h1 className="mt-4 text-3xl font-semibold">
          Transaction Risk Analysis
        </h1>

        <p className="mt-2 max-w-2xl text-sm leading-relaxed text-slate-400">
          Submit transaction features to the production XGBoost fraud
          detection model and receive a real-time risk assessment.
        </p>
      </section>


      <div className="grid gap-6 xl:grid-cols-[1.4fr_0.9fr]">

        {/* Input Panel */}
        <div className="rounded-2xl border border-white/10 bg-[#111827]/70 p-6">

          <div className="mb-6 flex flex-wrap items-center justify-between gap-4">

            <div>
              <h2 className="font-medium">
                Transaction Features
              </h2>

              <p className="mt-1 text-xs text-slate-500">
                Configure the transaction to analyze.
              </p>
            </div>


            <div className="flex gap-2">

              <button
                onClick={loadSafeExample}
                className="rounded-lg border border-white/10 bg-white/[0.03] px-3 py-2 text-xs text-slate-300 transition hover:bg-white/[0.07]"
              >
                Load Safe Example
              </button>


              <button
                onClick={loadRiskyExample}
                className="rounded-lg border border-rose-400/20 bg-rose-400/10 px-3 py-2 text-xs text-rose-300 transition hover:bg-rose-400/20"
              >
                Load Risky Example
              </button>

            </div>

          </div>


          {/* Basic Transaction */}
          <div className="mb-7">

            <p className="mb-4 text-xs font-medium uppercase tracking-wider text-cyan-400">
              Transaction Details
            </p>

            <div className="grid gap-4 md:grid-cols-2">

              <Input
                label="Transaction Reference"
                value={transaction.transaction_ref}
                onChange={(value) =>
                  updateField("transaction_ref", value)
                }
              />

              <Input
                label="Amount"
                type="number"
                value={transaction.amount}
                onChange={(value) =>
                  updateField("amount", value)
                }
              />

              <Input
                label="Hour of Day"
                type="number"
                value={transaction.hour_of_day}
                onChange={(value) =>
                  updateField("hour_of_day", value)
                }
              />

              <Input
                label="Day of Week"
                type="number"
                value={transaction.day_of_week}
                onChange={(value) =>
                  updateField("day_of_week", value)
                }
              />

              <Input
                label="Payment Method"
                value={transaction.payment_method}
                onChange={(value) =>
                  updateField("payment_method", value)
                }
              />

              <Input
                label="Country"
                value={transaction.country}
                onChange={(value) =>
                  updateField("country", value)
                }
              />

            </div>
          </div>


          {/* Behavioral Features */}
          <div className="mb-7">

            <p className="mb-4 text-xs font-medium uppercase tracking-wider text-cyan-400">
              Behavioral Features
            </p>

            <div className="grid gap-4 md:grid-cols-2">

              <Input
                label="Account Age (Days)"
                type="number"
                value={transaction.account_age_days}
                onChange={(value) =>
                  updateField("account_age_days", value)
                }
              />

              <Input
                label="Previous Transactions"
                type="number"
                value={transaction.customer_txn_count_prior}
                onChange={(value) =>
                  updateField("customer_txn_count_prior", value)
                }
              />

              <Input
                label="Customer Average Amount"
                type="number"
                value={transaction.customer_avg_amount_prior}
                onChange={(value) =>
                  updateField(
                    "customer_avg_amount_prior",
                    value,
                  )
                }
              />

              <Input
                label="Amount / Average Ratio"
                type="number"
                value={transaction.amount_to_avg_ratio}
                onChange={(value) =>
                  updateField(
                    "amount_to_avg_ratio",
                    value,
                  )
                }
              />

              <Input
                label="10 Minute Velocity"
                type="number"
                value={transaction.velocity_count_10min}
                onChange={(value) =>
                  updateField(
                    "velocity_count_10min",
                    value,
                  )
                }
              />

              <Input
                label="1 Hour Velocity"
                type="number"
                value={transaction.velocity_count_1h}
                onChange={(value) =>
                  updateField(
                    "velocity_count_1h",
                    value,
                  )
                }
              />

              <Input
                label="Failed Attempts (10 min)"
                type="number"
                value={transaction.failed_attempts_10min}
                onChange={(value) =>
                  updateField(
                    "failed_attempts_10min",
                    value,
                  )
                }
              />

              <Input
                label="Failed Ratio (30 days)"
                type="number"
                step="0.01"
                value={transaction.failed_ratio_30d}
                onChange={(value) =>
                  updateField(
                    "failed_ratio_30d",
                    value,
                  )
                }
              />

            </div>
          </div>


          {/* Risk Signals */}
          <div>

            <p className="mb-4 text-xs font-medium uppercase tracking-wider text-cyan-400">
              Risk Signals
            </p>

            <div className="grid gap-4 md:grid-cols-2">

              <ToggleInput
                label="Weekend Transaction"
                value={transaction.is_weekend}
                onChange={(value) =>
                  updateField("is_weekend", value)
                }
              />

              <ToggleInput
                label="Night Transaction"
                value={transaction.is_night}
                onChange={(value) =>
                  updateField("is_night", value)
                }
              />

              <ToggleInput
                label="New Device"
                value={transaction.is_new_device_for_customer}
                onChange={(value) =>
                  updateField(
                    "is_new_device_for_customer",
                    value,
                  )
                }
              />

              <ToggleInput
                label="New Card"
                value={transaction.is_new_card_for_customer}
                onChange={(value) =>
                  updateField(
                    "is_new_card_for_customer",
                    value,
                  )
                }
              />

              <ToggleInput
                label="New IP Address"
                value={transaction.is_new_ip_for_customer}
                onChange={(value) =>
                  updateField(
                    "is_new_ip_for_customer",
                    value,
                  )
                }
              />

              <ToggleInput
                label="Country Mismatch"
                value={transaction.country_mismatch_prior}
                onChange={(value) =>
                  updateField(
                    "country_mismatch_prior",
                    value,
                  )
                }
              />

            </div>
          </div>


          <button
            onClick={handleAnalyze}
            disabled={loading}
            className="mt-8 flex w-full items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-cyan-500 to-blue-600 px-5 py-3 text-sm font-medium text-white transition hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-50"
          >

            {loading ? (
              <>
                <Loader2
                  size={17}
                  className="animate-spin"
                />
                Running Fraud Analysis...
              </>
            ) : (
              <>
                <Sparkles size={17} />
                Analyze Transaction
              </>
            )}

          </button>

        </div>


        {/* Results Panel */}
        <div className="h-fit rounded-2xl border border-white/10 bg-[#111827]/70 p-6">

          <h2 className="font-medium">
            Risk Assessment
          </h2>

          <p className="mt-1 text-xs text-slate-500">
            Production model decision output
          </p>


          {!result && !loading && !error && (

            <div className="flex min-h-[420px] flex-col items-center justify-center text-center">

              <div className="mb-4 rounded-2xl bg-cyan-400/10 p-5 text-cyan-400">
                <ShieldAlert size={34} />
              </div>

              <p className="text-sm text-slate-300">
                Ready for analysis
              </p>

              <p className="mt-2 max-w-xs text-xs leading-relaxed text-slate-500">
                Configure transaction features and submit them
                to the production fraud detection model.
              </p>

            </div>

          )}


          {loading && (

            <div className="flex min-h-[420px] flex-col items-center justify-center">

              <Loader2
                size={35}
                className="animate-spin text-cyan-400"
              />

              <p className="mt-5 text-sm text-slate-400">
                Running XGBoost inference...
              </p>

            </div>

          )}


          {error && (

            <div className="mt-8 rounded-xl border border-rose-400/20 bg-rose-400/10 p-4">

              <p className="text-sm text-rose-300">
                Analysis Failed
              </p>

              <p className="mt-2 text-xs text-rose-200/70">
                {error}
              </p>

            </div>

          )}


          {result && (

            <div className="mt-8 space-y-5">

              {/* Probability */}
              <div className="rounded-xl bg-white/[0.03] p-5">

                <p className="text-xs text-slate-500">
                  Fraud Probability
                </p>

                <p className="mt-2 text-4xl font-semibold">

                  {(result.fraud_probability * 100).toFixed(2)}

                  <span className="ml-1 text-lg text-slate-500">
                    %
                  </span>

                </p>


                <div className="mt-5 h-2 overflow-hidden rounded-full bg-white/10">

                  <div
                    className="h-full rounded-full bg-gradient-to-r from-cyan-400 via-amber-400 to-rose-500"
                    style={{
                      width: `${Math.min(
                        result.fraud_probability * 100,
                        100,
                      )}%`,
                    }}
                  />

                </div>

              </div>


              {/* Decision */}
              <div
                className={`rounded-xl border p-5 ${
                  actionStyles[result.action].bg
                } ${
                  actionStyles[result.action].border
                }`}
              >

                <div className="flex items-center gap-4">

                  <div
                    className={
                      actionStyles[result.action].color
                    }
                  >
                    {actionStyles[result.action].icon}
                  </div>


                  <div>

                    <p className="text-xs text-slate-500">
                      Recommended Action
                    </p>

                    <p
                      className={`mt-1 text-xl font-semibold ${
                        actionStyles[result.action].color
                      }`}
                    >
                      {result.action}
                    </p>

                  </div>

                </div>

              </div>


              {/* Risk Level */}
              <div className="rounded-xl bg-white/[0.03] p-5">

                <div className="flex justify-between">

                  <div>

                    <p className="text-xs text-slate-500">
                      Risk Level
                    </p>

                    <p className="mt-1 font-medium">
                      {result.risk_level}
                    </p>

                  </div>


                  <div className="text-right">

                    <p className="text-xs text-slate-500">
                      Model
                    </p>

                    <p className="mt-1 font-medium uppercase text-cyan-300">
                      {result.model}
                    </p>

                  </div>

                </div>

              </div>


              {/* Reason */}
              <div className="rounded-xl border border-white/10 bg-white/[0.02] p-5">

                <p className="text-xs font-medium text-slate-400">
                  Decision Explanation
                </p>

                <p className="mt-3 text-sm leading-relaxed text-slate-300">
                  {result.reason}
                </p>

              </div>

            </div>

          )}

        </div>

      </div>

    </div>
  );
}


function Input({
  label,
  value,
  onChange,
  type = "text",
  step,
}: {
  label: string;
  value: string | number;
  onChange: (value: string) => void;
  type?: string;
  step?: string;
}) {
  return (
    <label>

      <span className="mb-2 block text-xs text-slate-500">
        {label}
      </span>

      <input
        type={type}
        step={step}
        value={value}
        onChange={(event) =>
          onChange(event.target.value)
        }
        className="w-full rounded-lg border border-white/10 bg-[#0b1220] px-3 py-2.5 text-sm text-white outline-none transition placeholder:text-slate-600 focus:border-cyan-400/50"
      />

    </label>
  );
}


function ToggleInput({
  label,
  value,
  onChange,
}: {
  label: string;
  value: number;
  onChange: (value: string) => void;
}) {
  return (
    <div className="flex items-center justify-between rounded-lg border border-white/10 bg-[#0b1220] px-4 py-3">

      <span className="text-sm text-slate-300">
        {label}
      </span>


      <button
        type="button"
        onClick={() =>
          onChange(value === 1 ? "0" : "1")
        }
        className={`relative h-6 w-11 rounded-full transition ${
          value === 1
            ? "bg-cyan-500"
            : "bg-slate-700"
        }`}
      >

        <span
          className={`absolute top-1 h-4 w-4 rounded-full bg-white transition ${
            value === 1
              ? "left-6"
              : "left-1"
          }`}
        />

      </button>

    </div>
  );
}