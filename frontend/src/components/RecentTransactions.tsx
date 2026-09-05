const transactions = [
  {
    id: "TXN_200270",
    amount: "$1,240",
    probability: "18.65%",
    risk: "LOW",
    action: "APPROVE",
  },
  {
    id: "TXN_984112",
    amount: "$8,750",
    probability: "65.45%",
    risk: "HIGH",
    action: "REVIEW",
  },
  {
    id: "TXN_775421",
    amount: "$12,600",
    probability: "94.20%",
    risk: "CRITICAL",
    action: "BLOCK",
  },
  {
    id: "TXN_101375",
    amount: "$340",
    probability: "17.38%",
    risk: "LOW",
    action: "APPROVE",
  },
];

const riskStyles: Record<string, string> = {
  LOW: "bg-emerald-400/10 text-emerald-400 border-emerald-400/20",
  HIGH: "bg-amber-400/10 text-amber-400 border-amber-400/20",
  CRITICAL: "bg-rose-400/10 text-rose-400 border-rose-400/20",
};

export default function RecentTransactions() {
  return (
    <div className="rounded-2xl border border-white/10 bg-[#111827]/70 p-6">
      <div className="mb-6 flex items-center justify-between">
        <div>
          <h2 className="font-medium text-white">
            Recent Risk Decisions
          </h2>
          <p className="mt-1 text-xs text-slate-500">
            Latest transactions processed by the AI model
          </p>
        </div>

        <button className="text-xs text-cyan-400 transition hover:text-cyan-300">
          View all →
        </button>
      </div>

      <div className="overflow-x-auto">
        <table className="w-full text-left">
          <thead>
            <tr className="border-b border-white/10 text-xs text-slate-500">
              <th className="pb-3 font-medium">Transaction</th>
              <th className="pb-3 font-medium">Amount</th>
              <th className="pb-3 font-medium">Fraud Score</th>
              <th className="pb-3 font-medium">Risk</th>
              <th className="pb-3 font-medium">Decision</th>
            </tr>
          </thead>

          <tbody>
            {transactions.map((transaction) => (
              <tr
                key={transaction.id}
                className="border-b border-white/[0.05] text-sm last:border-0"
              >
                <td className="py-4 font-mono text-xs text-slate-300">
                  {transaction.id}
                </td>

                <td className="py-4 text-slate-300">
                  {transaction.amount}
                </td>

                <td className="py-4 font-medium text-white">
                  {transaction.probability}
                </td>

                <td className="py-4">
                  <span
                    className={`rounded-lg border px-2 py-1 text-[10px] font-semibold ${
                      riskStyles[transaction.risk]
                    }`}
                  >
                    {transaction.risk}
                  </span>
                </td>

                <td className="py-4 text-xs font-medium text-slate-300">
                  {transaction.action}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}