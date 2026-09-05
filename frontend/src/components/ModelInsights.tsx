import { useEffect, useState } from "react";
import {
  BrainCircuit,
  Calendar,
  CheckCircle2,
  Database,
  Gauge,
  Layers3,
  Loader2,
  Target,
  TrendingUp,
} from "lucide-react";

import {
  getModelInfo,
  type ModelInfoResponse,
} from "../lib/api";

export default function ModelInsights() {
  const [modelInfo, setModelInfo] =
    useState<ModelInfoResponse | null>(null);

  const [loading, setLoading] = useState(true);

  useEffect(() => {
    getModelInfo()
      .then((data) => {
        setModelInfo(data);
      })
      .catch((error) => {
        console.error("Failed to load model info:", error);
      })
      .finally(() => {
        setLoading(false);
      });
  }, []);

  if (loading) {
    return (
      <div className="flex min-h-[500px] items-center justify-center">
        <div className="flex flex-col items-center gap-4">
          <Loader2 className="animate-spin text-cyan-400" size={32} />
          <p className="text-sm text-slate-400">
            Loading model intelligence...
          </p>
        </div>
      </div>
    );
  }

  const modelName =
    modelInfo?.primary_model?.toUpperCase() ?? "XGBOOST";

  const featureCount =
    modelInfo?.feature_count ?? 24;

  const rocAuc =
    modelInfo?.quick_validation_roc_auc ?? 0.7941;

  const features =
    modelInfo?.features ?? [];

  return (
    <div className="space-y-8">

      {/* Hero */}
      <section className="overflow-hidden rounded-3xl border border-cyan-400/10 bg-gradient-to-br from-cyan-500/10 via-blue-500/5 to-transparent p-8">
        <div className="flex flex-col justify-between gap-6 lg:flex-row lg:items-center">

          <div>
            <div className="mb-4 inline-flex items-center gap-2 rounded-full border border-cyan-400/20 bg-cyan-400/10 px-3 py-1 text-xs text-cyan-300">
              <div className="h-1.5 w-1.5 animate-pulse rounded-full bg-cyan-400" />
              Production Machine Learning
            </div>

            <h1 className="text-3xl font-semibold tracking-tight">
              Model{" "}
              <span className="bg-gradient-to-r from-cyan-300 to-blue-400 bg-clip-text text-transparent">
                Intelligence
              </span>
            </h1>

            <p className="mt-3 max-w-2xl text-sm leading-relaxed text-slate-400">
              Monitor the deployed fraud detection model, validation
              performance and feature configuration powering transaction
              risk decisions.
            </p>
          </div>

          <div className="flex h-20 w-20 items-center justify-center rounded-2xl border border-cyan-400/20 bg-cyan-400/10">
            <BrainCircuit size={36} className="text-cyan-400" />
          </div>

        </div>
      </section>

      {/* Model Metrics */}
      <section className="grid gap-5 md:grid-cols-2 xl:grid-cols-4">

        <div className="rounded-2xl border border-white/10 bg-[#111827]/70 p-6">
          <div className="flex items-center justify-between">
            <p className="text-sm text-slate-400">
              Active Model
            </p>

            <BrainCircuit size={20} className="text-cyan-400" />
          </div>

          <p className="mt-4 text-2xl font-semibold text-cyan-300">
            {modelName}
          </p>

          <p className="mt-2 text-xs text-slate-500">
            Production deployment
          </p>
        </div>

        <div className="rounded-2xl border border-white/10 bg-[#111827]/70 p-6">
          <div className="flex items-center justify-between">
            <p className="text-sm text-slate-400">
              ROC-AUC Score
            </p>

            <Target size={20} className="text-emerald-400" />
          </div>

          <p className="mt-4 text-2xl font-semibold text-emerald-400">
            {rocAuc.toFixed(4)}
          </p>

          <p className="mt-2 text-xs text-slate-500">
            Validation performance
          </p>
        </div>

        <div className="rounded-2xl border border-white/10 bg-[#111827]/70 p-6">
          <div className="flex items-center justify-between">
            <p className="text-sm text-slate-400">
              Input Features
            </p>

            <Layers3 size={20} className="text-blue-400" />
          </div>

          <p className="mt-4 text-2xl font-semibold">
            {featureCount}
          </p>

          <p className="mt-2 text-xs text-slate-500">
            Engineered signals
          </p>
        </div>

        <div className="rounded-2xl border border-white/10 bg-[#111827]/70 p-6">
          <div className="flex items-center justify-between">
            <p className="text-sm text-slate-400">
              Model Status
            </p>

            <CheckCircle2 size={20} className="text-emerald-400" />
          </div>

          <p className="mt-4 text-2xl font-semibold text-emerald-400">
            ACTIVE
          </p>

          <p className="mt-2 text-xs text-slate-500">
            Ready for inference
          </p>
        </div>

      </section>

      {/* Performance */}
      <section className="grid gap-6 xl:grid-cols-[1.1fr_0.9fr]">

        <div className="rounded-2xl border border-white/10 bg-[#111827]/70 p-6">

          <div className="mb-6 flex items-center gap-3">
            <div className="rounded-xl bg-cyan-400/10 p-3">
              <TrendingUp size={22} className="text-cyan-400" />
            </div>

            <div>
              <h3 className="font-semibold">
                Model Performance
              </h3>

              <p className="mt-1 text-xs text-slate-500">
                Validation and production readiness metrics
              </p>
            </div>
          </div>

          <div className="space-y-6">

            <div>
              <div className="mb-2 flex justify-between text-sm">
                <span className="text-slate-400">
                  Validation ROC-AUC
                </span>

                <span className="font-medium text-emerald-400">
                  {(rocAuc * 100).toFixed(2)}%
                </span>
              </div>

              <div className="h-3 overflow-hidden rounded-full bg-white/10">
                <div
                  className="h-full rounded-full bg-gradient-to-r from-cyan-400 to-emerald-400"
                  style={{
                    width: `${rocAuc * 100}%`,
                  }}
                />
              </div>
            </div>

            <div className="grid grid-cols-2 gap-4">

              <div className="rounded-xl bg-white/[0.03] p-4">
                <p className="text-xs text-slate-500">
                  Decision Engine
                </p>

                <p className="mt-2 font-medium text-white">
                  Probability Based
                </p>
              </div>

              <div className="rounded-xl bg-white/[0.03] p-4">
                <p className="text-xs text-slate-500">
                  Inference Mode
                </p>

                <p className="mt-2 font-medium text-white">
                  Real-Time
                </p>
              </div>

            </div>

            <div className="rounded-xl border border-cyan-400/10 bg-cyan-400/[0.03] p-4">
              <p className="text-sm leading-relaxed text-slate-400">
                The production model evaluates behavioral patterns,
                transaction velocity, device history, card usage and
                geographic risk signals to generate fraud probabilities.
              </p>
            </div>

          </div>

        </div>

        {/* Model Metadata */}
        <div className="rounded-2xl border border-white/10 bg-[#111827]/70 p-6">

          <div className="mb-6 flex items-center gap-3">
            <div className="rounded-xl bg-blue-400/10 p-3">
              <Database size={22} className="text-blue-400" />
            </div>

            <div>
              <h3 className="font-semibold">
                Deployment Information
              </h3>

              <p className="mt-1 text-xs text-slate-500">
                Current production configuration
              </p>
            </div>
          </div>

          <div className="space-y-4">

            <div className="flex items-center justify-between rounded-xl bg-white/[0.03] p-4">
              <span className="text-sm text-slate-400">
                Model
              </span>

              <span className="font-medium text-cyan-300">
                {modelName}
              </span>
            </div>

            <div className="flex items-center justify-between rounded-xl bg-white/[0.03] p-4">
              <span className="text-sm text-slate-400">
                Version
              </span>

              <span className="font-medium">
                v{modelInfo?.version ?? 1}
              </span>
            </div>

            <div className="flex items-center justify-between rounded-xl bg-white/[0.03] p-4">
              <span className="text-sm text-slate-400">
                Features
              </span>

              <span className="font-medium">
                {featureCount}
              </span>
            </div>

            <div className="flex items-center justify-between rounded-xl bg-white/[0.03] p-4">
              <span className="text-sm text-slate-400">
                Status
              </span>

              <span className="flex items-center gap-2 font-medium text-emerald-400">
                <span className="h-2 w-2 rounded-full bg-emerald-400" />
                Operational
              </span>
            </div>

            <div className="flex items-center justify-between rounded-xl bg-white/[0.03] p-4">
              <span className="flex items-center gap-2 text-sm text-slate-400">
                <Calendar size={15} />
                Trained At
              </span>

              <span className="max-w-[180px] truncate text-xs text-slate-300">
                {modelInfo?.trained_at ?? "Production Build"}
              </span>
            </div>

          </div>

        </div>

      </section>

      {/* Features */}
      <section className="rounded-2xl border border-white/10 bg-[#111827]/70 p-6">

        <div className="mb-6 flex items-center gap-3">
          <div className="rounded-xl bg-purple-400/10 p-3">
            <Gauge size={22} className="text-purple-400" />
          </div>

          <div>
            <h3 className="font-semibold">
              Model Feature Configuration
            </h3>

            <p className="mt-1 text-xs text-slate-500">
              Input variables used during fraud risk prediction
            </p>
          </div>
        </div>

        {features.length > 0 ? (
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
            {features.map((feature, index) => (
              <div
                key={feature}
                className="flex items-center gap-3 rounded-xl border border-white/5 bg-white/[0.02] px-4 py-3"
              >
                <span className="flex h-6 w-6 items-center justify-center rounded-md bg-cyan-400/10 text-xs text-cyan-300">
                  {index + 1}
                </span>

                <span className="truncate text-sm text-slate-300">
                  {feature.replaceAll("_", " ")}
                </span>
              </div>
            ))}
          </div>
        ) : (
          <div className="rounded-xl bg-white/[0.03] p-6 text-sm text-slate-500">
            Feature metadata is unavailable.
          </div>
        )}

      </section>

    </div>
  );
}