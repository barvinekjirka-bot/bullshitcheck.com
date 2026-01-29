export type Run = {
  id: string;
  name: string;
  status: string;
  created_at: string;
  summary: Record<string, unknown>;
  workspace_id?: string | null;
};

export type Workspace = {
  id: string;
  name: string;
  created_at: string;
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

export type IssueItem = {
  type: "vague_language" | "missing_anchor" | "non_actionable" | "contradiction";
  severity: "high" | "medium" | "low";
  location: string;
  missing: Array<"metric" | "time_period" | "baseline" | "action">;
  why: string;
  fix: string;
  claim_id?: string | null;
  tags?: string[] | null;
};

export type AnalyzeTextResponse = {
  mode: "executive" | "audit";
  score: number;
  label: "SOLID" | "QUESTIONABLE" | "RISKY";
  counts: {
    high: number;
    medium: number;
    low: number;
  };
  raw_points: number;
  score_base: number;
  hard_rules: Record<string, boolean>;
  top_issues: Array<{
    type: IssueItem["type"];
    severity: IssueItem["severity"];
    location: string;
    impact: number;
  }>;
  issues: IssueItem[];
  summary: {
    high: number;
    medium: number;
    low: number;
  };
};

export type AnalyzeTextRequest = {
  text: string;
  tone: "polite" | "direct" | "brutal";
  input_style: "plain" | "structured";
  mode: "executive" | "audit";
  evidence_keywords?: string[] | null;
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

export async function createRun(name: string, workspaceId?: string): Promise<Run> {
  return request<Run>("/runs", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ name, workspace_id: workspaceId }),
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

export async function createWorkspace(name: string): Promise<Workspace> {
  return request<Workspace>("/workspaces", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ name }),
  });
}

export async function uploadSetupFile(workspaceId: string, file: File) {
  const data = new FormData();
  data.append("file", file);
  return request<{ status: string; file: { name: string; rows: number } }>(
    `/workspaces/${workspaceId}/setup/upload`,
    {
      method: "POST",
      body: data,
    }
  );
}

export async function validateSetup(workspaceId: string): Promise<ValidationReport> {
  return request<ValidationReport>(`/workspaces/${workspaceId}/setup/validate`, {
    method: "POST",
  });
}

export function exportRun(runId: string) {
  window.location.href = `${API_URL}/runs/${runId}/export.xlsx`;
}

export async function analyzeText(payload: AnalyzeTextRequest): Promise<AnalyzeTextResponse> {
  return request<AnalyzeTextResponse>("/analyze-text", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}

export async function analyzeFile(file: File, sheet: string, columns: string): Promise<AnalyzeTextResponse> {
  const data = new FormData();
  data.append("file", file);
  data.append("sheet", sheet);
  data.append("columns", columns);
  return request<AnalyzeTextResponse>("/analyze-file", {
    method: "POST",
    body: data,
  });
}

export type ExcelMetadata = {
  sheets: string[];
  columns: Record<string, string[]>;
};

export async function fetchExcelMetadata(file: File): Promise<ExcelMetadata> {
  const data = new FormData();
  data.append("file", file);
  return request<ExcelMetadata>("/excel-metadata", {
    method: "POST",
    body: data,
  });
}

export async function extractExcelText(file: File, sheet: string, columns: string): Promise<{ text: string }> {
  const data = new FormData();
  data.append("file", file);
  data.append("sheet", sheet);
  data.append("columns", columns);
  return request<{ text: string }>("/excel-extract", {
    method: "POST",
    body: data,
  });
}

export async function fetchExcelPreview(
  file: File,
  sheet: string,
  columns: string,
  rowTemplate: string
): Promise<{ preview: string[] }> {
  const data = new FormData();
  data.append("file", file);
  data.append("sheet", sheet);
  data.append("columns", columns);
  data.append("row_template", rowTemplate);
  return request<{ preview: string[] }>("/excel-preview", {
    method: "POST",
    body: data,
  });
}
