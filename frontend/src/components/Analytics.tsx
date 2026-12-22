import { useEffect, useState } from "react";
import { getAnalytics, type AnalyticsResponse } from "../lib/api";

export default function Analytics() {
  const [data, setData] = useState<AnalyticsResponse>();
  const [error, setError] = useState(false);
  useEffect(() => {
    let request = 0;
    async function refresh() {
      const id = ++request;
      try {
        const next = await getAnalytics();
        if (id === request) {
          setData(next);
          setError(false);
        }
      } catch {
        if (id === request) setError(true);
      }
    }
    refresh();
    const timer = setInterval(refresh, 15000);
    window.addEventListener("risk-scored", refresh);
    return () => {
      request++;
      clearInterval(timer);
      window.removeEventListener("risk-scored", refresh);
    };
  }, []);
  if (error)
    return (
      <p role="alert">Unable to load recent checks. Retrying automatically.</p>
    );
  if (!data) return <p>Loading recent checks…</p>;
  return (
    <section className="rounded-3xl border border-white/10 bg-[#0c1322] p-6">
      <h2 className="text-xl font-semibold">Recent checks</h2>
      <p className="mt-2 text-sm text-slate-400">
        Last 100 scores on this server. History clears on restart.
      </p>
      <div className="my-6 grid grid-cols-2 gap-4 md:grid-cols-4">
        {Object.entries({
          Total: data.total_transactions,
          Approved: data.approved_transactions,
          Review: data.review_transactions,
          Blocked: data.blocked_transactions,
        }).map(([label, n]) => (
          <div
            key={label}
            className="rounded-xl bg-white/5 p-4 text-sm text-slate-400"
          >
            {label}
            <p className="mt-2 text-2xl text-white">{n}</p>
            <div className="mt-2 h-1 rounded bg-slate-700">
              <div
                className="h-full rounded bg-cyan-300"
                style={{
                  width: (100 * n) / (data.total_transactions || 1) + "%",
                }}
              />
            </div>
          </div>
        ))}
      </div>
      {!data.transactions.length ? (
        <p>Analyze a transaction to see its result here.</p>
      ) : (
        <div className="overflow-auto">
          <table className="w-full whitespace-nowrap text-left text-sm">
            <thead className="text-slate-400">
              <tr>
                {[
                  "Local time",
                  "Reference",
                  "Amount",
                  "Estimate",
                  "Decision",
                ].map((x) => (
                  <th className="pr-5 pb-3" key={x}>
                    {x}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {data.transactions.map((row) => (
                <tr className="border-t border-white/10" key={row.id}>
                  <td className="py-3 pr-5">
                    {new Date(row.created_at).toLocaleString()}
                  </td>
                  <td className="pr-5" title={row.transaction_reference ?? ""}>
                    {row.transaction_reference?.slice(0, 12) || row.id}
                  </td>
                  <td className="pr-5">
                    ₹{row.amount.toLocaleString("en-IN")}
                  </td>
                  <td className="pr-5">
                    {(100 * row.fraud_probability).toFixed(2)}%
                  </td>
                  <td>{row.recommended_action}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
