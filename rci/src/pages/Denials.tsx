import { Bar, BarChart, CartesianGrid, Legend, Line, ComposedChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { Download } from 'lucide-react';
import { useF } from '../store';
import { Claim } from '../data/generateSampleData';
import { byMonth, groupBy, totals } from '../utils/calculations';
import { downloadCsv, money, moneyFull, num, pct } from '../utils/formatters';
import { ChartCard, ChartTip, Kpi } from '../components/ui';

export default function Denials() {
  const f = useF();
  const t = totals(f.claims);
  const denied = f.claims.filter((c: Claim) => c.denied);
  const m = byMonth(f.claims);
  const reasonMap: Record<string, { reason: string; count: number; amount: number }> = {};
  for (const c of denied) {
    const code = c.denial?.code || 'CO-16';
    if (!reasonMap[code]) reasonMap[code] = { reason: `${code} · ${c.denial?.reason || 'Claim error'}`, count: 0, amount: 0 };
    reasonMap[code].count += 1;
    reasonMap[code].amount += c.billed;
  }
  const reasons = Object.values(reasonMap)
    .sort((a, b) => b.count - a.count)
    .slice(0, 8);

  const payerDenials = groupBy(f.claims, (c) => c.payer)
    .map((p) => {
      const pDenied = f.claims.filter((c: Claim) => c.payer === p.name && c.denied);
      return {
        name: p.name,
        deniedCount: pDenied.length,
        denialRate: p.charges ? (pDenied.reduce((s: number, c: Claim) => s + c.billed, 0) / p.charges) * 100 : 0,
      };
    })
    .sort((a, b) => b.denialRate - a.denialRate);

  const ax = { tick: { fontSize: 11, fill: '#64748b' }, axisLine: false, tickLine: false };

  return (
    <div className="space-y-5">
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <Kpi label="Denied Claims" value={num(denied.length)} change={null as any} spark={m.map((x) => x.deniedAmt)} goodWhenUp={false} tip="Total claims with a denial event." color="#ef4444" />
        <Kpi label="Denial Rate" value={pct(t.denialRate)} change={null as any} spark={m.map((x) => x.denialRate)} goodWhenUp={false} tip="Denied claims divided by submitted claims." color="#ef4444" />
        <Kpi label="Denied Billed Amount" value={money(denied.reduce((s: number, c: Claim) => s + c.billed, 0))} change={null as any} spark={m.map((x) => x.deniedAmt)} goodWhenUp={false} tip="Gross billed charges on denied claims." color="#f59e0b" />
        <Kpi label="Recovered Amount" value={money(denied.reduce((s: number, c: Claim) => s + (c.denial?.recovered || 0), 0))} change={null as any} spark={[]} goodWhenUp={true} tip="Amount recovered after denial appeal/resubmission." color="#10b981" />
      </div>

      <div className="grid gap-5 lg:grid-cols-2">
        <ChartCard title="Top denial reasons" sub="By claim count">
          <ResponsiveContainer>
            <BarChart data={reasons} layout="vertical" margin={{ left: 70 }}>
              <CartesianGrid horizontal={false} stroke="#f1f5f9" />
              <XAxis type="number" {...ax} />
              <YAxis type="category" dataKey="reason" {...ax} width={160} />
              <Tooltip content={<ChartTip fmt={num} />} />
              <Bar dataKey="count" name="Denied Claims" fill="#ef4444" radius={[0, 4, 4, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </ChartCard>

        <ChartCard title="Monthly denial trend" sub="Denied amount & denial rate">
          <ResponsiveContainer>
            <ComposedChart data={m}>
              <CartesianGrid vertical={false} stroke="#f1f5f9" />
              <XAxis dataKey="month" {...ax} />
              <YAxis yAxisId="l" {...ax} tickFormatter={money} />
              <YAxis yAxisId="r" orientation="right" {...ax} tickFormatter={(v) => `${v}%`} />
              <Tooltip content={<ChartTip fmt={moneyFull} />} />
              <Legend wrapperStyle={{ fontSize: 12 }} />
              <Bar yAxisId="l" dataKey="deniedAmt" name="Denied Amount" fill="#ef4444" radius={[4, 4, 0, 0]} />
              <Line yAxisId="r" dataKey="denialRate" name="Denial Rate (%)" stroke="#f59e0b" strokeWidth={2} />
            </ComposedChart>
          </ResponsiveContainer>
        </ChartCard>
      </div>

      <section className="rounded-xl border border-slate-200 bg-white shadow-sm">
        <div className="flex items-center justify-between border-b border-slate-100 px-5 py-3">
          <h3 className="text-sm font-semibold text-slate-900">Payer-wise Denial Analysis</h3>
          <button
            type="button"
            onClick={() => downloadCsv(payerDenials, 'denial_analysis_by_payer.csv')}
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
                <th className="px-5 py-2.5 font-medium">Denied Claims</th>
                <th className="px-5 py-2.5 font-medium">Denial Share (%)</th>
              </tr>
            </thead>
            <tbody>
              {payerDenials.map((p) => (
                <tr key={p.name} className="border-t border-slate-100 hover:bg-slate-50">
                  <td className="px-5 py-2.5 font-medium text-slate-800">{p.name}</td>
                  <td className="px-5 py-2.5">{num(p.deniedCount)}</td>
                  <td className="px-5 py-2.5 text-red-600 font-medium">{pct(p.denialRate)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
