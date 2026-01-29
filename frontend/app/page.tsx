"use client";

import { useMemo, useState } from "react";
import {
  analyzeText,
  fetchExcelMetadata,
  extractExcelText,
  fetchExcelPreview,
  AnalyzeTextResponse,
  ExcelMetadata,
} from "@/lib/api";

const placeholderText = `Just paste your text here...`;

export default function HomePage() {
  const [text, setText] = useState("");
  const [result, setResult] = useState<AnalyzeTextResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [excelFile, setExcelFile] = useState<File | null>(null);
  const [showExcelModal, setShowExcelModal] = useState(false);
  const [sheetName, setSheetName] = useState("");
  const [columnList, setColumnList] = useState<string[]>([]);
  const [excelMeta, setExcelMeta] = useState<ExcelMetadata | null>(null);
  const [excelStatus, setExcelStatus] = useState<string | null>(null);
  const [excelReady, setExcelReady] = useState(false);
  const [rowTemplate, setRowTemplate] = useState("");
  const [previewRows, setPreviewRows] = useState<string[]>([]);
  const [mode, setMode] = useState<"executive" | "audit">("audit");

  const scoreTone = useMemo(() => {
    if (!result) return "text-base-100";
    if (result.score >= 61) return "text-rose-400";
    if (result.score >= 31) return "text-amber-300";
    return "text-emerald-300";
  }, [result]);

  const handleSubmit = async () => {
    setError(null);
    setLoading(true);
    try {
      const data = await analyzeText({
        text,
        tone: "brutal",
        input_style: "structured",
        mode,
        evidence_keywords: null,
      });
      setResult(data);
    } catch (err) {
      const message = err instanceof Error ? err.message : "Request failed.";
      if (message.includes("Text is too short")) {
        setError("Please enter at least 5 words.");
      } else {
        setError(message);
      }
    } finally {
      setLoading(false);
    }
  };

  const handleExcelPick = async (file: File | null) => {
    setExcelFile(file);
    if (!file) {
      return;
    }
    setExcelStatus(`Excel attached: ${file.name}. Loading sheets...`);
    setExcelReady(false);
    setError(null);
    setLoading(true);
    try {
      const meta = await fetchExcelMetadata(file);
      setExcelMeta(meta);
      setSheetName(meta.sheets[0] ?? "");
      setColumnList([]);
      setShowExcelModal(true);
      setExcelReady(true);
      setExcelStatus(`Excel ready: ${file.name}. Select sheet + columns.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Request failed.");
      const message = err instanceof Error ? err.message : "Request failed.";
      setExcelStatus(`Excel failed: ${message}`);
    } finally {
      setLoading(false);
    }
  };

  const handleExcelAnalyze = async () => {
    if (!excelFile) return;
    setError(null);
    setLoading(true);
    try {
      setExcelStatus(`Reading Excel: ${excelFile.name}...`);
      const data = await extractExcelText(excelFile, sheetName.trim(), columnList.join(", "));
      setText(data.text);
      setExcelStatus(`Excel loaded into editor: ${excelFile.name}`);
      setShowExcelModal(false);
      setExcelFile(null);
      setSheetName("");
      setColumnList([]);
      setExcelMeta(null);
      setRowTemplate("");
      setPreviewRows([]);
    } catch (err) {
      const message = err instanceof Error ? err.message : "Request failed.";
      if (message.includes("Text is too short")) {
        setError("Please enter at least 5 words (from the selected Excel columns).");
      } else {
        setError(message);
      }
      setExcelStatus(`Excel failed: ${message}`);
    } finally {
      setLoading(false);
    }
  };

  const handlePreview = async () => {
    if (!excelFile) return;
    setError(null);
    setLoading(true);
    try {
      const data = await fetchExcelPreview(excelFile, sheetName.trim(), columnList.join(", "), rowTemplate.trim());
      setPreviewRows(data.preview ?? []);
      setExcelStatus(`Preview ready: ${excelFile.name}`);
    } catch (err) {
      const message = err instanceof Error ? err.message : "Request failed.";
      setError(message);
      setExcelStatus(`Preview failed: ${message}`);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-12">
      <section className="space-y-6 rounded-2xl glass-panel p-6">
        <div className="space-y-2">
          <h2 className="text-2xl font-semibold text-base-50">Paste or upload text.</h2>
          <p className="text-base-300">
            Paste report text, slide copy, or meeting notes. Use headings if you want structure (recommended).
          </p>
        </div>

        <textarea
          id="input-text"
          name="input-text"
          className="min-h-[280px] w-full rounded-2xl border border-base-600/60 bg-base-900/60 p-5 text-base leading-relaxed text-base-100 placeholder:text-base-500 focus:border-base-400 focus:outline-none"
          placeholder={placeholderText}
          value={text}
          onChange={(event) => setText(event.target.value)}
        />
        <div className="grid gap-3 text-xs text-base-400 md:grid-cols-2">
          <div className="rounded-xl border border-base-700/70 bg-base-900/40 p-3">
            Supported: paste text, .txt, .docx (text only), .xlsx (structured)
          </div>
          <div className="rounded-xl border border-base-700/70 bg-base-900/40 p-3">
            Not supported: PDF, PPTX, images, audio
          </div>
        </div>
        <p className="text-xs text-base-500">Minimum length: 5 words.</p>
        {excelStatus ? <p className="text-xs text-base-300">{excelStatus}</p> : null}
        <div className="space-y-2">
          <p className="text-xs uppercase tracking-[0.3em] text-base-400">Mode</p>
          <div className="inline-flex w-full overflow-hidden rounded-full border border-base-600/60 bg-base-900/60">
            <button
              type="button"
              className={`flex-1 px-4 py-2 text-sm font-semibold transition ${
                mode === "executive" ? "bg-base-50 text-base-900" : "text-base-300 hover:text-base-100"
              }`}
              onClick={() => setMode("executive")}
            >
              Executive
            </button>
            <button
              type="button"
              className={`flex-1 px-4 py-2 text-sm font-semibold transition ${
                mode === "audit" ? "bg-base-50 text-base-900" : "text-base-300 hover:text-base-100"
              }`}
              onClick={() => setMode("audit")}
            >
              Audit
            </button>
          </div>
          <p className="text-xs text-base-400">
            {mode === "executive"
              ? "Evidence anchors can replace metric/time requirements."
              : "Strict: metrics/time/baseline/action must be explicit."}
          </p>
        </div>

        <div className="flex flex-col gap-3 md:flex-row md:items-center md:justify-between">
          <p className="text-sm text-base-400">Brutal mode is always on. Upload is optional.</p>
          <div className="flex flex-wrap items-center gap-3">
            <label
              className="rounded-full border border-base-600/60 px-5 py-3 text-xs font-semibold uppercase tracking-[0.2em] text-base-200 transition hover:border-base-400"
              htmlFor="excel-file"
            >
              Upload .xlsx
              <input
                id="excel-file"
                name="excel-file"
                type="file"
                accept=".xlsx"
                className="hidden"
                onChange={(event) => handleExcelPick(event.target.files?.[0] ?? null)}
              />
            </label>
            <span className="text-xs text-base-400">Paste text and roast without any file.</span>
            {excelFile ? (
              <button
                type="button"
                className="rounded-full border border-base-600/60 px-5 py-3 text-xs font-semibold uppercase tracking-[0.2em] text-base-200"
                onClick={() => {
                  setExcelFile(null);
                  setExcelMeta(null);
                  setSheetName("");
                  setColumnList([]);
                  setExcelStatus(null);
                  setExcelReady(false);
                  setRowTemplate("");
                  setPreviewRows([]);
                }}
              >
                Remove Excel
              </button>
            ) : null}
            {excelFile && excelReady ? (
              <button
                type="button"
                className="rounded-full border border-base-600/60 px-5 py-3 text-xs font-semibold uppercase tracking-[0.2em] text-base-200"
                onClick={() => setShowExcelModal(true)}
              >
                Select sheet & columns
              </button>
            ) : null}
            <button
              type="button"
              className="rounded-full bg-rose-500 px-6 py-3 text-sm font-semibold uppercase tracking-[0.2em] text-base-900 shadow-glow transition hover:bg-rose-400 disabled:cursor-not-allowed disabled:bg-base-600"
              onClick={handleSubmit}
              disabled={loading || text.trim().split(/\s+/).length < 5}
            >
              {loading ? "Roasting..." : "🧨 Roast this text"}
            </button>
          </div>
        </div>
        {error ? <p className="text-sm text-rose-300">{error}</p> : null}
      </section>

      {result ? (
        <section className="space-y-6">
          <div className="rounded-2xl glass-panel p-6">
            <div className="flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
              <div>
                <p className="text-xs uppercase tracking-[0.4em] text-base-400">Top summary</p>
                <p className={`mt-2 text-3xl font-semibold ${scoreTone}`}>Score: {result.score} / 100</p>
                <p className="text-sm text-base-300">Anything above 60 = people will ask questions.</p>
              </div>
              <div className="flex flex-wrap gap-3">
                <span className="badge badge-ok">0-30 Solid</span>
                <span className="badge badge-risk">31-60 Questionable</span>
                <span className="badge badge-bad">61+ Risky</span>
              </div>
            </div>
            <div className="mt-6 grid gap-3 md:grid-cols-3">
              <div className="rounded-xl border border-base-700/70 bg-base-900/40 p-4">
                <p className="text-xs uppercase tracking-[0.3em] text-base-400">High</p>
                <p className="mt-2 text-2xl font-semibold text-rose-300">{result.counts.high}</p>
              </div>
              <div className="rounded-xl border border-base-700/70 bg-base-900/40 p-4">
                <p className="text-xs uppercase tracking-[0.3em] text-base-400">Medium</p>
                <p className="mt-2 text-2xl font-semibold text-amber-200">{result.counts.medium}</p>
              </div>
              <div className="rounded-xl border border-base-700/70 bg-base-900/40 p-4">
                <p className="text-xs uppercase tracking-[0.3em] text-base-400">Low</p>
                <p className="mt-2 text-2xl font-semibold text-emerald-200">{result.counts.low}</p>
              </div>
            </div>
          </div>

          <div className="space-y-4">
            <h3 className="text-2xl font-semibold text-base-50">Flagged items</h3>
            {result.issues.length === 0 ? (
              <div className="rounded-2xl glass-panel p-6 text-base-300">
                No obvious weak claims found. Still, someone might ask for specifics.
              </div>
            ) : (
              result.issues.map((issue, index) => (
                <div
                  key={`${issue.location}-${index}`}
                  className="space-y-3 rounded-2xl glass-panel p-6"
                >
                  <div className="flex flex-wrap items-center gap-3">
                    <span
                      className={`badge ${
                        issue.severity === "high"
                          ? "badge-bad"
                          : issue.severity === "medium"
                            ? "badge-risk"
                            : "badge-ok"
                      }`}
                    >
                      {issue.severity.toUpperCase()}
                    </span>
                    <span className="rounded-full border border-base-600/60 px-3 py-1 text-xs font-semibold uppercase tracking-wide text-base-300">
                      {issue.type.replaceAll("_", " ")}
                    </span>
                    <span className="text-xs uppercase tracking-[0.3em] text-base-400">{issue.location}</span>
                  </div>
                  <p className="text-lg font-semibold text-base-50">{issue.location}</p>
                  <p className="text-base-300">{issue.why}</p>
                  {issue.missing.length ? (
                    <div className="text-sm text-base-400">
                      Missing: <span className="text-base-200">{issue.missing.join(", ")}</span>
                    </div>
                  ) : null}
                  {issue.fix ? (
                    <div className="rounded-xl border border-base-700/70 bg-base-900/50 p-4 text-sm text-base-200">
                      Fix: {issue.fix}
                    </div>
                  ) : null}
                </div>
              ))
            )}
          </div>
        </section>
      ) : null}
      {showExcelModal ? (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-base-900/70 px-6 py-10">
          <div className="w-full max-w-lg space-y-4 rounded-2xl glass-panel p-6">
            <div className="space-y-2">
              <h3 className="text-xl font-semibold text-base-50">Read from Excel</h3>
              <p className="text-sm text-base-300">
                Select the sheet and columns you want to analyze.
              </p>
            </div>
            <div className="space-y-3">
              <label className="block text-xs uppercase tracking-[0.3em] text-base-400" htmlFor="excel-sheet">
                Sheet name
              </label>
              <select
                id="excel-sheet"
                name="excel-sheet"
                className="w-full rounded-xl border border-base-600/60 bg-base-900/60 px-4 py-2 text-sm text-base-100"
                value={sheetName}
                onChange={(event) => {
                  setSheetName(event.target.value);
                  setColumnList([]);
                }}
              >
                {(excelMeta?.sheets ?? []).map((sheet) => (
                  <option key={sheet} value={sheet}>
                    {sheet}
                  </option>
                ))}
              </select>
              <label className="block text-xs uppercase tracking-[0.3em] text-base-400">Columns</label>
              <div className="grid max-h-40 grid-cols-2 gap-2 overflow-auto rounded-xl border border-base-700/60 bg-base-900/50 p-3 text-sm text-base-200">
                {(excelMeta?.columns?.[sheetName] ?? []).map((col) => {
                  const checked = columnList.includes(col);
                  return (
                    <label key={col} className="flex items-center gap-2" htmlFor={`excel-col-${col}`}>
                      <input
                        id={`excel-col-${col}`}
                        name="excel-columns"
                        type="checkbox"
                        checked={checked}
                        onChange={() => {
                          setColumnList((prev) =>
                            checked ? prev.filter((item) => item !== col) : [...prev, col]
                          );
                        }}
                      />
                      <span>{col}</span>
                    </label>
                  );
                })}
              </div>
              <label className="block text-xs uppercase tracking-[0.3em] text-base-400" htmlFor="row-template">
                Row template (optional)
              </label>
              <input
                id="row-template"
                name="row-template"
                className="w-full rounded-xl border border-base-600/60 bg-base-900/60 px-4 py-2 text-sm text-base-100"
                placeholder="e.g. {Region} | {KPI} | {Value} | {Period}"
                value={rowTemplate}
                onChange={(event) => setRowTemplate(event.target.value)}
              />
              <p className="text-xs text-base-400">
                Use column names in braces. Leave empty to use the default format.
              </p>
              <button
                type="button"
                className="rounded-full border border-base-600/60 px-5 py-2 text-xs font-semibold uppercase tracking-[0.2em] text-base-200"
                onClick={handlePreview}
                disabled={loading || !sheetName.trim() || columnList.length === 0}
              >
                {loading ? "Previewing..." : "Preview rows"}
              </button>
              {previewRows.length ? (
                <div className="space-y-2 rounded-xl border border-base-700/70 bg-base-900/50 p-3 text-xs text-base-200">
                  {previewRows.map((row, idx) => (
                    <div key={`${row}-${idx}`} className="border-b border-base-700/40 pb-2 last:border-0 last:pb-0">
                      {row}
                    </div>
                  ))}
                </div>
              ) : (
                <p className="text-xs text-base-500">Preview first 5 rows before loading.</p>
              )}
            </div>
            <div className="flex flex-wrap justify-end gap-3">
              <button
                type="button"
                className="rounded-full border border-base-600/60 px-5 py-2 text-xs font-semibold uppercase tracking-[0.2em] text-base-200"
                onClick={() => {
                  setShowExcelModal(false);
                  setExcelFile(null);
                  setSheetName("");
                  setColumnList([]);
                  setExcelMeta(null);
                  setRowTemplate("");
                  setPreviewRows([]);
                }}
              >
                Cancel
              </button>
              <button
                type="button"
                className="rounded-full bg-rose-500 px-6 py-2 text-xs font-semibold uppercase tracking-[0.2em] text-base-900 shadow-glow transition hover:bg-rose-400 disabled:cursor-not-allowed disabled:bg-base-600"
                onClick={handleExcelAnalyze}
                disabled={loading || !sheetName.trim() || columnList.length === 0}
              >
                {loading ? "Reading..." : "Load into editor"}
              </button>
            </div>
          </div>
        </div>
      ) : null}
    </div>
  );
}
