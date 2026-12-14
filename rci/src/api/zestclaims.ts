export interface HealthResponse {
  status: string;
  backend: string;
  model: string;
  database: { ok: boolean; message: string };
  ollama: { ok: boolean; message: string };
}

export interface RcmMetricsResponse {
  total_claims: number;
  total_billed: number;
  total_allowed: number;
  total_paid: number;
  denied_claims: number;
  denial_rate_pct: number;
  collection_rate_pct: number;
  revenue_gap: number;
}

export interface ChatApiResponse {
  success: boolean;
  question: string;
  validated_sql: string;
  answer: string;
  row_count: number;
  execution_time_ms: number;
  rows: Record<string, unknown>[];
  error: string | null;
}

const API_BASE = '/api';

export async function fetchHealth(): Promise<HealthResponse> {
  const res = await fetch(`${API_BASE}/health`);
  if (!res.ok) throw new Error(`Health check failed (${res.status})`);
  return res.json();
}

export async function fetchRcmMetrics(): Promise<RcmMetricsResponse> {
  const res = await fetch(`${API_BASE}/metrics`);
  if (!res.ok) throw new Error(`Metrics fetch failed (${res.status})`);
  return res.json();
}

export interface RcmInsight {
  id: string;
  title: string;
  category: string;
  severity: 'high' | 'medium' | 'low';
  metric_affected: string;
  observed_value: string;
  baseline_value: string;
  description: string;
  recommended_action: string;
}

export interface ImportResult {
  success: boolean;
  job_id: string;
  filename: string;
  status: string;
  total_rows: number;
  valid_rows: number;
  invalid_rows: number;
  imported_rows: number;
  errors: { row: number; claim_id: string; error: string }[];
}

export interface ImportHistoryItem {
  id: string;
  filename: string;
  total_rows: number;
  valid_rows: number;
  invalid_rows: number;
  imported_rows: number;
  status: string;
  created_at: string;
}

export interface AuthUser {
  id: string;
  email: string;
  full_name: string;
  role: string;
  organization_id: string;
  organization_name: string;
  org_type: string;
}

export async function sendChatQuestion(question: string): Promise<ChatApiResponse> {
  const res = await fetch(`${API_BASE}/chat`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ question }),
  });
  if (!res.ok) {
    const detail = await res.text();
    throw new Error(detail || `Chat request failed (${res.status})`);
  }
  return res.json();
}

export async function fetchAiInsights(): Promise<RcmInsight[]> {
  const res = await fetch(`${API_BASE}/ai/insights`);
  if (!res.ok) throw new Error(`Insights fetch failed (${res.status})`);
  return res.json();
}

export async function uploadClaimsCsv(file: File, confirm: boolean): Promise<ImportResult> {
  const form = new FormData();
  form.append('file', file);
  form.append('confirm', String(confirm));
  const res = await fetch(`${API_BASE}/imports/upload`, { method: 'POST', body: form });
  if (!res.ok) {
    const detail = await res.text();
    throw new Error(detail || `Upload failed (${res.status})`);
  }
  return res.json();
}

export async function fetchImportHistory(): Promise<ImportHistoryItem[]> {
  const res = await fetch(`${API_BASE}/imports/history`);
  if (!res.ok) throw new Error(`History fetch failed (${res.status})`);
  return res.json();
}

export async function loginUser(email: string, password: string): Promise<{ token: string; user: AuthUser }> {
  const res = await fetch(`${API_BASE}/auth/login`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email, password }),
  });
  if (!res.ok) throw new Error('Invalid email or password');
  return res.json();
}
