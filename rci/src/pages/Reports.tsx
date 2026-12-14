import { Download, FileSpreadsheet } from 'lucide-react';
import { useF } from '../store';
import { aging, byMonth, groupBy, totals } from '../utils/calculations';
import { downloadCsv, moneyFull, num, pct } from '../utils/formatters';

export default function Reports() {
  const f = useF();
  const t = totals(f.claims);
  const monthly = byMonth(f.claims);
  const payers = groupBy(f.claims, (c) => c.payer);
  const buckets = aging(f.claims);

  const cards = [
    {
      title: 'Monthly RCM Summary',
      desc: `${monthly.length} service months matching active filters (${f.range[0]} to ${f.range[1]}).`,
      onExport: () => downloadCsv(monthly, 'monthly_rcm_summary.csv'),
    },
    {
      title: 'Payer Performance Report',
      desc: `${payers.length} payers with charges, collections, adjustments, and outstanding A/R.`,
      onExport: () => downloadCsv(payers, 'payer_performance_report.csv'),
    },
    {
      title: 'A/R Aging Report',
      desc: `5 standard aging buckets totaling ${moneyFull(t.ar)} outstanding A/R.`,
      onExport: () => downloadCsv(buckets, 'ar_aging_report.csv'),
    },
    {
      title: 'Filtered Claims Detail Export',
      desc: `${num(f.claims.length)} claims matching current organization, payer, provider, and date filters.`,
      onExport: () =>
        downloadCsv(
          f.claims.map((c: any) => ({
            claim: c.claimNumber,
            org: c.org,
            payer: c.payer,
            provider: c.provider,
            service_date: c.serviceDate,
            claim_date: c.claimDate,
            billed: c.billed,
            paid: c.paid + c.patientPaid,
            status: c.status,
          })),
          'filtered_claims_report.csv'
        ),
    },
  ];

  return (
    <div className="space-y-5">
      <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <h2 className="text-sm font-semibold text-slate-900">Active Report Scope</h2>
        <p className="mt-1 text-xs text-slate-500">
          All exported totals match your selected header filters: <strong>{num(f.claims.length)}</strong> claims •
          Charges <strong>{moneyFull(t.charges)}</strong> • Payments <strong>{moneyFull(t.payments)}</strong> •
          NCR <strong>{pct(t.ncr)}</strong>
        </p>
      </div>

      <div className="grid gap-4 md:grid-cols-2">
        {cards.map((c) => (
          <div key={c.title} className="flex flex-col justify-between rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
            <div>
              <div className="mb-2 inline-flex h-9 w-9 items-center justify-center rounded-lg bg-indigo-50 text-indigo-600">
                <FileSpreadsheet size={18} />
              </div>
              <h3 className="text-sm font-semibold text-slate-900">{c.title}</h3>
              <p className="mt-1 text-xs text-slate-500">{c.desc}</p>
            </div>
            <button
              type="button"
              onClick={c.onExport}
              className="mt-4 inline-flex w-fit items-center gap-1.5 rounded-lg bg-indigo-600 px-3.5 py-2 text-xs font-medium text-white hover:bg-indigo-700"
            >
              <Download size={13} /> Download CSV
            </button>
          </div>
        ))}
      </div>
    </div>
  );
}
