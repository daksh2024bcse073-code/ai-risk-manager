import { useEffect, useState } from "react";
import { ShieldCheck, FlaskConical } from "lucide-react";
import RiskAnalysis from "./components/RiskAnalysis";
import Analytics from "./components/Analytics";
import Navigation from "./components/Navigation";
import {
  getHealth,
  inBrowser,
  getModelInfo,
  type HealthResponse,
  type ModelInfoResponse,
} from "./lib/api";

export default function App() {
  const [activeTab, setActiveTab] = useState("Overview");
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [modelInfo, setModelInfo] = useState<ModelInfoResponse | null>(null);
  const [connected, setConnected] = useState<boolean | null>(null);

  useEffect(() => {
    let active = true;
    async function refresh() {
      try {
        const status = await getHealth();
        if (!active) return;
        setHealth(status);

        setConnected(true);
      } catch {
        if (!active) return;
        setConnected(false);
      }
    }
    async function load() {
      await Promise.all([
        refresh(),
        getModelInfo()
          .then((info) => {
            if (active) setModelInfo(info);
          })
          .catch(() => {
            if (active) setModelInfo(null);
          }),
      ]);
    }
    load();
    const timer = setInterval(load, 15000);
    return () => {
      active = false;
      clearInterval(timer);
    };
  }, []);

  const screening = activeTab === "Overview" || activeTab === "Risk Analysis";
  const insights = () =>
    modelInfo ? (
      <section className="panel space-y-5">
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
        <p className="text-slate-600">
          Policy thresholds use the weighted model score. Estimated
          probabilities use a separate sigmoid calibration fitted to later
          synthetic transactions. This demo can miss fraud and flag legitimate
          payments.
        </p>
        <div className="flex flex-wrap gap-2">
          {modelInfo.features.map((f) => (
            <span
              key={f}
              className="rounded-lg bg-indigo-50 px-3 py-2 text-sm text-indigo-800"
            >
              {f.replaceAll("_", " ")}
            </span>
          ))}
        </div>
      </section>
    ) : (
      <p>Model information unavailable.</p>
    );

  return (
    <>
      <header>
        <div className="wrap top">
          <h1>
            <span>
              <ShieldCheck size={24} />
            </span>
            AI Risk Manager
          </h1>
          <Navigation activeTab={activeTab} setActiveTab={setActiveTab} />
          <div
            role="status"
            title={connected ? health?.service : undefined}
            className={"connection " + (connected ? "online" : "")}
          >
            {connected === null
              ? "Connecting…"
              : connected
                ? inBrowser
                  ? "Model ready"
                  : "API online"
                : "API offline"}
          </div>
        </div>
      </header>
      <main className="wrap">
        <div className="intro">
          <div>
            <h2>{activeTab}</h2>
            <p>
              {screening
                ? "Screen a synthetic payment for fraud risk."
                : activeTab === "Analytics"
                  ? "Explore recent screening decisions."
                  : "Explore the model and its decision thresholds."}
            </p>
          </div>
          <span>
            <FlaskConical size={15} />
            Simulation mode
          </span>
        </div>
        <div hidden={!screening}>
          <RiskAnalysis />
        </div>
        {activeTab === "Model Insights" && insights()}
        {(activeTab === "Overview" || activeTab === "Analytics") && (
          <Analytics />
        )}
      </main>
    </>
  );
}
