import { FormEvent, useEffect, useState } from 'react';
import {
  AlertCircle,
  Bot,
  ChevronDown,
  ChevronUp,
  Code2,
  Database,
  Download,
  Loader2,
  Send,
  Sparkles,
  Trash2,
  User,
} from 'lucide-react';
import {
  ChatApiResponse,
  fetchAiInsights,
  fetchHealth,
  fetchRcmMetrics,
  HealthResponse,
  RcmInsight,
  RcmMetricsResponse,
  sendChatQuestion,
} from '../api/zestclaims';
import { downloadCsv, moneyFull, num, pct } from '../utils/formatters';

interface ChatMessage {
  id: string;
  role: 'user' | 'assistant';
  text?: string;
  payload?: ChatApiResponse;
  error?: string;
}

const EXAMPLE_PROMPTS = [
  'What is the total billed amount and total paid amount?',
  'What is the overall denial rate?',
  'Compare billed amount versus paid amount by insurance type.',
  'Which reason codes occur most frequently for denied claims?',
  'Show monthly claim volume and total paid amount trends.',
  'Show the top 10 providers by total billed amount.',
];

function splitVerifiedAndAi(answer: string): { dbBlock: string | null; aiBlock: string } {
  const marker = '**Verified Database Numbers:**';
  if (!answer.includes(marker)) {
    return { dbBlock: null, aiBlock: answer };
  }
  const idx = answer.indexOf('\n\n');
  if (idx === -1) {
    return { dbBlock: answer.replace(marker, '').trim(), aiBlock: '' };
  }
  return {
    dbBlock: answer.slice(0, idx).replace(marker, '').trim(),
    aiBlock: answer.slice(idx + 2).trim(),
  };
}

export default function AiAssistant() {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [metrics, setMetrics] = useState<RcmMetricsResponse | null>(null);
  const [insights, setInsights] = useState<RcmInsight[]>([]);
  const [backendOffline, setBackendOffline] = useState<string | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [openSqlIds, setOpenSqlIds] = useState<Record<string, boolean>>({});

  useEffect(() => {
    let active = true;
    Promise.all([fetchHealth(), fetchRcmMetrics(), fetchAiInsights()])
      .then(([h, m, ins]) => {
        if (!active) return;
        setHealth(h);
        setMetrics(m);
        setInsights(ins);
        setBackendOffline(null);
      })
      .catch((err) => {
        if (!active) return;
        setBackendOffline(
          err instanceof Error ? err.message : 'Unable to reach ZestClaims backend API on port 8000.'
        );
      });
    return () => {
      active = false;
    };
  }, []);

  const ask = async (question: string) => {
    const trimmed = question.trim();
    if (!trimmed || loading) return;

    const userMsg: ChatMessage = {
      id: `u-${Date.now()}`,
      role: 'user',
      text: trimmed,
    };
    setMessages((prev) => [...prev, userMsg]);
    setInput('');
    setLoading(true);

    try {
      const data = await sendChatQuestion(trimmed);
      setMessages((prev) => [
        ...prev,
        {
          id: `a-${Date.now()}`,
          role: 'assistant',
          payload: data,
          error: data.success ? undefined : data.error || 'Query failed',
        },
      ]);
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        {
          id: `e-${Date.now()}`,
          role: 'assistant',
          error: err instanceof Error ? err.message : 'Failed to reach backend API.',
        },
      ]);
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = (e: FormEvent) => {
    e.preventDefault();
    ask(input);
  };

  const toggleSql = (id: string) => {
    setOpenSqlIds((prev) => ({ ...prev, [id]: !prev[id] }));
  };

  return (
    <div className="space-y-5">
      {/* Live Backend & Database KPI Strip */}
      <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2.5">
            <div className="grid h-9 w-9 place-items-center rounded-lg bg-indigo-50 text-indigo-600">
              <Sparkles size={18} />
            </div>
            <div>
              <h2 className="text-sm font-semibold text-slate-900">ZestClaims AI Engine</h2>
              <p className="text-xs text-slate-500">
                Natural-language Text-to-SQL with SQLGlot AST safety &amp; local Ollama inference
              </p>
            </div>
          </div>
          <div className="flex flex-wrap items-center gap-2 text-xs">
            <span
              className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 font-medium ${
                health?.database.ok
                  ? 'border-emerald-200 bg-emerald-50 text-emerald-700'
                  : 'border-red-200 bg-red-50 text-red-700'
              }`}
            >
              <Database size={12} />
              {health?.database.ok ? health.database.message : 'DB Offline'}
            </span>
            <span
              className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 font-medium ${
                health?.ollama.ok
                  ? 'border-indigo-200 bg-indigo-50 text-indigo-700'
                  : 'border-amber-200 bg-amber-50 text-amber-700'
              }`}
            >
              <Bot size={12} />
              {health?.ollama.ok ? health.model : health?.ollama.message || 'Ollama Checking...'}
            </span>
            {messages.length > 0 && (
              <button
                type="button"
                onClick={() => setMessages([])}
                className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-2.5 py-1 text-slate-600 hover:bg-slate-50"
              >
                <Trash2 size={12} /> Clear chat
              </button>
            )}
          </div>
        </div>

        {backendOffline && (
          <div className="mt-3 flex items-center gap-2 rounded-lg border border-amber-200 bg-amber-50 px-3 py-2 text-xs text-amber-800">
            <AlertCircle size={14} />
            <span>
              Backend API unreachable ({backendOffline}). Start it with{' '}
              <code className="font-mono font-semibold">uvicorn api:app --port 8000</code> inside{' '}
              <code className="font-mono font-semibold">backend/</code>.
            </span>
          </div>
        )}

        {metrics && (
          <div className="mt-4 grid grid-cols-2 gap-3 border-t border-slate-100 pt-3 sm:grid-cols-5">
            <div>
              <div className="text-[11px] font-medium uppercase text-slate-400">DB Claims</div>
              <div className="text-base font-semibold text-slate-900">{num(metrics.total_claims)}</div>
            </div>
            <div>
              <div className="text-[11px] font-medium uppercase text-slate-400">Total Billed</div>
              <div className="text-base font-semibold text-slate-900">{moneyFull(metrics.total_billed)}</div>
            </div>
            <div>
              <div className="text-[11px] font-medium uppercase text-slate-400">Total Paid</div>
              <div className="text-base font-semibold text-emerald-600">{moneyFull(metrics.total_paid)}</div>
            </div>
            <div>
              <div className="text-[11px] font-medium uppercase text-slate-400">Collection Rate</div>
              <div className="text-base font-semibold text-indigo-600">{pct(metrics.collection_rate_pct)}</div>
            </div>
            <div>
              <div className="text-[11px] font-medium uppercase text-slate-400">Denial Rate</div>
              <div className="text-base font-semibold text-red-600">{pct(metrics.denial_rate_pct)}</div>
            </div>
          </div>
        )}
      </div>

      {/* Deterministic AI Anomaly & Insight Cards */}
      {insights.length > 0 && (
        <div className="grid gap-3 md:grid-cols-2">
          {insights.map((ins) => (
            <div key={ins.id} className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
              <div className="flex items-center justify-between gap-2">
                <span className="text-[11px] font-semibold uppercase tracking-wide text-indigo-600">
                  {ins.category}
                </span>
                <span
                  className={`rounded-full px-2 py-0.5 text-[11px] font-semibold uppercase ${
                    ins.severity === 'high'
                      ? 'bg-red-50 text-red-700'
                      : 'bg-amber-50 text-amber-700'
                  }`}
                >
                  {ins.severity}
                </span>
              </div>
              <h3 className="mt-1 text-sm font-semibold text-slate-900">{ins.title}</h3>
              <p className="mt-1 text-xs text-slate-600">{ins.description}</p>
              <div className="mt-2 flex flex-wrap gap-3 text-xs font-medium text-slate-700">
                <span>Observed: <strong>{ins.observed_value}</strong></span>
                <span className="text-slate-400">|</span>
                <span>Baseline: <strong>{ins.baseline_value}</strong></span>
              </div>
              <div className="mt-2 rounded-lg bg-slate-50 px-2.5 py-1.5 text-[11px] text-slate-600">
                <strong>Action:</strong> {ins.recommended_action}
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Quick Prompts */}
      <div className="flex flex-wrap gap-2">
        {EXAMPLE_PROMPTS.map((q) => (
          <button
            key={q}
            type="button"
            disabled={loading}
            onClick={() => ask(q)}
            className="rounded-full border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 shadow-sm transition hover:border-indigo-300 hover:bg-indigo-50 hover:text-indigo-700 disabled:opacity-50"
          >
            {q}
          </button>
        ))}
      </div>

      {/* Chat Workspace */}
      <div className="space-y-4 rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        {messages.length === 0 ? (
          <div className="py-10 text-center text-sm text-slate-500">
            Ask any healthcare RCM question below—or click a quick prompt above—to generate validated SQL and view live database results.
          </div>
        ) : (
          <div className="space-y-4">
            {messages.map((m) => {
              if (m.role === 'user') {
                return (
                  <div key={m.id} className="flex justify-end gap-2.5">
                    <div className="max-w-2xl rounded-2xl rounded-tr-sm bg-indigo-600 px-4 py-2.5 text-sm text-white shadow-sm">
                      {m.text}
                    </div>
                    <div className="grid h-8 w-8 shrink-0 place-items-center rounded-full bg-indigo-100 text-indigo-700">
                      <User size={15} />
                    </div>
                  </div>
                );
              }

              const payload = m.payload;
              const { dbBlock, aiBlock } = splitVerifiedAndAi(payload?.answer || '');
              const rows = payload?.rows || [];
              const cols = rows.length > 0 ? Object.keys(rows[0]) : [];
              const sqlOpen = !!openSqlIds[m.id];

              return (
                <div key={m.id} className="flex gap-3">
                  <div className="grid h-8 w-8 shrink-0 place-items-center rounded-full bg-slate-900 text-white">
                    <Bot size={15} />
                  </div>
                  <div className="min-w-0 flex-1 space-y-3 rounded-2xl rounded-tl-sm border border-slate-200 bg-slate-50/70 p-4">
                    {m.error && (
                      <div className="flex items-start gap-2 rounded-lg border border-red-200 bg-red-50 p-3 text-xs text-red-700">
                        <AlertCircle size={15} className="mt-0.5 shrink-0" />
                        <span>{m.error}</span>
                      </div>
                    )}

                    {dbBlock && (
                      <div className="rounded-lg border border-emerald-200 bg-white p-3">
                        <div className="mb-1.5 inline-flex items-center gap-1 rounded bg-emerald-50 px-2 py-0.5 text-[11px] font-semibold text-emerald-700">
                          <Database size={11} /> Verified Database Numbers
                        </div>
                        <pre className="whitespace-pre-wrap font-sans text-sm text-slate-800">
                          {dbBlock}
                        </pre>
                      </div>
                    )}

                    {aiBlock && (
                      <div>
                        <div className="mb-1 inline-flex items-center gap-1 rounded bg-indigo-50 px-2 py-0.5 text-[11px] font-semibold text-indigo-700">
                          <Sparkles size={11} /> AI Explanation
                        </div>
                        <p className="text-sm leading-relaxed text-slate-700">{aiBlock}</p>
                      </div>
                    )}

                    {payload && (
                      <div className="flex flex-wrap items-center gap-3 text-xs text-slate-500">
                        <span>
                          {payload.row_count} row(s) • {payload.execution_time_ms.toFixed(1)} ms
                        </span>
                        {payload.validated_sql && (
                          <button
                            type="button"
                            onClick={() => toggleSql(m.id)}
                            className="inline-flex items-center gap-1 font-medium text-indigo-600 hover:underline"
                          >
                            <Code2 size={13} />
                            {sqlOpen ? 'Hide SQL' : 'View SQL'}
                            {sqlOpen ? <ChevronUp size={13} /> : <ChevronDown size={13} />}
                          </button>
                        )}
                        {rows.length > 0 && (
                          <button
                            type="button"
                            onClick={() => downloadCsv(rows as Record<string, any>[], 'zestrcm_query.csv')}
                            className="ml-auto inline-flex items-center gap-1 rounded-md border border-slate-200 bg-white px-2.5 py-1 font-medium text-slate-700 hover:bg-slate-50"
                          >
                            <Download size={12} /> Export CSV
                          </button>
                        )}
                      </div>
                    )}

                    {sqlOpen && payload?.validated_sql && (
                      <pre className="overflow-x-auto rounded-lg bg-slate-900 p-3 font-mono text-xs text-emerald-300">
                        {payload.validated_sql}
                      </pre>
                    )}

                    {rows.length > 0 && (
                      <div className="max-h-64 overflow-auto rounded-lg border border-slate-200 bg-white">
                        <table className="w-full text-left text-xs">
                          <thead className="sticky top-0 bg-slate-50 text-slate-500">
                            <tr>
                              {cols.map((c) => (
                                <th key={c} className="whitespace-nowrap border-b border-slate-200 px-3 py-2 font-semibold">
                                  {c}
                                </th>
                              ))}
                            </tr>
                          </thead>
                          <tbody>
                            {rows.slice(0, 50).map((row, idx) => (
                              <tr key={idx} className="border-b border-slate-100 last:border-0 hover:bg-slate-50">
                                {cols.map((c) => (
                                  <td key={c} className="whitespace-nowrap px-3 py-1.5 text-slate-700">
                                    {String(row[c] ?? '')}
                                  </td>
                                ))}
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                    )}
                  </div>
                </div>
              );
            })}

            {loading && (
              <div className="flex items-center gap-2 text-xs text-slate-500">
                <Loader2 size={15} className="animate-spin text-indigo-600" />
                Generating SQL, validating AST, and querying database...
              </div>
            )}
          </div>
        )}

        <form onSubmit={handleSubmit} className="flex gap-2 border-t border-slate-100 pt-4">
          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Ask ZestClaims AI (e.g. Which payer has the highest denial rate?)..."
            className="h-10 flex-1 rounded-lg border border-slate-200 px-3.5 text-sm outline-none focus:border-indigo-500 focus:ring-2 focus:ring-indigo-100"
          />
          <button
            type="submit"
            disabled={loading || !input.trim()}
            className="inline-flex h-10 items-center gap-1.5 rounded-lg bg-indigo-600 px-4 text-sm font-medium text-white transition hover:bg-indigo-700 disabled:opacity-50"
          >
            <Send size={14} /> Ask AI
          </button>
        </form>
      </div>
    </div>
  );
}
