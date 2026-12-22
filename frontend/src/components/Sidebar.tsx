import {
  Activity,
  BarChart3,
  BrainCircuit,
  LayoutDashboard,
  ShieldCheck,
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

export default function Sidebar({ activeTab, setActiveTab }: SidebarProps) {
  return (
    <aside className="flex lg:w-64 flex-col border-r border-white/10 bg-[#080d19] px-5 py-6">
      <div className="mb-5 flex items-center gap-3 px-2">
        <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-gradient-to-br from-cyan-400 to-blue-600 shadow-lg shadow-cyan-500/20">
          <ShieldCheck size={24} className="text-white" />
        </div>

        <div>
          <h1 className="font-semibold tracking-tight text-white">
            AI Risk Manager
          </h1>
          <p className="text-xs text-slate-500">Fraud Intelligence Platform</p>
        </div>
      </div>

      <nav className="grid grid-cols-2 gap-2 lg:grid-cols-1">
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
    </aside>
  );
}
