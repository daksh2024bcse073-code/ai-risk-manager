import { useEffect, useState } from "react";
import { Wifi } from "lucide-react";
import RiskAnalysis from "./components/RiskAnalysis";
import Analytics from "./components/Analytics";
import Sidebar from "./components/Sidebar";
import {
  getHealth,
  getModelInfo,
  type HealthResponse,
  type ModelInfoResponse,
} from "./lib/api";

export default function App() {
  const [activeTab, setActiveTab] = useState("Overview");
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [modelInfo, setModelInfo] = useState<ModelInfoResponse | null>(null);
  const [connected, setConnected] = useState(false);

  useEffect(() => {
    let active = true;
    async function refresh() {
      try {
        const [status, info] = await Promise.all([getHealth(), getModelInfo()]);
        if (!active) return;
        setHealth(status);
        setModelInfo(info);
        setConnected(true);
      } catch {
        if (!active) return;
        setConnected(false);
        setModelInfo(null);
      }
    }
    refresh();
    const timer = setInterval(refresh, 15000);
    return () => {
      active = false;
      clearInterval(timer);
    };
  }, []);

  const renderOverview = () => (
    <div className="space-y-6">
      <RiskAnalysis />
      <Analytics />
    </div>
  );

  const renderContent = () => {
    switch (activeTab) {
      case "Overview":
        return renderOverview();

      case "Risk Analysis":
        return <RiskAnalysis />;

      case "Model Insights":
        return modelInfo ? (
          <section className="space-y-5 rounded-3xl border border-white/10 bg-slate-900 p-6">
            <h2 className="text-xl font-semibold">
              {modelInfo.primary_model} · v{modelInfo.version}
            </h2>
            <p>
              Validation ROC AUC {modelInfo.quick_validation_roc_auc} ·{" "}
              {modelInfo.feature_count} inputs
            </p>
            <p>
              Review at {modelInfo.review_threshold} · Block at{" "}
              {modelInfo.block_threshold}
            </p>
            <p className="text-slate-400">
              Policy thresholds use the weighted model score. Estimated
              probabilities use a separate sigmoid calibration fitted to later
              synthetic transactions. This demo can miss fraud and flag
              legitimate payments.
            </p>
            <div className="flex flex-wrap gap-2">
              {modelInfo.features.map((f) => (
                <span
                  key={f}
                  className="rounded-lg bg-cyan-400/10 px-3 py-2 text-sm text-cyan-200"
                >
                  {f.replaceAll("_", " ")}
                </span>
              ))}
            </div>
          </section>
        ) : (
          <p>Model information unavailable.</p>
        );

      case "Analytics":
        return <Analytics />;

      default:
        return renderOverview();
    }
  };

  return (
    <div className="min-h-screen bg-[#060a13] text-white">
      <div className="flex min-h-screen flex-col lg:flex-row">
        {/* Sidebar */}
        <Sidebar activeTab={activeTab} setActiveTab={setActiveTab} />

        {/* Main Content */}
        <main className="min-h-screen flex-1 overflow-hidden">
          {/* Top Header */}
          <header className="flex items-center justify-between border-b border-white/10 bg-[#080d19]/70 px-4 md:px-8 py-5 backdrop-blur-xl">
            <div>
              <p className="text-xs uppercase tracking-[0.2em] text-cyan-400">
                Synthetic fraud simulation
              </p>

              <h2 className="mt-1 text-2xl font-semibold tracking-tight">
                {activeTab}
              </h2>
            </div>

            {/* Backend Status */}
            <div className="flex items-center gap-3 rounded-xl border border-white/10 bg-white/[0.03] px-4 py-2">
              <div
                className={`h-2 w-2 rounded-full ${
                  connected
                    ? "bg-emerald-400 shadow-[0_0_10px_rgba(52,211,153,0.8)]"
                    : "bg-rose-400"
                }`}
              />

              <Wifi
                size={15}
                className={connected ? "text-emerald-400" : "text-slate-500"}
              />

              <span className="text-xs text-slate-400">
                {connected
                  ? `${health?.service ?? "AI Risk Manager"} Online`
                  : "Backend Offline"}
              </span>
            </div>
          </header>

          {/* Page Content */}
          <div className="mx-auto max-w-[1600px] p-4 md:p-8">
            {renderContent()}
          </div>
        </main>
      </div>
    </div>
  );
}
