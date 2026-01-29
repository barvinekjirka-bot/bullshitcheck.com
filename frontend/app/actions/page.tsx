"use client";

import { Suspense, useEffect, useMemo, useState } from "react";
import { Card, CardHeader, Badge, Button, SectionHeader, Chip } from "@/components/ui";
import { Filter, FileDown, Sparkles } from "lucide-react";
import { ActionRow, computeRun, exportRun } from "@/lib/api";
import { useSearchParams } from "next/navigation";

const explainMap: Record<string, { why: string; fix: string }> = {
  "Capacity overload": {
    why: "Required hours exceed available line capacity for the week.",
    fix: "Move volume to another week/line or add overtime.",
  },
  "Material deficit": {
    why: "Component availability does not cover the planned quantity.",
    fix: "Pull inbound supply or reduce the production quantity.",
  },
  None: {
    why: "All constraints pass for this row.",
    fix: "No action required.",
  },
};

function ActionListContent() {
  const params = useSearchParams();
  const [runId, setRunId] = useState<string | null>(null);
  const [actions, setActions] = useState<ActionRow[]>([]);
  const [selected, setSelected] = useState<ActionRow | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const paramId = params.get("runId");
    const stored = localStorage.getItem("pfc:lastRunId");
    setRunId(paramId ?? stored);
  }, [params]);

  useEffect(() => {
    if (!runId) return;
    setLoading(true);
    setError(null);
    computeRun(runId)
      .then((result) => {
        setActions(result.actions);
        localStorage.setItem("pfc:lastResult", JSON.stringify(result));
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to compute"))
      .finally(() => setLoading(false));
  }, [runId]);

  const explain = useMemo(() => {
    if (!selected) return null;
    return explainMap[selected.primary_constraint] ?? {
      why: "Constraint detected. Review the inputs and adjust the plan.",
      fix: "Check capacity, materials, and campaign rules for this row.",
    };
  }, [selected]);

  return (
    <div className="space-y-8">
      <SectionHeader
        title="Action list"
        action={
          <div className="flex items-center gap-3">
            <Button variant="outline" onClick={() => runId && exportRun(runId)} disabled={!runId}>
              <FileDown size={14} /> Export XLSX
            </Button>
            <Button>
              <Sparkles size={14} /> Generate meeting pack
            </Button>
          </div>
        }
      />

      <Card>
        <CardHeader title="Filters" subtitle="Inline" />
        <div className="flex flex-wrap items-center gap-3">
          <Chip label="Week: All" />
          <Chip label="Line: All" />
          <Chip label="Family: All" />
          <Chip label="Status: All" />
          <Button variant="ghost">
            <Filter size={14} /> Clear filters
          </Button>
        </div>
      </Card>

      <Card>
        <CardHeader title="Recommended fixes" subtitle="Accept or explain" />
        {loading ? <p className="text-sm text-base-500">Computing...</p> : null}
        {error ? <p className="text-sm text-rose-500">{error}</p> : null}
        <div className="max-h-[420px] overflow-auto">
          <table className="min-w-full border-separate border-spacing-y-3 text-left text-sm">
            <thead className="sticky top-0 bg-white/80 text-xs uppercase tracking-[0.2em] text-base-400 dark:bg-base-800/90 dark:text-base-300">
              <tr>
                <th className="px-4 py-3">Week</th>
                <th className="px-4 py-3">Line</th>
                <th className="px-4 py-3">SKU</th>
                <th className="px-4 py-3">Qty</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Constraint</th>
                <th className="px-4 py-3">Deficit</th>
                <th className="px-4 py-3">Earliest week</th>
                <th className="px-4 py-3">Recommended fix</th>
                <th className="px-4 py-3">Explain</th>
                <th className="px-4 py-3">Action</th>
              </tr>
            </thead>
            <tbody>
              {actions.map((row) => (
                <tr key={`${row.week}-${row.sku}`} className="rounded-xl bg-base-50/70 dark:bg-base-700/40">
                  <td className="px-4 py-3 font-medium text-base-800 dark:text-base-50">{row.week}</td>
                  <td className="px-4 py-3 text-base-600 dark:text-base-200">{row.line}</td>
                  <td className="px-4 py-3 text-base-600 dark:text-base-200">{row.sku}</td>
                  <td className="px-4 py-3 text-base-600 dark:text-base-200">{row.qty}</td>
                  <td className="px-4 py-3">
                    <Badge
                      tone={row.status === "INFEASIBLE" ? "bad" : row.status === "RISK" ? "risk" : "ok"}
                      label={row.status}
                    />
                  </td>
                  <td className="px-4 py-3 text-base-600 dark:text-base-200">{row.primary_constraint}</td>
                  <td className="px-4 py-3 text-base-600 dark:text-base-200">{row.deficit}</td>
                  <td className="px-4 py-3 text-base-600 dark:text-base-200">{row.earliest_feasible_week ?? "-"}</td>
                  <td className="px-4 py-3 text-base-600 dark:text-base-200">{row.recommended_fix}</td>
                  <td className="px-4 py-3">
                    <Button variant="ghost" onClick={() => setSelected(row)}>
                      Explain
                    </Button>
                  </td>
                  <td className="px-4 py-3">
                    <Button variant="outline">Accept</Button>
                  </td>
                </tr>
              ))}
              {actions.length === 0 && !loading ? (
                <tr>
                  <td className="px-4 py-3 text-sm text-base-500" colSpan={11}>
                    No actions yet. Upload data and compute feasibility first.
                  </td>
                </tr>
              ) : null}
            </tbody>
          </table>
        </div>
      </Card>

      {selected && explain ? (
        <div className="fixed right-6 top-24 w-full max-w-md rounded-2xl border border-base-100 bg-white/95 p-6 shadow-soft backdrop-blur dark:border-base-700 dark:bg-base-800/95">
          <div className="flex items-center justify-between">
            <h3 className="text-lg font-semibold text-base-900 dark:text-base-50">Explain: {selected.sku}</h3>
            <Button variant="ghost" onClick={() => setSelected(null)}>
              Close
            </Button>
          </div>
          <div className="mt-4 space-y-3 text-sm text-base-600 dark:text-base-200">
            <div>
              <p className="text-xs uppercase tracking-[0.2em] text-base-400">What is wrong</p>
              <p>{selected.primary_constraint}</p>
            </div>
            <div>
              <p className="text-xs uppercase tracking-[0.2em] text-base-400">Why it matters</p>
              <p>{explain.why}</p>
            </div>
            <div>
              <p className="text-xs uppercase tracking-[0.2em] text-base-400">How to fix</p>
              <p>{explain.fix}</p>
            </div>
          </div>
        </div>
      ) : null}
    </div>
  );
}

export default function ActionListPage() {
  return (
    <Suspense fallback={<p className="text-sm text-base-500">Loading actions...</p>}>
      <ActionListContent />
    </Suspense>
  );
}
