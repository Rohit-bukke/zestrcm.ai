import { Bar, BarChart, CartesianGrid, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { Download } from 'lucide-react';
import { useF } from '../store';
import { Claim } from '../data/generateSampleData';
import { aging, outstanding, totals } from '../utils/calculations';
import { downloadCsv, money, moneyFull, num, pct } from '../utils/formatters';
import { ChartCard, ChartTip, Kpi } from '../components/ui';

export default function ArAging() {
  const f = useF();
  const t = totals(f.claims);
  const buckets = aging(f.claims);
  const ar90Plus = buckets.filter((b) => ['91-120', '120+'].includes(b.bucket)).reduce((s, b) => s + b.ar, 0);
  const highValueOpen = [...f.claims]
    .map((c: Claim) => ({ ...c, arBalance: outstanding(c) }))
    .filter((c) => c.arBalance > 0)
    .sort((a, b) => b.arBalance - a.arBalance)
    .slice(0, 15);

  const ax = { tick: { fontSize: 11, fill: '#64748b' }, axisLine: false, tickLine: false };

  return (
    <div className="space-y-5">
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <Kpi label="Outstanding A/R" value={money(t.ar)} change={null as any} spark={[]} goodWhenUp={false} tip="Total unpaid claim balance after payments and adjustments." color="#4f46e5" />
        <Kpi label="A/R 90+ Days" value={money(ar90Plus)} change={null as any} spark={[]} goodWhenUp={false} tip="Outstanding A/R aged over 90 days." color="#ef4444" />
        <Kpi label="90+ Share of A/R" value={pct(t.ar ? (ar90Plus / t.ar) * 100 : 0)} change={null as any} spark={[]} goodWhenUp={false} tip="Percentage of total A/R in 91-120 and 120+ buckets." color="#f59e0b" />
        <Kpi label="Open A/R Claims" value={num(f.claims.filter((c: Claim) => outstanding(c) > 0).length)} change={null as any} spark={[]} goodWhenUp={false} tip="Claims with positive outstanding balance." />
      </div>

      <ChartCard title="A/R aging distribution" sub="Outstanding balance by days since claim date">
        <ResponsiveContainer>
          <BarChart data={buckets}>
            <CartesianGrid vertical={false} stroke="#f1f5f9" />
            <XAxis dataKey="bucket" {...ax} />
            <YAxis {...ax} tickFormatter={money} />
            <Tooltip content={<ChartTip fmt={moneyFull} />} />
            <Bar dataKey="ar" name="Outstanding A/R" radius={[4, 4, 0, 0]}>
              {buckets.map((_, i) => (
                <Cell key={i} fill={i < 2 ? '#4f46e5' : i < 3 ? '#f59e0b' : '#ef4444'} />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </ChartCard>

      <section className="rounded-xl border border-slate-200 bg-white shadow-sm">
        <div className="flex items-center justify-between border-b border-slate-100 px-5 py-3">
          <h3 className="text-sm font-semibold text-slate-900">High-Value Outstanding A/R Claims</h3>
          <button
            type="button"
            onClick={() =>
              downloadCsv(
                highValueOpen.map((c) => ({
                  claim: c.claimNumber,
                  payer: c.payer,
                  provider: c.provider,
                  claim_date: c.claimDate,
                  billed: c.billed,
                  outstanding_ar: c.arBalance.toFixed(2),
                  status: c.status,
                })),
                'high_value_ar_claims.csv'
              )
            }
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
          >
            <Download size={13} /> Export CSV
          </button>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="text-left text-xs text-slate-500">
              <tr>
                <th className="px-5 py-2.5 font-medium">Claim #</th>
                <th className="px-5 py-2.5 font-medium">Payer</th>
                <th className="px-5 py-2.5 font-medium">Provider</th>
                <th className="px-5 py-2.5 font-medium">Claim Date</th>
                <th className="px-5 py-2.5 font-medium">Billed</th>
                <th className="px-5 py-2.5 font-medium">Outstanding A/R</th>
              </tr>
            </thead>
            <tbody>
              {highValueOpen.map((c) => (
                <tr key={c.claimNumber} className="border-t border-slate-100 hover:bg-slate-50">
                  <td className="px-5 py-2.5 font-medium text-slate-800">{c.claimNumber}</td>
                  <td className="px-5 py-2.5">{c.payer}</td>
                  <td className="px-5 py-2.5">{c.provider}</td>
                  <td className="px-5 py-2.5">{c.claimDate}</td>
                  <td className="px-5 py-2.5">{moneyFull(c.billed)}</td>
                  <td className="px-5 py-2.5 font-semibold text-indigo-700">{moneyFull(c.arBalance)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
