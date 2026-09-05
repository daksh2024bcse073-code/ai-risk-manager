import {
  Activity,
  BarChart3,
  BrainCircuit,
  LayoutDashboard,
  ShieldCheck,
  Settings,
} from "lucide-react";

interface SidebarProps {
  activeTab: string;
  setActiveTab: (tab: string) => void;
}

const menuItems = [
  { name: "Overview", icon: LayoutDashboard },
  { name: "Risk Analysis", icon: Activity },
  { name: "Model Insights", icon: BrainCircuit },
  { name: "Analytics", icon: BarChart3 },
];

export default function Sidebar({
  activeTab,
  setActiveTab,
}: SidebarProps) {
  return (
    <aside className="flex w-72 flex-col border-r border-white/10 bg-[#080d19] px-5 py-6">
      <div className="mb-12 flex items-center gap-3 px-2">
        <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-gradient-to-br from-cyan-400 to-blue-600 shadow-lg shadow-cyan-500/20">
          <ShieldCheck size={24} className="text-white" />
        </div>

        <div>
          <h1 className="font-semibold tracking-tight text-white">
            AI Risk Manager
          </h1>
          <p className="text-xs text-slate-500">
            Fraud Intelligence Platform
          </p>
        </div>
      </div>

      <nav className="space-y-2">
        {menuItems.map((item) => {
          const Icon = item.icon;
          const active = activeTab === item.name;

          return (
            <button
              key={item.name}
              onClick={() => setActiveTab(item.name)}
              className={`flex w-full items-center gap-3 rounded-xl px-4 py-3 text-sm font-medium transition-all ${
                active
                  ? "bg-gradient-to-r from-cyan-500/15 to-blue-500/10 text-cyan-300 ring-1 ring-cyan-400/20"
                  : "text-slate-400 hover:bg-white/5 hover:text-white"
              }`}
            >
              <Icon size={19} />
              {item.name}
            </button>
          );
        })}
      </nav>

      <div className="mt-auto rounded-2xl border border-white/10 bg-gradient-to-br from-slate-900 to-slate-950 p-4">
        <div className="mb-2 flex items-center gap-2">
          <div className="h-2 w-2 animate-pulse rounded-full bg-emerald-400" />
          <span className="text-xs font-medium text-emerald-400">
            System Operational
          </span>
        </div>

        <p className="text-xs leading-relaxed text-slate-500">
          AI-powered transaction monitoring and fraud detection.
        </p>

        <button className="mt-4 flex items-center gap-2 text-xs text-slate-400 transition hover:text-white">
          <Settings size={15} />
          Platform Settings
        </button>
      </div>
    </aside>
  );
}