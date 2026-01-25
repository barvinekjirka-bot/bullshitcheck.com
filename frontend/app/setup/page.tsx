"use client";

import { useMemo, useRef, useState } from "react";
import { Card, CardHeader, Badge, Button, Chip } from "@/components/ui";
import { UploadCloud, CheckCircle2, AlertCircle } from "lucide-react";
import { createWorkspace, uploadSetupFile, validateSetup, ValidationReport } from "@/lib/api";

const steps = ["SKU master", "Lines + capacity", "Rates", "BOM (lite)", "Optional rules"];

type LocalFile = {
  name: string;
  status: "pending" | "uploaded" | "error";
  rows?: number;
};

export default function SetupPage() {
  const [workspaceId, setWorkspaceId] = useState<string | null>(null);
  const [files, setFiles] = useState<LocalFile[]>([]);
  const [validation, setValidation] = useState<ValidationReport | null>(null);
  const [loading, setLoading] = useState<{ upload: boolean; validate: boolean }>({
    upload: false,
    validate: false,
  });
  const [error, setError] = useState<string | null>(null);
  const [dragActive, setDragActive] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);
  const [modules, setModules] = useState({
    changeovers: false,
    campaigns: false,
    timeWindows: false,
    sharedResources: false,
    parameters: false,
    frozen: false,
  });

  const qualityTone = useMemo(() => {
    if (!validation) return "neutral" as const;
    if (validation.score >= 85) return "ok" as const;
    if (validation.score >= 60) return "risk" as const;
    return "bad" as const;
  }, [validation]);

  const ensureWorkspace = async () => {
    if (workspaceId) return workspaceId;
    const stamp = new Date().toISOString().slice(0, 16).replace("T", " ");
    const ws = await createWorkspace(`Workspace ${stamp}`);
    setWorkspaceId(ws.id);
    localStorage.setItem("pfc:workspaceId", ws.id);
    return ws.id;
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
    setError(null);
    setLoading((prev) => ({ ...prev, upload: true }));
    const currentWorkspace = await ensureWorkspace();
    const incoming = Array.from(selected).map((file) => ({ name: file.name, status: "pending" as const }));
    setFiles((prev) => [...prev, ...incoming]);

    try {
      for (const file of Array.from(selected)) {
        const result = await uploadSetupFile(currentWorkspace, file);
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
    if (!workspaceId) return;
    setError(null);
    setLoading((prev) => ({ ...prev, validate: true }));
    try {
      const report = await validateSetup(workspaceId);
      setValidation(report);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Validation failed.");
    } finally {
      setLoading((prev) => ({ ...prev, validate: false }));
    }
  };

  return (
    <div className="space-y-8">
      <Card>
        <CardHeader title="Workspace setup" subtitle="One-time onboarding" />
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
            <p className="text-sm font-semibold text-base-800 dark:text-base-100">Drop setup CSVs here</p>
            <p className="mt-2 text-xs text-base-500 dark:text-base-300">
              Required: setup_skus, setup_lines, setup_rates, setup_bom.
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
              <p className="text-sm font-semibold text-base-700 dark:text-base-200">Setup quality</p>
              <Badge tone={qualityTone} label={validation ? `${validation.score} / 100` : "Pending"} />
            </div>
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
              {!validation ? <li>Upload setup files to validate the workspace.</li> : null}
            </ul>
            {error ? <p className="text-xs text-rose-500">{error}</p> : null}
            <Button type="button" variant="outline" onClick={handleValidate} disabled={!workspaceId || loading.validate}>
              {loading.validate ? "Validating..." : "Validate setup"}
            </Button>
          </div>
        </div>
      </Card>

      <Card>
        <CardHeader title="Uploaded setup files" subtitle="Status" />
        <div className="flex flex-wrap gap-3">
          {files.length === 0 ? (
            <Chip label="No setup files yet" />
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
        <CardHeader title="Optional modules" subtitle="Enable when data is ready" />
        <div className="grid gap-4 md:grid-cols-2">
          {[
            {
              key: "changeovers",
              label: "Cleaning & changeovers",
              files: "setup_changeovers.csv",
            },
            {
              key: "campaigns",
              label: "Campaign rules",
              files: "setup_campaign_rules.csv",
            },
            {
              key: "timeWindows",
              label: "Time windows",
              files: "setup_time_windows.csv",
            },
            {
              key: "sharedResources",
              label: "Shared resources",
              files: "setup_shared_resources.csv + setup_resource_usage.csv",
            },
            {
              key: "parameters",
              label: "MOQ / pack rounding",
              files: "setup_parameters.csv",
            },
            {
              key: "frozen",
              label: "Frozen windows",
              files: "setup_frozen.csv",
            },
          ].map((item) => (
            <label
              key={item.key}
              className="flex items-start gap-3 rounded-xl border border-base-200 p-4 text-sm text-base-600 dark:border-base-700 dark:text-base-200"
            >
              <input
                type="checkbox"
                checked={modules[item.key as keyof typeof modules]}
                onChange={(event) =>
                  setModules((prev) => ({ ...prev, [item.key]: event.target.checked }))
                }
              />
              <span>
                <span className="block font-semibold text-base-800 dark:text-base-50">{item.label}</span>
                <span className="text-xs text-base-400">Requires: {item.files}</span>
              </span>
            </label>
          ))}
        </div>
      </Card>
    </div>
  );
}
