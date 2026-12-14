import { ChangeEvent, useEffect, useState } from 'react';
import { AlertCircle, CheckCircle2, Upload } from 'lucide-react';
import {
  fetchImportHistory,
  ImportHistoryItem,
  ImportResult,
  uploadClaimsCsv,
} from '../api/zestclaims';

export default function Imports() {
  const [file, setFile] = useState<File | null>(null);
  const [preview, setPreview] = useState<ImportResult | null>(null);
  const [history, setHistory] = useState<ImportHistoryItem[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadHistory = () => {
    fetchImportHistory()
      .then(setHistory)
      .catch(() => {});
  };

  useEffect(() => {
    loadHistory();
  }, []);

  const handleFile = (e: ChangeEvent<HTMLInputElement>) => {
    setFile(e.target.files?.[0] || null);
    setPreview(null);
    setError(null);
  };

  const runUpload = async (confirm: boolean) => {
    if (!file) return;
    setLoading(true);
    setError(null);
    try {
      const res = await uploadClaimsCsv(file, confirm);
      setPreview(res);
      loadHistory();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Upload failed');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-5">
      <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <h2 className="text-sm font-semibold text-slate-900">CSV Claims Data Ingestion</h2>
        <p className="mt-1 text-xs text-slate-500">
          Upload a synthetic claims CSV matching the <code>synthetic_claims</code> schema to validate rows before importing into SQLite.
        </p>

        <div className="mt-4 flex flex-wrap items-center gap-3">
          <input
            type="file"
            accept=".csv"
            onChange={handleFile}
            className="text-xs text-slate-600 file:mr-3 file:rounded-lg file:border-0 file:bg-indigo-50 file:px-3 file:py-2 file:text-xs file:font-semibold file:text-indigo-700 hover:file:bg-indigo-100"
          />
          <button
            type="button"
            disabled={!file || loading}
            onClick={() => runUpload(false)}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3.5 py-2 text-xs font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-50"
          >
            <Upload size={13} /> Validate Only
          </button>
          <button
            type="button"
            disabled={!file || loading}
            onClick={() => runUpload(true)}
            className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 px-3.5 py-2 text-xs font-medium text-white hover:bg-indigo-700 disabled:opacity-50"
          >
            <CheckCircle2 size={13} /> Validate &amp; Import
          </button>
        </div>

        {error && (
          <div className="mt-3 flex items-center gap-2 rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-700">
            <AlertCircle size={14} /> {error}
          </div>
        )}

        {preview && (
          <div className="mt-4 rounded-lg border border-slate-200 bg-slate-50 p-4 text-xs">
            <div className="font-semibold text-slate-800">
              {preview.filename} — Status: <span className="uppercase text-indigo-700">{preview.status}</span>
            </div>
            <div className="mt-2 flex flex-wrap gap-4 text-slate-600">
              <span>Total Rows: <strong>{preview.total_rows}</strong></span>
              <span className="text-emerald-700">Valid: <strong>{preview.valid_rows}</strong></span>
              <span className="text-red-600">Invalid: <strong>{preview.invalid_rows}</strong></span>
              <span>Imported: <strong>{preview.imported_rows}</strong></span>
            </div>
            {preview.errors.length > 0 && (
              <div className="mt-2 max-h-32 overflow-auto rounded border border-red-200 bg-white p-2 text-red-700">
                {preview.errors.map((er, i) => (
                  <div key={i}>Row {er.row} ({er.claim_id}): {er.error}</div>
                ))}
              </div>
            )}
          </div>
        )}
      </div>

      <section className="rounded-xl border border-slate-200 bg-white shadow-sm">
        <h3 className="border-b border-slate-100 px-5 py-3 text-sm font-semibold text-slate-900">Import History</h3>
        {history.length === 0 ? (
          <div className="p-6 text-center text-xs text-slate-500">No CSV imports recorded yet.</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="text-left text-xs text-slate-500">
                <tr>
                  <th className="px-5 py-2.5 font-medium">File</th>
                  <th className="px-5 py-2.5 font-medium">Total</th>
                  <th className="px-5 py-2.5 font-medium">Valid</th>
                  <th className="px-5 py-2.5 font-medium">Invalid</th>
                  <th className="px-5 py-2.5 font-medium">Imported</th>
                  <th className="px-5 py-2.5 font-medium">Status</th>
                </tr>
              </thead>
              <tbody>
                {history.map((h) => (
                  <tr key={h.id} className="border-t border-slate-100">
                    <td className="px-5 py-2.5 font-medium text-slate-800">{h.filename}</td>
                    <td className="px-5 py-2.5">{h.total_rows}</td>
                    <td className="px-5 py-2.5 text-emerald-700">{h.valid_rows}</td>
                    <td className="px-5 py-2.5 text-red-600">{h.invalid_rows}</td>
                    <td className="px-5 py-2.5">{h.imported_rows}</td>
                    <td className="px-5 py-2.5 uppercase text-xs font-semibold text-indigo-700">{h.status}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  );
}
