"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { Card, CardHeader, Badge, Button, Chip } from "@/components/ui";
import { UploadCloud, CheckCircle2, AlertCircle } from "lucide-react";
import { createRun, uploadFile, validateRun, computeRun, ValidationReport, ComputeResult } from "@/lib/api";
import { useRouter } from "next/navigation";

const steps = ["Upload", "Map columns", "Validate", "Compute"];

type LocalFile = {
  name: string;
  status: "pending" | "uploaded" | "error";
  rows?: number;
};

export default function UploadPage() {
  const router = useRouter();
  const [runId, setRunId] = useState<string | null>(null);
  const [workspaceId, setWorkspaceId] = useState<string | null>(null);
  const [files, setFiles] = useState<LocalFile[]>([]);
  const [validation, setValidation] = useState<ValidationReport | null>(null);
  const [compute, setCompute] = useState<ComputeResult | null>(null);
  const [loading, setLoading] = useState<{ upload: boolean; validate: boolean; compute: boolean }>({
    upload: false,
    validate: false,
    compute: false,
  });
  const [error, setError] = useState<string | null>(null);
  const [dragActive, setDragActive] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);

  const qualityTone = useMemo(() => {
    if (!validation) return "neutral" as const;
    if (validation.score >= 85) return "ok" as const;
    if (validation.score >= 60) return "risk" as const;
    return "bad" as const;
  }, [validation]);

  useEffect(() => {
    const stored = localStorage.getItem("pfc:workspaceId");
    if (stored) setWorkspaceId(stored);
  }, []);

  const ensureRun = async () => {
    if (runId) return runId;
    const stamp = new Date().toISOString().slice(0, 16).replace("T", " ");
    const run = await createRun(`Run ${stamp}`, workspaceId ?? undefined);
    setRunId(run.id);
    localStorage.setItem("pfc:lastRunId", run.id);
    return run.id;
  };

  const ensureWorkspaceFromStorage = () => {
    if (workspaceId) return workspaceId;
    const stored = localStorage.getItem("pfc:workspaceId");
    if (stored) setWorkspaceId(stored);
    return stored;
  };

  const setFileStatus = (name: string, status: LocalFile["status"], rows?: number) => {
    setFiles((prev) => {
      const existing = prev.find((file) => file.name === name);
      if (!existing) return prev;
      return prev.map((file) => (file.name === name ? { ...file, status, rows: rows ?? file.rows } : file));
    });
  };

  const handleFileUpload = async (selected: FileList | null) => {
    if (!selected) return;
    ensureWorkspaceFromStorage();
    setError(null);
    setLoading((prev) => ({ ...prev, upload: true }));
    const currentRunId = await ensureRun();
    const incoming = Array.from(selected).map((file) => ({ name: file.name, status: "pending" as const }));
    setFiles((prev) => [...prev, ...incoming]);

    try {
      for (const file of Array.from(selected)) {
        const result = await uploadFile(currentRunId, file);
        setFileStatus(file.name, "uploaded", result.file.rows);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Upload failed.");
      Array.from(selected).forEach((file) => setFileStatus(file.name, "error"));
    } finally {
      setLoading((prev) => ({ ...prev, upload: false }));
    }
  };

  const handleValidate = async () => {
    if (!runId) return;
    setError(null);
    setLoading((prev) => ({ ...prev, validate: true }));
    try {
      const report = await validateRun(runId);
      setValidation(report);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Validation failed.");
    } finally {
      setLoading((prev) => ({ ...prev, validate: false }));
    }
  };

  const handleCompute = async () => {
    if (!runId) return;
    setError(null);
    setLoading((prev) => ({ ...prev, compute: true }));
    try {
      const result = await computeRun(runId);
      setCompute(result);
      localStorage.setItem("pfc:lastResult", JSON.stringify(result));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Compute failed.");
    } finally {
      setLoading((prev) => ({ ...prev, compute: false }));
    }
  };

  const fileSummaries = validation?.file_summaries ?? [];

  return (
    <div className="space-y-8">
      <Card>
        <CardHeader title="Upload wizard" subtitle="Step-by-step" />
        <div className="mb-6 flex flex-wrap gap-3">
          {steps.map((step, index) => (
            <div key={step} className="flex items-center gap-3">
              <div className="flex h-8 w-8 items-center justify-center rounded-full border border-base-200 text-sm font-semibold text-base-600 dark:border-base-700 dark:text-base-200">
                {index + 1}
              </div>
              <span className="text-sm font-medium text-base-700 dark:text-base-200">{step}</span>
            </div>
          ))}
        </div>
        <div className="grid gap-6 md:grid-cols-2">
          <div
            className={`rounded-xl border border-dashed p-6 text-center transition ${
              dragActive
                ? "border-accent-600 bg-accent-500/10"
                : "border-base-200 bg-white/60 dark:border-base-700 dark:bg-base-800/40"
            }`}
            onDragOver={(event) => {
              event.preventDefault();
              setDragActive(true);
            }}
            onDragLeave={() => setDragActive(false)}
            onDrop={(event) => {
              event.preventDefault();
              setDragActive(false);
              handleFileUpload(event.dataTransfer.files);
            }}
          >
            <UploadCloud className="mx-auto mb-3" size={28} />
            <p className="text-sm font-semibold text-base-800 dark:text-base-100">Drop weekly CSVs here</p>
            <p className="mt-2 text-xs text-base-500 dark:text-base-300">
              Required weekly files: run_demand, run_inventory, run_inbound. Optional: run_production_plan.
            </p>
            <input
              className="hidden"
              type="file"
              multiple
              accept=".csv,.xlsx"
              ref={inputRef}
              onChange={(event) => handleFileUpload(event.target.files)}
            />
            <div className="mt-4">
              <Button
                variant="outline"
                type="button"
                disabled={loading.upload}
                onClick={() => inputRef.current?.click()}
              >
                {loading.upload ? "Uploading..." : "Browse files"}
              </Button>
            </div>
          </div>
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <p className="text-sm font-semibold text-base-700 dark:text-base-200">Data quality score</p>
              <Badge tone={qualityTone} label={validation ? `${validation.score} / 100` : "Pending"} />
            </div>
            {!workspaceId ? (
              <p className="text-xs text-amber-500">
                No workspace found. Please complete Setup first so rates/lines can be used for compute.
              </p>
            ) : null}
            {loading.validate ? (
              <div className="grid gap-2">
                <div className="skeleton h-2 w-2/3" />
                <div className="skeleton h-2 w-full" />
                <div className="skeleton h-2 w-4/5" />
              </div>
            ) : null}
            <ul className="space-y-2 text-sm text-base-600 dark:text-base-300">
              {validation?.issues?.map((issue, idx) => (
                <li key={`${issue.message}-${idx}`} className="flex items-start gap-2">
                  {issue.severity === "error" ? (
                    <AlertCircle size={16} className="mt-0.5 text-rose-500" />
                  ) : (
                    <CheckCircle2 size={16} className="mt-0.5 text-accent-600" />
                  )}
                  <span>
                    {issue.message}
                    {issue.suggestion ? <span className="text-xs text-base-400"> — {issue.suggestion}</span> : null}
                  </span>
                </li>
              ))}
              {!validation ? <li>Upload files to get a quality report.</li> : null}
            </ul>
            {error ? <p className="text-xs text-rose-500">{error}</p> : null}
            <div className="flex flex-wrap gap-3">
              <Button type="button" variant="outline" onClick={handleValidate} disabled={!runId || loading.validate}>
                {loading.validate ? "Validating..." : "Validate"}
              </Button>
              <Button type="button" onClick={handleCompute} disabled={!runId || loading.compute}>
                {loading.compute ? "Computing..." : "Compute feasibility"}
              </Button>
              {compute ? (
                <Button type="button" variant="ghost" onClick={() => router.push(`/actions?runId=${runId}`)}>
                  Open action list
                </Button>
              ) : null}
            </div>
          </div>
        </div>
      </Card>

      <Card>
        <CardHeader title="Uploaded files" subtitle="Status" />
        <div className="flex flex-wrap gap-3">
          {files.length === 0 ? (
            <Chip label="No files uploaded yet" />
          ) : (
            files.map((file) => (
              <Chip
                key={file.name}
                label={`${file.name} ${file.status === "uploaded" ? "(ok)" : file.status === "error" ? "(error)" : "(pending)"}`}
              />
            ))
          )}
        </div>
      </Card>

      <Card>
        <CardHeader title="Column mapping" subtitle="Detected" />
        {fileSummaries.length === 0 ? (
          <p className="text-sm text-base-500 dark:text-base-300">Waiting for validation to list detected columns.</p>
        ) : (
          <div className="grid gap-4 md:grid-cols-2">
            {fileSummaries.map((summary) => (
              <div key={summary.name} className="rounded-xl border border-base-200 p-4 dark:border-base-700">
                <p className="text-sm font-semibold text-base-700 dark:text-base-200">{summary.name}</p>
                <div className="mt-3 flex flex-wrap gap-2">
                  {summary.columns.slice(0, 12).map((col) => (
                    <Chip key={`${summary.name}-${col}`} label={col} />
                  ))}
                </div>
              </div>
            ))}
          </div>
        )}
      </Card>
    </div>
  );
}
