import { Card, CardHeader, Badge, KpiCard, SectionHeader } from "@/components/ui";
import { CommandPalette } from "@/components/command-palette";
import { ArrowUpRight, Clock } from "lucide-react";
import Link from "next/link";

const runs = [
  {
    id: "run-148",
    name: "Week 32 baseline",
    createdAt: "Today, 09:41",
    infeasible: 12,
    topConstraint: "Capacity overload",
    missingHours: 42,
  },
  {
    id: "run-147",
    name: "Week 31 replan",
    createdAt: "Yesterday, 17:12",
    infeasible: 4,
    topConstraint: "Material deficit",
    missingHours: 12,
  },
  {
    id: "run-146",
    name: "Week 31 baseline",
    createdAt: "Mon, 08:10",
    infeasible: 19,
    topConstraint: "Setup matrix",
    missingHours: 61,
  },
];

export default function HomePage() {
  return (
    <div className="space-y-10">
      <CommandPalette />
      <section className="grid gap-4 md:grid-cols-4">
        <KpiCard title="Infeasible rows" value="12" caption="Latest run" />
        <KpiCard title="Top constraint" value="Capacity" caption="Overload" />
        <KpiCard title="Hours missing" value="42h" caption="Across 3 lines" />
        <KpiCard title="Data quality" value="82" caption="Score" />
      </section>

      <section>
        <SectionHeader
          title="Recent runs"
          action={
            <div className="flex items-center gap-3">
              <Link
                className="rounded-full border border-base-200 px-4 py-2 text-sm font-semibold text-base-700 transition hover:border-base-300 dark:border-base-700 dark:text-base-200"
                href="/setup"
              >
                Setup workspace
              </Link>
              <Link
                className="rounded-full bg-accent-600 px-5 py-2 text-sm font-semibold text-base-900 shadow-glow transition hover:bg-accent-500"
                href="/upload"
              >
                New run
              </Link>
            </div>
          }
        />
        <div className="grid gap-6 md:grid-cols-3">
          {runs.map((run) => (
            <Card key={run.id} className="space-y-4">
              <CardHeader title={run.name} subtitle={run.createdAt} />
              <div className="flex items-center gap-2">
                <Badge tone={run.infeasible > 10 ? "bad" : "risk"} label={`${run.infeasible} infeasible`} />
                <Badge tone="neutral" label={run.topConstraint} />
              </div>
              <div className="flex items-center justify-between text-sm text-base-500 dark:text-base-300">
                <div className="flex items-center gap-2">
                  <Clock size={14} />
                  {run.missingHours}h missing
                </div>
                <div className="flex items-center gap-2 font-semibold text-accent-600">
                  Open run
                  <ArrowUpRight size={14} />
                </div>
              </div>
            </Card>
          ))}
        </div>
      </section>
    </div>
  );
}
