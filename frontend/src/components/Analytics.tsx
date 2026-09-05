import { useEffect, useState } from "react";
import {
  Activity,
  BarChart3,
  ShieldCheck,
  TrendingUp,
  Wifi,
} from "lucide-react";

import {
  getAnalytics,
  type AnalyticsResponse,
} from "../lib/api";

import TransactionActivityChart from "./TransactionActivityChart";

export default function Analytics() {
  const [analytics, setAnalytics] =
    useState<AnalyticsResponse | null>(null);

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(false);

  useEffect(() => {
    const loadAnalytics = async () => {
      try {
        setLoading(true);
        setError(false);

        const data = await getAnalytics();

        setAnalytics(data);
      } catch (err) {
        console.error("Failed to load analytics:", err);
        setError(true);
      } finally {
        setLoading(false);
      }
    };

    loadAnalytics();
  }, []);

  if (loading) {
    return (
      <div className="flex min-h-[500px] items-center justify-center">
        <div className="flex flex-col items-center gap-4">
          <div className="h-10 w-10 animate-spin rounded-full border-4 border-cyan-400/20 border-t-cyan-400" />

          <p className="text-sm text-slate-400">
            Loading analytics data...
          </p>
        </div>
      </div>
    );
  }

  if (error || !analytics) {
    return (
      <div className="flex min-h-[500px] items-center justify-center">
        <div className="rounded-2xl border border-rose-500/20 bg-rose-500/5 p-8 text-center">
          <p className="text-lg font-semibold text-rose-400">
            Unable to load analytics
          </p>

          <p className="mt-2 text-sm text-slate-400">
            Make sure the backend server is running.
          </p>
        </div>
      </div>
    );
  }

  const totalTransactions = analytics.total_transactions ?? 0;
  const approved = analytics.approved_transactions ?? 0;
  const review = analytics.review_transactions ?? 0;
  const blocked = analytics.blocked_transactions ?? 0;

  const detectionRate =
    analytics.detection_rate ??
    (totalTransactions > 0
      ? ((review + blocked) / totalTransactions) * 100
      : 0);

  const lowRiskPercentage =
    totalTransactions > 0
      ? (approved / totalTransactions) * 100
      : 0;

  const highRiskPercentage =
    totalTransactions > 0
      ? (review / totalTransactions) * 100
      : 0;

  const criticalRiskPercentage =
    totalTransactions > 0
      ? (blocked / totalTransactions) * 100
      : 0;

  const rocAuc = analytics.roc_auc ?? 0.7941;

  return (
    <div className="space-y-8">

      {/* Hero Section */}
      <section className="overflow-hidden rounded-3xl border border-cyan-400/10 bg-gradient-to-br from-cyan-500/10 via-blue-500/5 to-transparent p-8">
        <div className="flex items-center gap-5">

          <div className="flex h-18 w-18 items-center justify-center rounded-2xl border border-cyan-400/20 bg-cyan-400/10">
            <BarChart3
              size={30}
              className="text-cyan-400"
            />
          </div>

          <div>
            <p className="text-xs uppercase tracking-[0.25em] text-cyan-400">
              Production Intelligence
            </p>

            <h1 className="mt-2 text-3xl font-semibold tracking-tight">
              Analytics Dashboard
            </h1>

            <p className="mt-2 text-sm text-slate-400">
              Real-time insights into transaction activity, fraud detection
              performance and risk distribution.
            </p>
          </div>

        </div>
      </section>

      {/* Statistics */}
      <section className="grid gap-5 md:grid-cols-2 xl:grid-cols-4">

        {/* Detection Rate */}
        <div className="rounded-2xl border border-white/10 bg-[#111827]/70 p-6">
          <div className="flex items-center justify-between">

            <p className="text-sm text-slate-400">
              Detection Rate
            </p>

            <div className="rounded-xl bg-cyan-400/10 p-3">
              <ShieldCheck
                size={21}
                className="text-cyan-400"
              />
            </div>

          </div>

          <p className="mt-5 text-3xl font-semibold">
            {detectionRate.toFixed(1)}%
          </p>

          <p className="mt-2 text-xs text-slate-500">
            Fraud detection coverage
          </p>
        </div>

        {/* ROC-AUC */}
        <div className="rounded-2xl border border-white/10 bg-[#111827]/70 p-6">
          <div className="flex items-center justify-between">

            <p className="text-sm text-slate-400">
              Model ROC-AUC
            </p>

            <div className="rounded-xl bg-emerald-400/10 p-3">
              <Activity
                size={21}
                className="text-emerald-400"
              />
            </div>

          </div>

          <p className="mt-5 text-3xl font-semibold">
            {(rocAuc * 100).toFixed(2)}%
          </p>

          <p className="mt-2 text-xs text-slate-500">
            Model validation performance
          </p>
        </div>

        {/* Fraud Growth */}
        <div className="rounded-2xl border border-white/10 bg-[#111827]/70 p-6">
          <div className="flex items-center justify-between">

            <p className="text-sm text-slate-400">
              Fraud Growth
            </p>

            <div className="rounded-xl bg-yellow-400/10 p-3">
              <TrendingUp
                size={21}
                className="text-yellow-400"
              />
            </div>

          </div>

          <p className="mt-5 text-3xl font-semibold">
            {analytics.fraud_growth?.toFixed(1) ?? "0.0"}%
          </p>

          <p className="mt-2 text-xs text-slate-500">
            Compared with previous period
          </p>
        </div>

        {/* Transactions */}
        <div className="rounded-2xl border border-white/10 bg-[#111827]/70 p-6">
          <div className="flex items-center justify-between">

            <p className="text-sm text-slate-400">
              Transactions
            </p>

            <div className="rounded-xl bg-blue-400/10 p-3">
              <BarChart3
                size={21}
                className="text-blue-400"
              />
            </div>

          </div>

          <p className="mt-5 text-3xl font-semibold">
            {totalTransactions.toLocaleString()}
          </p>

          <p className="mt-2 text-xs text-slate-500">
            Total processed transactions
          </p>
        </div>

      </section>

      {/* Charts */}
      <section className="grid gap-6 xl:grid-cols-[1.25fr_1fr]">

        {/* Transaction Activity */}
        <div className="rounded-2xl border border-white/10 bg-[#111827]/70 p-6">

          <div className="mb-6">
            <h3 className="text-lg font-semibold">
              Transaction Activity
            </h3>

            <p className="mt-1 text-xs text-slate-500">
              Recent transaction volume trend
            </p>
          </div>

          <TransactionActivityChart
            data={analytics.transaction_activity ?? []}
          />

        </div>

        {/* Risk Distribution */}
        <div className="rounded-2xl border border-white/10 bg-[#111827]/70 p-6">

          <div className="mb-8">
            <h3 className="text-lg font-semibold">
              Risk Distribution
            </h3>

            <p className="mt-1 text-xs text-slate-500">
              Transaction classification breakdown
            </p>
          </div>

          <div className="space-y-7">

            {/* Low Risk */}
            <div>
              <div className="mb-2 flex items-center justify-between">
                <span className="text-sm text-slate-300">
                  Low Risk
                </span>

                <span className="text-sm font-medium text-emerald-400">
                  {lowRiskPercentage.toFixed(1)}%
                </span>
              </div>

              <div className="h-3 overflow-hidden rounded-full bg-white/5">
                <div
                  className="h-full rounded-full bg-emerald-400 transition-all duration-700"
                  style={{
                    width: `${lowRiskPercentage}%`,
                  }}
                />
              </div>
            </div>

            {/* High Risk */}
            <div>
              <div className="mb-2 flex items-center justify-between">
                <span className="text-sm text-slate-300">
                  High Risk
                </span>

                <span className="text-sm font-medium text-yellow-400">
                  {highRiskPercentage.toFixed(1)}%
                </span>
              </div>

              <div className="h-3 overflow-hidden rounded-full bg-white/5">
                <div
                  className="h-full rounded-full bg-yellow-400 transition-all duration-700"
                  style={{
                    width: `${highRiskPercentage}%`,
                  }}
                />
              </div>
            </div>

            {/* Critical Risk */}
            <div>
              <div className="mb-2 flex items-center justify-between">
                <span className="text-sm text-slate-300">
                  Critical Risk
                </span>

                <span className="text-sm font-medium text-rose-400">
                  {criticalRiskPercentage.toFixed(1)}%
                </span>
              </div>

              <div className="h-3 overflow-hidden rounded-full bg-white/5">
                <div
                  className="h-full rounded-full bg-rose-400 transition-all duration-700"
                  style={{
                    width: `${criticalRiskPercentage}%`,
                  }}
                />
              </div>
            </div>

          </div>

          {/* Summary */}
          <div className="mt-10 rounded-xl border border-cyan-400/10 bg-cyan-400/[0.03] p-4">

            <div className="flex items-center gap-3">

              <Wifi
                size={18}
                className="text-cyan-400"
              />

              <div>
                <p className="text-sm font-medium">
                  Live Backend Analytics
                </p>

                <p className="mt-1 text-xs text-slate-500">
                  Data synchronized with the production API.
                </p>
              </div>

            </div>

          </div>

        </div>

      </section>

    </div>
  );
}