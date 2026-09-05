import type { ReactNode } from "react";

interface StatCardProps {
  title: string;
  value: string;
  subtitle: string;
  icon: ReactNode;
  trend?: string;
}

export default function StatCard({
  title,
  value,
  subtitle,
  icon,
  trend,
}: StatCardProps) {
  return (
    <div className="group relative overflow-hidden rounded-2xl border border-white/10 bg-[#111827]/70 p-5 backdrop-blur-xl transition duration-300 hover:-translate-y-1 hover:border-cyan-400/30 hover:shadow-2xl hover:shadow-cyan-950/30">
      <div className="absolute right-0 top-0 h-24 w-24 rounded-full bg-cyan-400/5 blur-3xl transition group-hover:bg-cyan-400/10" />

      <div className="relative flex items-start justify-between">
        <div>
          <p className="text-sm text-slate-400">{title}</p>

          <h3 className="mt-3 text-3xl font-semibold tracking-tight text-white">
            {value}
          </h3>

          <p className="mt-2 text-xs text-slate-500">
            {trend && (
              <span className="mr-2 font-medium text-emerald-400">
                {trend}
              </span>
            )}
            {subtitle}
          </p>
        </div>

        <div className="rounded-xl border border-cyan-400/10 bg-cyan-400/10 p-3 text-cyan-300">
          {icon}
        </div>
      </div>
    </div>
  );
}