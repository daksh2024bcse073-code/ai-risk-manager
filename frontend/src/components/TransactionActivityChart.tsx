import {
  Area,
  AreaChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

interface TransactionActivityData {
  time: string;
  transactions: number;
}

interface TransactionActivityChartProps {
  data: TransactionActivityData[];
}

export default function TransactionActivityChart({
  data,
}: TransactionActivityChartProps) {
  return (
    <ResponsiveContainer width="100%" height={280}>
      <AreaChart
        data={data}
        margin={{
          top: 10,
          right: 10,
          left: -20,
          bottom: 0,
        }}
      >
        <defs>
          <linearGradient
            id="transactionGradient"
            x1="0"
            y1="0"
            x2="0"
            y2="1"
          >
            <stop
              offset="0%"
              stopColor="#22d3ee"
              stopOpacity={0.4}
            />

            <stop
              offset="100%"
              stopColor="#22d3ee"
              stopOpacity={0}
            />
          </linearGradient>
        </defs>

        <XAxis
          dataKey="time"
          stroke="#64748b"
          fontSize={12}
          tickLine={false}
          axisLine={false}
        />

        <YAxis
          stroke="#64748b"
          fontSize={12}
          tickLine={false}
          axisLine={false}
        />

        <Tooltip
          contentStyle={{
            backgroundColor: "#111827",
            border: "1px solid rgba(255,255,255,0.1)",
            borderRadius: "10px",
          }}
          labelStyle={{
            color: "#94a3b8",
          }}
        />

        <Area
          type="monotone"
          dataKey="transactions"
          stroke="#22d3ee"
          strokeWidth={3}
          fill="url(#transactionGradient)"
        />
      </AreaChart>
    </ResponsiveContainer>
  );
}