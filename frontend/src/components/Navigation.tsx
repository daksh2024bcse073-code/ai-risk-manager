import {
  Activity,
  BarChart3,
  BrainCircuit,
  LayoutDashboard,
} from "lucide-react";

interface NavigationProps {
  activeTab: string;
  setActiveTab: (tab: string) => void;
}

const menuItems = [
  { name: "Overview", icon: LayoutDashboard },
  { name: "Risk Analysis", icon: Activity },
  { name: "Model Insights", icon: BrainCircuit },
  { name: "Analytics", icon: BarChart3 },
];

export default function Navigation({
  activeTab,
  setActiveTab,
}: NavigationProps) {
  return (
    <nav aria-label="Main">
      {menuItems.map(({ name, icon: Icon }) => (
        <button
          key={name}
          aria-current={activeTab === name ? "page" : undefined}
          onClick={() => setActiveTab(name)}
        >
          <Icon size={17} />
          {name}
        </button>
      ))}
    </nav>
  );
}
