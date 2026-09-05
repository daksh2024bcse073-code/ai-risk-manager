import { useEffect, useState } from "react";
import {
  Activity,
  AlertTriangle,
  CheckCircle2,
  ShieldAlert,
  Wifi,
} from "lucide-react";

import RiskAnalysis from "./components/RiskAnalysis";
import ModelInsights from "./components/ModelInsights";
import Analytics from "./components/Analytics";
import Sidebar from "./components/Sidebar";
import StatCard from "./components/StatCard";
import RiskChart from "./components/RiskChart";
import FraudChecker from "./components/FraudChecker";
import RecentTransactions from "./components/RecentTransactions";

import {
  getHealth,
  getModelInfo,
  type HealthResponse,
  type ModelInfoResponse,
} from "./lib/api";

export default function App() {
  const [activeTab, setActiveTab] = useState("Overview");
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [modelInfo, setModelInfo] =
    useState<ModelInfoResponse | null>(null);
  const [connected, setConnected] = useState(false);

  useEffect(() => {
    getHealth()
      .then((data) => {
        setHealth(data);
        setConnected(true);
      })
      .catch(() => {
        setConnected(false);
      });

    getModelInfo()
      .then((data) => {
        setModelInfo(data);
      })
      .catch(() => {
        setModelInfo(null);
      });
  }, []);

  const renderOverview = () => {
    return (
      <>
        {/* Hero */}
        <section className="mb-8 overflow-hidden rounded-3xl border border-cyan-400/10 bg-gradient-to-br from-cyan-500/10 via-blue-500/5 to-transparent p-8">
          <div className="max-w-2xl">
            <div className="mb-4 inline-flex items-center gap-2 rounded-full border border-cyan-400/20 bg-cyan-400/10 px-3 py-1 text-xs text-cyan-300">
              <div className="h-1.5 w-1.5 animate-pulse rounded-full bg-cyan-400" />
              Production ML System
            </div>

            <h1 className="text-3xl font-semibold tracking-tight sm:text-4xl">
              Intelligent protection against{" "}
              <span className="bg-gradient-to-r from-cyan-300 to-blue-400 bg-clip-text text-transparent">
                financial fraud.
              </span>
            </h1>

            <p className="mt-4 max-w-xl text-sm leading-relaxed text-slate-400">
              Monitor transactions, detect suspicious behavior and make
              real-time risk decisions using our production XGBoost fraud
              detection model.
            </p>
          </div>
        </section>

        {/* Statistics */}
        <section className="grid gap-5 md:grid-cols-2 xl:grid-cols-4">
          <StatCard
            title="Transactions Analyzed"
            value="109,892"
            subtitle="Production dataset"
            trend="+12.4%"
            icon={<Activity size={21} />}
          />

          <StatCard
            title="Approved"
            value="98,814"
            subtitle="Low risk transactions"
            trend="89.9%"
            icon={<CheckCircle2 size={21} />}
          />

          <StatCard
            title="Manual Review"
            value="8,077"
            subtitle="High risk transactions"
            trend="7.3%"
            icon={<AlertTriangle size={21} />}
          />

          <StatCard
            title="Blocked"
            value="3,001"
            subtitle="Critical risk detected"
            trend="2.7%"
            icon={<ShieldAlert size={21} />}
          />
        </section>

        {/* Charts and Model */}
        <section className="mt-8 grid gap-6 xl:grid-cols-[1fr_1fr]">
          <RiskChart />

          <div className="rounded-2xl border border-white/10 bg-[#111827]/70 p-6">
            <div className="mb-6">
              <p className="text-sm font-medium text-white">
                Production Model
              </p>

              <p className="mt-1 text-xs text-slate-500">
                Current machine learning deployment
              </p>
            </div>

            <div className="space-y-5">
              <div className="flex items-center justify-between rounded-xl bg-white/[0.03] p-4">
                <div>
                  <p className="text-xs text-slate-500">
                    Active Model
                  </p>

                  <p className="mt-1 font-medium text-cyan-300">
                    {modelInfo?.primary_model?.toUpperCase() ?? "XGBOOST"}
                  </p>
                </div>

                <div className="rounded-lg bg-cyan-400/10 px-3 py-1 text-xs text-cyan-300">
                  v{modelInfo?.version ?? 1}
                </div>
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div className="rounded-xl bg-white/[0.03] p-4">
                  <p className="text-xs text-slate-500">
                    Features
                  </p>

                  <p className="mt-2 text-2xl font-semibold">
                    {modelInfo?.feature_count ?? 24}
                  </p>
                </div>

                <div className="rounded-xl bg-white/[0.03] p-4">
                  <p className="text-xs text-slate-500">
                    Validation ROC-AUC
                  </p>

                  <p className="mt-2 text-2xl font-semibold text-emerald-400">
                    {modelInfo?.quick_validation_roc_auc != null
                      ? modelInfo.quick_validation_roc_auc.toFixed(4)
                      : "0.7941"}
                  </p>
                </div>
              </div>

              <div className="rounded-xl border border-cyan-400/10 bg-cyan-400/[0.03] p-4">
                <p className="text-xs leading-relaxed text-slate-400">
                  The production pipeline combines engineered behavioral,
                  transaction velocity, device and historical fraud features
                  to estimate transaction-level fraud risk.
                </p>
              </div>
            </div>
          </div>
        </section>

        {/* Fraud Checker */}
        <section className="mt-8">
          <FraudChecker />
        </section>

        {/* Recent Transactions */}
        <section className="mt-8">
          <RecentTransactions />
        </section>
      </>
    );
  };

  const renderContent = () => {
    switch (activeTab) {
      case "Overview":
        return renderOverview();

      case "Risk Analysis":
        return <RiskAnalysis />;

      case "Model Insights":
        return <ModelInsights />;

      case "Analytics":
        return <Analytics />;

      default:
        return renderOverview();
    }
  };

  return (
    <div className="min-h-screen bg-[#060a13] text-white">
      <div className="flex min-h-screen">

        {/* Sidebar */}
        <Sidebar
          activeTab={activeTab}
          setActiveTab={setActiveTab}
        />

        {/* Main Content */}
        <main className="min-h-screen flex-1 overflow-hidden">

          {/* Top Header */}
          <header className="flex items-center justify-between border-b border-white/10 bg-[#080d19]/70 px-8 py-5 backdrop-blur-xl">
            <div>
              <p className="text-xs uppercase tracking-[0.2em] text-cyan-400">
                AI-Powered Fraud Intelligence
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
                className={
                  connected
                    ? "text-emerald-400"
                    : "text-slate-500"
                }
              />

              <span className="text-xs text-slate-400">
                {connected
                  ? `${health?.service ?? "AI Risk Manager"} Online`
                  : "Backend Offline"}
              </span>
            </div>
          </header>

          {/* Page Content */}
          <div className="mx-auto max-w-[1600px] p-8">
            {renderContent()}
          </div>

        </main>
      </div>
    </div>
  );
}