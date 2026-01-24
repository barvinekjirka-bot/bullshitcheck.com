export type Run = {
  id: string;
  name: string;
  status: string;
  created_at: string;
  summary: Record<string, unknown>;
};

export type ValidationIssue = {
  severity: string;
  message: string;
  suggestion?: string | null;
};

export type FileSummary = {
  name: string;
  rows: number;
  columns: string[];
};

export type ValidationReport = {
  score: number;
  issues: ValidationIssue[];
  file_summaries: FileSummary[];
};

export type ActionRow = {
  week: string;
  line: string;
  sku: string;
  qty: number;
  status: string;
  primary_constraint: string;
  deficit: string;
  earliest_feasible_week?: string | null;
  recommended_fix: string;
};

export type ComputeResult = {
  kpis: Record<string, unknown>;
  constraints: Array<Record<string, unknown>>;
  actions: ActionRow[];
};

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const res = await fetch(`${API_URL}${path}`, options);
  if (!res.ok) {
    const text = await res.text();
    throw new Error(text || `Request failed: ${res.status}`);
  }
  return res.json() as Promise<T>;
}

export async function createRun(name: string): Promise<Run> {
  return request<Run>("/runs", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ name }),
  });
}

export async function uploadFile(runId: string, file: File) {
  const data = new FormData();
  data.append("file", file);
  return request<{ status: string; file: { name: string; rows: number } }>(`/runs/${runId}/upload`, {
    method: "POST",
    body: data,
  });
}

export async function validateRun(runId: string): Promise<ValidationReport> {
  return request<ValidationReport>(`/runs/${runId}/validate`, {
    method: "POST",
  });
}

export async function computeRun(runId: string): Promise<ComputeResult> {
  return request<ComputeResult>(`/runs/${runId}/compute`, {
    method: "POST",
  });
}

export function exportRun(runId: string) {
  window.location.href = `${API_URL}/runs/${runId}/export.xlsx`;
}
