import { Card, CardHeader, KpiCard, SectionHeader, Badge } from "@/components/ui";
import { Toast } from "@/components/toast";

const constraints = [
  { label: "Capacity overload", share: "46%" },
  { label: "Material deficit", share: "22%" },
  { label: "Campaign mismatch", share: "16%" },
  { label: "Cleaning loss", share: "9%" },
  { label: "Frozen week", share: "7%" },
];

export default function DashboardPage() {
  return (
    <div className="space-y-10">
      <Toast />
      <section className="grid gap-4 md:grid-cols-4">
        <KpiCard title="Infeasible" value="38" caption="rows" />
        <KpiCard title="Capacity overload" value="112h" caption="this quarter" />
        <KpiCard title="Material deficits" value="7" caption="components" />
        <KpiCard title="Setup/Clean loss" value="24h" caption="per week" />
      </section>

      <section className="grid gap-6 md:grid-cols-3">
        <Card className="md:col-span-2">
          <CardHeader title="Line load vs capacity" subtitle="Weekly" />
          <div className="grid gap-4">
            {Array.from({ length: 4 }).map((_, idx) => (
              <div key={idx} className="space-y-2">
                <div className="flex items-center justify-between text-xs text-base-500 dark:text-base-300">
                  <span>Line L{idx + 1}</span>
                  <span>82% load</span>
                </div>
                <div className="h-2 rounded-full bg-base-100 dark:bg-base-700">
                  <div className="h-2 w-[82%] rounded-full bg-accent-600" />
                </div>
              </div>
            ))}
          </div>
        </Card>
        <Card>
          <CardHeader title="Top constraints" subtitle="Pareto" />
          <div className="space-y-3">
            {constraints.map((item) => (
              <div key={item.label} className="flex items-center justify-between text-sm text-base-600 dark:text-base-300">
                <span>{item.label}</span>
                <Badge tone="neutral" label={item.share} />
              </div>
            ))}
          </div>
        </Card>
      </section>

      <section className="grid gap-6 md:grid-cols-2">
        <Card>
          <CardHeader title="Shared resources" subtitle="Packing & QC" />
          <div className="space-y-3 text-sm text-base-600 dark:text-base-300">
            <div className="flex items-center justify-between">
              <span>Packaging</span>
              <Badge tone="risk" label="92%" />
            </div>
            <div className="flex items-center justify-between">
              <span>QC Lab</span>
              <Badge tone="ok" label="63%" />
            </div>
            <div className="flex items-center justify-between">
              <span>Cold storage</span>
              <Badge tone="bad" label="108%" />
            </div>
          </div>
        </Card>
        <Card>
          <CardHeader title="Campaign violations" subtitle="Next 4 weeks" />
          <ul className="space-y-3 text-sm text-base-600 dark:text-base-300">
            <li>Family Dairy-01 missing minimum 12h campaign</li>
            <li>Bakery line L2 exceeds max frequency (2 weeks)</li>
            <li>Allergen group A requires cleaning before week 34</li>
          </ul>
        </Card>
      </section>
    </div>
  );
}
