import {
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
} from "recharts";

const data = [
  { name: "Approved", value: 98814, color: "#22c55e" },
  { name: "Review", value: 8077, color: "#f59e0b" },
  { name: "Blocked", value: 3001, color: "#ef4444" },
];

export default function RiskChart() {
  return (
    <div className="rounded-2xl border border-white/10 bg-[#111827]/70 p-6">
      <div className="mb-6">
        <p className="text-sm font-medium text-white">
          Risk Distribution
        </p>
        <p className="mt-1 text-xs text-slate-500">
          Production inference decision breakdown
        </p>
      </div>

      <div className="h-[270px]">
        <ResponsiveContainer width="100%" height="100%">
          <PieChart>
            <Pie
              data={data}
              cx="50%"
              cy="50%"
              innerRadius={70}
              outerRadius={100}
              paddingAngle={5}
              dataKey="value"
            >
              {data.map((entry) => (
                <Cell key={entry.name} fill={entry.color} />
              ))}
            </Pie>

            <Tooltip
              contentStyle={{
                backgroundColor: "#111827",
                border: "1px solid rgba(255,255,255,0.1)",
                borderRadius: "12px",
              }}
            />
          </PieChart>
        </ResponsiveContainer>
      </div>

      <div className="grid grid-cols-3 gap-3">
        {data.map((item) => (
          <div
            key={item.name}
            className="rounded-xl bg-white/[0.03] p-3"
          >
            <div className="flex items-center gap-2">
              <div
                className="h-2 w-2 rounded-full"
                style={{ backgroundColor: item.color }}
              />
              <span className="text-xs text-slate-400">
                {item.name}
              </span>
            </div>

            <p className="mt-2 text-sm font-semibold text-white">
              {item.value.toLocaleString()}
            </p>
          </div>
        ))}
      </div>
    </div>
  );
}