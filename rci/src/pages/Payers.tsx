import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { Download } from 'lucide-react';
import { useF } from '../store';
import { groupBy } from '../utils/calculations';
import { downloadCsv, money, moneyFull, pct } from '../utils/formatters';
import { ChartCard, ChartTip } from '../components/ui';

export default function Payers() {
  const f = useF();
  const payers = groupBy(f.claims, (c) => c.payer).sort((a, b) => b.charges - a.charges);
  const ax = { tick: { fontSize: 11, fill: '#64748b' }, axisLine: false, tickLine: false };

  return (
    <div className="space-y-5">
      <ChartCard title="Charges vs Payments by Payer" sub="Click any payer row below to filter">
        <ResponsiveContainer>
          <BarChart data={payers}>
            <CartesianGrid vertical={false} stroke="#f1f5f9" />
            <XAxis dataKey="name" {...ax} />
            <YAxis {...ax} tickFormatter={money} />
            <Tooltip content={<ChartTip fmt={moneyFull} />} />
            <Legend wrapperStyle={{ fontSize: 12 }} />
            <Bar dataKey="charges" name="Charges" fill="#4f46e5" radius={[4, 4, 0, 0]} />
            <Bar dataKey="payments" name="Payments" fill="#10b981" radius={[4, 4, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </ChartCard>

      <section className="rounded-xl border border-slate-200 bg-white shadow-sm">
        <div className="flex items-center justify-between border-b border-slate-100 px-5 py-3">
          <h3 className="text-sm font-semibold text-slate-900">Payer Performance Matrix</h3>
          <button
            type="button"
            onClick={() => downloadCsv(payers, 'payer_performance.csv')}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
          >
            <Download size={13} /> Export CSV
          </button>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="text-left text-xs text-slate-500">
              <tr>
                <th className="px-5 py-2.5 font-medium">Payer</th>
                <th className="px-5 py-2.5 font-medium">Charges</th>
                <th className="px-5 py-2.5 font-medium">Payments</th>
                <th className="px-5 py-2.5 font-medium">Adjustments</th>
                <th className="px-5 py-2.5 font-medium">Outstanding A/R</th>
                <th className="px-5 py-2.5 font-medium">Net Collection Rate</th>
              </tr>
            </thead>
            <tbody>
              {payers.map((p) => {
                const ncr = p.charges - p.contractual > 0 ? (p.payments / (p.charges - p.contractual)) * 100 : 0;
                return (
                  <tr
                    key={p.name}
                    onClick={() => f.setPayer(p.name)}
                    className="cursor-pointer border-t border-slate-100 hover:bg-indigo-50/40"
                  >
                    <td className="px-5 py-2.5 font-medium text-slate-800">{p.name}</td>
                    <td className="px-5 py-2.5">{moneyFull(p.charges)}</td>
                    <td className="px-5 py-2.5 text-emerald-700 font-medium">{moneyFull(p.payments)}</td>
                    <td className="px-5 py-2.5">{moneyFull(p.adjustments)}</td>
                    <td className="px-5 py-2.5">{moneyFull(p.ar)}</td>
                    <td className="px-5 py-2.5 font-medium text-indigo-700">{pct(ncr)}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
